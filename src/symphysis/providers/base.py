"""Provider interface every LLM backend implements."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Protocol


@dataclass
class ProviderResponse:
    text: str
    raw: Dict[str, Any] = field(default_factory=dict)  # full raw API payload, for audit logs
    model: str = ""
    finish_reason: str = ""
    # {"prompt_tokens", "output_tokens", "cost_usd"}; a figure the provider did not report is None, never estimated.
    usage: Dict[str, Any] = field(default_factory=dict)
    thinking: str = ""  # reasoning text the provider returned separately from the answer
    tool_calls: List["ToolCall"] = field(default_factory=list)
    # The assistant turn exactly as this provider wants it back in the next request
    # (tool calls, thinking blocks and signatures included). Append it unchanged.
    message: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: Dict[str, Any]


class LLMProvider(Protocol):
    """Every provider takes a chat-style message list and model hyperparameters
    and returns a ProviderResponse. Providers must not embed default prompts,
    temperatures, or model names; those come from AgentConfig.

    Two optional keywords are understood by the API-backed providers:
    `tools`, a list of {"name", "description", "parameters"}, and `schema`, a
    JSON schema for the answer. A model that rejects `schema` is asked again
    without it, so callers still validate every answer. Tool results go back
    as {"role": "tool", "tool_call_id", "name", "content"}."""

    def complete(
        self,
        messages: List[Dict[str, str]],
        *,
        model: str,
        temperature: float,
        max_tokens: int,
        top_p: float = 1.0,
        seed: int | None = None,
        **extra: Any,
    ) -> ProviderResponse:
        ...


class ProviderError(Exception):
    """Raised on any provider-side failure (network, auth, malformed reply)."""


class ToolsUnsupported(ProviderError):
    """This model cannot call tools; the caller continues without them."""
