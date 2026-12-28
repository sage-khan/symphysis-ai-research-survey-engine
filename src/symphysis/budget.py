"""Limits on what one agent may spend, checked before each model call.

A limit that is only read after the money is gone is a report, so the check
comes first: known spend plus, where a price is configured, the most the
next call could cost.
"""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, Optional

from . import app_config
from .providers.base import ProviderError, ProviderResponse

LOCAL_PROVIDERS = ("ollama", "manual")


class BudgetExceeded(ProviderError):
    """A limit on the agent's card was reached; not a model failure."""


class RunStopped(ProviderError):
    """The person running the survey asked it to stop."""


class Budget:
    def __init__(self, *, max_cost_usd: Optional[float] = None, max_seconds: Optional[float] = None,
                 max_total_tokens: Optional[int] = None, should_stop: Callable[[], bool] = lambda: False) -> None:
        self.max_cost_usd, self.max_seconds, self.max_total_tokens = max_cost_usd, max_seconds, max_total_tokens
        self.should_stop = should_stop
        self.started = time.monotonic()
        self.calls = self.tokens = 0
        self.cost_usd = 0.0
        self.cost_known = True

    def _price(self, provider: str, model: str) -> Optional[Dict[str, float]]:
        """USD per million tokens, {"input", "output"}, from Settings."""
        return (app_config.get_config().get("prices_usd_per_mtok") or {}).get(f"{provider}/{model}")

    def before(self, provider: str, model: str, max_tokens: int, prompt_chars: int) -> None:
        if self.should_stop():
            raise RunStopped("the run was stopped")
        if self.max_seconds and time.monotonic() - self.started > self.max_seconds:
            raise BudgetExceeded(f"time limit reached ({self.max_seconds:.0f} s)")
        if self.max_total_tokens and self.tokens >= self.max_total_tokens:
            raise BudgetExceeded(f"token limit reached ({self.tokens} of {self.max_total_tokens})")
        if self.max_cost_usd is None or provider in LOCAL_PROVIDERS:
            return
        price = self._price(provider, model)
        if price is None and provider != "openrouter":
            raise BudgetExceeded(
                f"this agent has a cost limit, but no price is set for {provider}/{model}, so the limit cannot be kept. "
                "Add it under prices_usd_per_mtok in the configuration, or remove the limit.")
        # shortcut: OpenRouter reports the cost only afterwards, so one call can pass the limit unless a price is configured.
        next_call = (prompt_chars / 3 * price["input"] + max_tokens * price["output"]) / 1e6 if price else 0.0
        if self.cost_usd + next_call > self.max_cost_usd or self.cost_usd >= self.max_cost_usd:
            raise BudgetExceeded(f"cost limit reached (${self.cost_usd:.4f} spent of ${self.max_cost_usd})")

    def after(self, provider: str, model: str, response: ProviderResponse) -> None:
        u = response.usage
        self.calls += 1
        self.tokens += (u.get("prompt_tokens") or 0) + (u.get("output_tokens") or 0)
        cost, price = u.get("cost_usd"), self._price(provider, model)
        if cost is None and price and u.get("output_tokens") is not None:
            cost = ((u.get("prompt_tokens") or 0) * price["input"] + u["output_tokens"] * price["output"]) / 1e6
        if cost is None:
            self.cost_known = False
        self.cost_usd += cost or 0.0

    def totals(self) -> Dict[str, Any]:
        return {"calls": self.calls, "tokens": self.tokens, "seconds": round(time.monotonic() - self.started, 1),
                "cost_usd": round(self.cost_usd, 6) if self.cost_known else None}


class MeteredProvider:
    """Puts a Budget around any provider without changing its interface."""

    def __init__(self, inner: Any, name: str, budget: Budget) -> None:
        self.inner, self.name, self.budget = inner, name, budget

    def complete(self, messages: Any, *, model: str, max_tokens: int, **kwargs: Any) -> ProviderResponse:
        self.budget.before(self.name, model, max_tokens, sum(len(str(m.get("content", ""))) for m in messages))
        response = self.inner.complete(messages, model=model, max_tokens=max_tokens, **kwargs)
        self.budget.after(self.name, model, response)
        return response
