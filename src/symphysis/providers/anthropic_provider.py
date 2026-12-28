"""Anthropic Claude provider. Requires ANTHROPIC_API_KEY in the environment."""

from __future__ import annotations

import os
from typing import Any, Dict, List

from .base import ProviderError, ProviderResponse, ToolCall

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:  # pragma: no cover - import-time only
    ANTHROPIC_AVAILABLE = False


class AnthropicProvider:
    def __init__(self, api_key: str | None = None) -> None:
        if not ANTHROPIC_AVAILABLE:
            raise ProviderError("anthropic package is not installed")
        key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise ProviderError("ANTHROPIC_API_KEY is not set")
        self.client = anthropic.Anthropic(api_key=key, max_retries=3)  # 429, 5xx and connection faults
        self._dropped: Dict[str, set[str]] = {}  # per model, request fields it refused once

    def complete(
        self,
        messages: List[Dict[str, str]],
        *,
        model: str,
        temperature: float,
        max_tokens: int,
        top_p: float = 1.0,
        seed: int | None = None,
        tools: List[Dict[str, Any]] | None = None,
        schema: Dict[str, Any] | None = None,
        **extra: Any,
    ) -> ProviderResponse:
        system = "\n".join(m["content"] for m in messages if m["role"] == "system")
        request: Dict[str, Any] = {"model": model, "messages": _turns(messages), "max_tokens": max_tokens, "temperature": temperature, **extra}
        if system:
            request["system"] = system
        if top_p != 1.0:
            request["top_p"] = top_p
        if tools:
            request["tools"] = [{"name": t["name"], "description": t["description"], "input_schema": t["parameters"]} for t in tools]
        if schema:
            request["output_config"] = {**request.get("output_config", {}), "format": {"type": "json_schema", "schema": schema}}
        try:
            resp = self._create(request)
        except Exception as exc:  # anthropic raises its own exception hierarchy
            raise ProviderError(f"Anthropic request failed: {exc}") from exc

        text = "".join(block.text for block in resp.content if getattr(block, "type", "") == "text")
        raw = resp.model_dump() if hasattr(resp, "model_dump") else {}
        # So the record shows which settings really applied to this answer.
        raw["_not_sent"] = sorted(self._dropped.get(model, ())) + (["seed"] if seed is not None else [])
        usage = raw.get("usage") or {}
        blocks = [{k: v for k, v in b.items() if v is not None} for b in raw.get("content") or []]
        read = [usage.get(k) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")]
        return ProviderResponse(
            text=text,
            raw=raw,
            model=model,
            finish_reason=resp.stop_reason or "",
            usage={"prompt_tokens": sum(n or 0 for n in read) if read[0] is not None else None,
                   "output_tokens": usage.get("output_tokens"), "cost_usd": None},
            thinking="\n".join(b.get("thinking", "") for b in blocks if b["type"] == "thinking"),
            tool_calls=[ToolCall(b["id"], b["name"], b.get("input") or {}) for b in blocks if b["type"] == "tool_use"],
            message={"role": "assistant", "content": blocks or text},
        )

    def _create(self, request: Dict[str, Any]) -> Any:
        """Newer Claude models refuse temperature and top_p, and older ones
        have no schema output. The first refusal names the field; it is left
        out from then on and listed in the record."""
        dropped = self._dropped.setdefault(request["model"], set())
        while True:
            sent = {k: v for k, v in request.items() if k not in dropped}
            try:
                return self.client.messages.create(**sent)
            except Exception as exc:
                refused = [k for k in ("temperature", "top_p", "output_config") if k in sent and k in str(exc)]
                if getattr(exc, "status_code", None) != 400 or not refused:
                    raise
                dropped.update(refused)


def _turns(messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Tool results are user turns here, and all results of one assistant
    turn have to sit in the same one."""
    out: List[Dict[str, Any]] = []
    for m in messages:
        if m["role"] == "system":
            continue
        if m["role"] != "tool":
            out.append(m)
            continue
        block = {"type": "tool_result", "tool_use_id": m["tool_call_id"], "content": m["content"]}
        if out and out[-1]["role"] == "user" and isinstance(out[-1]["content"], list):
            out[-1]["content"].append(block)
        else:
            out.append({"role": "user", "content": [block]})
    return out
