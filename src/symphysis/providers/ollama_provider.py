"""Local model provider via Ollama's HTTP API. No API key required.

Every response carries an engine fingerprint under raw["_engine"]: the base
URL, the Ollama server version (/api/version) and the model's digest, size,
quantisation and parameter size (/api/tags), looked up once per provider and
model and cached. A study that compares models must be able to say which
exact weights and which engine version produced each answer; the HTTP reply
of /api/chat alone does not say that. Token counts (prompt_eval_count,
eval_count) and the reasoning text (message.thinking) are already in the
raw /api/chat reply, which is logged whole.

Options:
- `options` (dict) from the agent card's ModelSpec is merged into Ollama's
  `options` (for example {"num_ctx": 16384}). Without num_ctx Ollama uses
  its own default context, which can silently truncate a long prompt.
- `think` (bool or "low"/"medium"/"high") is sent as Ollama's top-level
  `think` field when set; left unset, each model runs in its default mode.
"""

from __future__ import annotations

import os
import time
from typing import Any, Dict, List, Optional

import requests

from .base import ProviderError, ProviderResponse, ToolCall, ToolsUnsupported

_RETRY_WAITS = (2, 8)  # seconds; for a refused connection, a full queue (503) or a server fault


class OllamaProvider:
    def __init__(self, base_url: str | None = None, default_timeout: float | None = None) -> None:
        self.base_url = base_url or os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
        # 900s (15 min), not requests' 300s socket-read default: switching
        # between several distinct models in one survey (as the 6-Ollama-
        # family roster does) makes Ollama cold-load each one from disk on
        # its first request, and a reasoning model (e.g. deepseek-r1) can
        # spend a long time on chain-of-thought before its final answer.
        # Measured hitting the old 300s default in exactly that scenario.
        self.default_timeout = default_timeout or float(os.environ.get("OLLAMA_TIMEOUT_SECONDS", "900"))
        self._fingerprints: Dict[str, Dict[str, Any]] = {}

    def fingerprint(self, model: str) -> Dict[str, Any]:
        """Engine and model identity, never invented: a field the server does
        not report is recorded as None, and a lookup failure is recorded as
        an error string, not raised, so a fingerprint problem never blocks
        an answer but is visible in the log."""
        if model in self._fingerprints:
            return self._fingerprints[model]
        fp: Dict[str, Any] = {"engine": "ollama", "base_url": self.base_url, "model": model,
                              "ollama_version": None, "digest": None, "size_bytes": None,
                              "quantization": None, "parameter_size": None, "family": None, "error": None}
        try:
            fp["ollama_version"] = requests.get(f"{self.base_url}/api/version", timeout=10).json().get("version")
            tags = requests.get(f"{self.base_url}/api/tags", timeout=10).json().get("models", [])
            wanted = model if ":" in model else f"{model}:latest"
            for m in tags:
                if m.get("name") == wanted or m.get("model") == wanted:
                    det = m.get("details", {}) or {}
                    fp.update(digest=m.get("digest"), size_bytes=m.get("size"),
                              quantization=det.get("quantization_level"),
                              parameter_size=det.get("parameter_size"), family=det.get("family"))
                    break
            else:
                fp["error"] = f"model {wanted} not listed by /api/tags"
        except (requests.RequestException, ValueError) as exc:
            fp["error"] = f"fingerprint lookup failed: {exc}"
        self._fingerprints[model] = fp
        return fp

    def complete(
        self,
        messages: List[Dict[str, str]],
        *,
        model: str,
        temperature: float,
        max_tokens: int,
        top_p: float = 1.0,
        seed: int | None = None,
        timeout: float | None = None,
        options: Optional[Dict[str, Any]] = None,
        think: Any = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        schema: Optional[Dict[str, Any]] = None,
        **extra: Any,
    ) -> ProviderResponse:
        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
                "top_p": top_p,
                **({"seed": seed} if seed is not None else {}),
                **(options or {}),
                **extra,
            },
        }
        if think is not None:
            payload["think"] = think
        if tools:
            payload["tools"] = [{"type": "function", "function": t} for t in tools]
        if schema:
            payload["format"] = schema
        data = self._post(payload, timeout or self.default_timeout)
        data["_engine"] = self.fingerprint(model)
        data["_request_options"] = {**payload["options"], **({"think": think} if think is not None else {})}
        message = data.get("message", {})
        return ProviderResponse(
            text=message.get("content", ""),
            raw=data,
            model=model,
            finish_reason=data.get("done_reason", ""),
            usage={"prompt_tokens": data.get("prompt_eval_count"), "output_tokens": data.get("eval_count"), "cost_usd": 0.0},
            thinking=message.get("thinking") or "",
            tool_calls=[ToolCall(c.get("id") or f"call_{i}", c["function"]["name"], c["function"].get("arguments") or {})
                        for i, c in enumerate(message.get("tool_calls") or [])],
            message=message,
        )

    def _post(self, payload: Dict[str, Any], timeout: float) -> Dict[str, Any]:
        payload = {**payload, "messages": [
            {"role": "tool", "tool_name": m["name"], "content": m["content"]} if m["role"] == "tool" else m
            for m in payload["messages"]
        ]}
        for wait in (*_RETRY_WAITS, None):
            try:
                resp = requests.post(f"{self.base_url}/api/chat", json=payload, timeout=timeout)
                resp.raise_for_status()
                return resp.json()
            except requests.RequestException as exc:
                status = exc.response.status_code if exc.response is not None else None
                if status == 400 and payload.get("tools") and "tool" in exc.response.text.lower():
                    raise ToolsUnsupported(f"{payload['model']} cannot call tools: {exc.response.text}") from exc
                # A read timeout is not repeated: the same prompt would take as long again.
                transient = isinstance(exc, requests.ConnectionError) or status in (429, 500, 502, 503, 504)
                if wait is None or not transient:
                    detail = f" ({exc.response.text[:300]})" if exc.response is not None else ""
                    raise ProviderError(f"Ollama request failed: {exc}{detail}") from exc
                time.sleep(wait)
        raise AssertionError("unreachable")
