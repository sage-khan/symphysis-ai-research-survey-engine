"""Shared implementation for OpenAI and OpenAI-compatible APIs (OpenRouter).

Both providers speak the same chat-completions wire format; only the base
URL and the API-key environment variable differ, so one class parameterised
by those two things covers both rather than duplicating the request logic.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List

from .base import ProviderError, ProviderResponse, ToolCall, ToolsUnsupported

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:  # pragma: no cover - import-time only
    OPENAI_AVAILABLE = False


class OpenAICompatibleProvider:
    def __init__(self, api_key_env: str, base_url: str | None = None, api_key: str | None = None) -> None:
        if not OPENAI_AVAILABLE:
            raise ProviderError("openai package is not installed")
        key = api_key or os.environ.get(api_key_env)
        if not key:
            raise ProviderError(f"{api_key_env} is not set")
        # The SDK itself retries 408, 409, 429, 5xx and connection faults with backoff.
        self.client = openai.OpenAI(api_key=key, base_url=base_url, max_retries=3)
        self._no_schema: set[str] = set()  # models that refused a schema once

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
        request_kwargs: Dict[str, Any] = dict(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            top_p=top_p,
            **extra,
        )
        if seed is not None:
            # Omit entirely rather than send seed=null: OpenAI/Groq/
            # OpenRouter treat an absent seed the same as a null one, but
            # Google's Gemini OpenAI-compat endpoint schema-validates the
            # body and 400s on an explicit null ("Unknown name \"seed\":
            # Cannot find field"), confirmed live 2026-09-03.
            request_kwargs["seed"] = seed
        if tools:
            request_kwargs["tools"] = [{"type": "function", "function": t} for t in tools]
        if schema and model not in self._no_schema:
            request_kwargs["response_format"] = {"type": "json_schema", "json_schema": {"name": "answer", "schema": schema}}
        try:
            resp = self._create(request_kwargs)
        except Exception as exc:
            if tools and getattr(exc, "status_code", None) in (400, 404) and "tool" in str(exc).lower():
                raise ToolsUnsupported(f"{model} cannot call tools: {exc}") from exc
            raise ProviderError(f"{self.__class__.__name__} request failed: {exc}") from exc

        if not resp.choices:  # OpenRouter reports an upstream failure as a 200 with an "error" field
            raise ProviderError(f"{self.__class__.__name__} returned no answer: {getattr(resp, 'error', None)}")
        choice = resp.choices[0]
        raw = resp.model_dump() if hasattr(resp, "model_dump") else {}
        message = raw["choices"][0]["message"] if raw.get("choices") else {"role": "assistant", "content": choice.message.content}
        usage = raw.get("usage") or {}
        return ProviderResponse(
            text=choice.message.content or "",
            raw=raw,
            model=model,
            finish_reason=choice.finish_reason or "",
            usage={"prompt_tokens": usage.get("prompt_tokens"), "output_tokens": usage.get("completion_tokens"),
                   "cost_usd": usage.get("cost")},
            thinking=message.get("reasoning") or message.get("reasoning_content") or "",
            tool_calls=[ToolCall(c["id"], c["function"]["name"], _arguments(c["function"].get("arguments")))
                        for c in message.get("tool_calls") or []],
            message={k: v for k, v in message.items() if v is not None},
        )

    def _create(self, request: Dict[str, Any]) -> Any:
        try:
            return self.client.chat.completions.create(**request)
        except Exception as exc:
            if "response_format" not in request or getattr(exc, "status_code", None) not in (400, 404, 422):
                raise
            # The model or its host has no schema mode. The answer is validated anyway.
            resp = self.client.chat.completions.create(**{k: v for k, v in request.items() if k != "response_format"})
            self._no_schema.add(request["model"])
            return resp


def _arguments(raw: Any) -> Dict[str, Any]:
    """Tool arguments arrive as a JSON string the model wrote; one that does
    not parse is passed on so the tool can answer with a usable error."""
    if isinstance(raw, dict):
        return raw
    try:
        value = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return {"_unreadable_arguments": raw}
    return value if isinstance(value, dict) else {"_unreadable_arguments": raw}


def _configured_base_url(provider: str, fallback: str | None) -> str | None:
    """Every OpenAI-compatible provider's base URL comes from
    config/defaults.yaml (overridable via Settings -> Config /
    PUT /api/settings/config), not a literal baked into this class.
    `fallback` only covers the case where app_config.py itself can't be
    imported (e.g. a partial/broken install), so a hardcoded URL is never
    silently used over an explicit user override."""
    try:
        from ..app_config import provider_base_url

        configured = provider_base_url(provider)
        return configured if configured is not None else fallback
    except Exception:
        return fallback


class OpenAIProvider(OpenAICompatibleProvider):
    def __init__(self, api_key: str | None = None) -> None:
        super().__init__(api_key_env="OPENAI_API_KEY", base_url=_configured_base_url("openai", None), api_key=api_key)


class OpenRouterProvider(OpenAICompatibleProvider):
    def __init__(self, api_key: str | None = None) -> None:
        super().__init__(
            api_key_env="OPENROUTER_API_KEY",
            base_url=_configured_base_url("openrouter", "https://openrouter.ai/api/v1"),
            api_key=api_key,
        )


class GroqProvider(OpenAICompatibleProvider):
    def __init__(self, api_key: str | None = None) -> None:
        super().__init__(
            api_key_env="GROQ_API_KEY",
            base_url=_configured_base_url("groq", "https://api.groq.com/openai/v1"),
            api_key=api_key,
        )


class GeminiProvider(OpenAICompatibleProvider):
    """Google's OpenAI-compatibility endpoint for Gemini models, so this
    provider needs no separate SDK/request format from the other
    OpenAI-compatible ones.

    Every current Gemini model (gemini-flash-latest etc.) defaults to an
    internal "thinking" pass that is billed and capped against the same
    max_tokens budget as the visible answer -- the exact same problem
    documented in claude_cli_provider.py for Haiku's extended thinking.
    Confirmed live (2026-09-03): a plain "reply with exactly: OK" call at
    max_tokens=20 came back with completion_tokens=0 (finish_reason
    "length", all 20 tokens spent on invisible thinking); max_tokens=500
    returned the answer but at total_tokens=95 for a 1-token reply.
    Passing reasoning_effort="low" (an OpenAI-compat field Google's
    endpoint accepts directly) dropped that same call to total_tokens=7
    with the answer intact. Set here as the class default so every survey
    agent gets it without a new per-card field, and left overridable via
    `extra` for a caller that wants a different budget."""

    def __init__(self, api_key: str | None = None) -> None:
        super().__init__(
            api_key_env="GEMINI_API_KEY",
            base_url=_configured_base_url("gemini", "https://generativelanguage.googleapis.com/v1beta/openai/"),
            api_key=api_key,
        )

    def complete(self, messages: List[Dict[str, str]], **kwargs: Any) -> ProviderResponse:
        kwargs.setdefault("reasoning_effort", "low")
        return super().complete(messages, **kwargs)


class XaiProvider(OpenAICompatibleProvider):
    def __init__(self, api_key: str | None = None) -> None:
        super().__init__(
            api_key_env="XAI_API_KEY",
            base_url=_configured_base_url("xai", "https://api.x.ai/v1"),
            api_key=api_key,
        )
