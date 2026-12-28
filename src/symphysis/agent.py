"""A single agent instance: identity (DID, from its Agent Card) + one
elicitation run, with permissions enforced from the same card."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from datetime import datetime, timezone
from importlib import resources
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from . import app_config, qa_checks, role_packs
from .budget import Budget, MeteredProvider
from .agent_card import AgentCard, AgentCardError, ModelSpec
from .guardrails import GuardedRun, run_with_guardrails
from .identity.card_signature import card_status
from .instruments.base import Instrument
from .policy.authorization import check_data_scope, check_provider_allowed
from .policy.engine import escalated_level_ids
from .providers import get_provider
from .rag.retriever import build_retriever
from .audit.logger import SurveyStorage
from .tools.web_search import WebSearchError, search_as_dicts

KNOWLEDGE_REPO_DIRNAME = "knowledge_repo"


def _has_retrievable_content(path: Path) -> bool:
    return path.is_dir() and (any(path.rglob("*.txt")) or any(path.rglob("*.md")))


def _extract_json_object(raw_text: str) -> Optional[Any]:
    """Best-effort JSON extraction from a raw completion, tolerant of a
    model wrapping its answer in prose. Returns None (never raises, never
    invents a value) if no JSON object is found or it doesn't parse, so a
    caller can log that failure as its own genuineness signal rather than
    crashing on a malformed QA precheck response."""
    match = re.search(r"\{.*\}", raw_text, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


class Agent:
    def __init__(self, card: AgentCard, card_source: Path, storage: SurveyStorage, should_stop: Callable[[], bool] = lambda: False) -> None:
        self.card = card
        self.storage = storage
        self.budget = Budget(max_cost_usd=card.permissions.max_cost_usd, max_seconds=card.harness.max_seconds if self._uses_expert_card(card) else None,
                             max_total_tokens=card.harness.max_total_tokens, should_stop=should_stop)
        check_provider_allowed(card.model.provider, card.permissions)
        status = card_status(json.loads(Path(card_source).read_text(encoding="utf-8")))
        if status == "changed":
            raise AgentCardError(
                f"The card of {card.agent_id} was changed after it was signed. Check the change, then sign it again "
                f"with: symphysis sign {card_source}")
        storage.init_agent(card, card_source)

        self._retriever = None
        if card.rag.enabled:
            check_data_scope(card.rag.corpus_path, card.permissions)
            self._retriever = build_retriever(
                card.rag.corpus_path, card.rag.chunk_size, card.rag.chunk_overlap, card.rag.embedding_model
            )

        # The survey's shared knowledge repository (uploaded once per
        # survey, distinct from any one agent's own dedicated RAG corpus)
        # is available to every agent in that survey automatically. No
        # per-agent flag is required, matching how a project's shared
        # reference material works for a human panel. Its absence (most
        # surveys won't have one) is the normal case, not an error, unlike
        # a misconfigured *dedicated* corpus_path.
        self._knowledge_repo_retriever = None
        knowledge_repo_path = self.storage.root / KNOWLEDGE_REPO_DIRNAME
        if _has_retrievable_content(knowledge_repo_path):
            rag_defaults = app_config.rag_defaults()
            self._knowledge_repo_retriever = build_retriever(
                str(knowledge_repo_path),
                rag_defaults.get("chunk_size", 800),
                rag_defaults.get("chunk_overlap", 100),
                rag_defaults.get("embedding_model"),
            )

    @staticmethod
    def _uses_expert_card(card: AgentCard) -> bool:
        return card.runtime_backend == "expert"

    def _role_description(self) -> str:
        if self.card.system_prompt_override:
            # Literal, user-edited text (e.g. from the web UI's Agent panel):
            # not run through .format(), since free-typed text may contain
            # stray "{"/"}" that would raise on a template substitution never
            # intended to apply to it.
            base = self.card.system_prompt_override
        else:
            template_path = Path(self.card.system_prompt_template)
            bundled = resources.files("symphysis") / "_bundled_prompts" / template_path.name
            # A card carries the path of the machine it was made on; the prompts that ship with Symphysis are found by name elsewhere.
            source = bundled if not template_path.exists() and bundled.is_file() else template_path
            template = source.read_text(encoding="utf-8")
            expertise = f"Your expertise: {self.card.expertise}.\n" if self.card.expertise else ""
            base = template.format(role=self.card.role, role_description=self.card.role_description, expertise=expertise)
        return base + self._rules_section()

    def _rules_section(self) -> str:
        # Three tiers, broadest to narrowest, appended after the role
        # description rather than woven into it, so they read as explicit
        # standing instructions rather than part of the character the model
        # is asked to play: the global rulefile (every agent, every
        # survey), this survey's own rulefile (every agent in this one
        # survey), and this agent's own rulefile (this agent only).
        global_rules = app_config.load_global_rulefile().strip()
        survey_rulefile_path = self.storage.root / "rulefile.md"
        survey_rules = survey_rulefile_path.read_text(encoding="utf-8").strip() if survey_rulefile_path.exists() else ""
        agent_rules = self.card.rulefile.strip()
        parts = []
        if global_rules:
            parts.append(f"\n\n## Rules you must follow\n\n{global_rules}")
        if survey_rules:
            parts.append(f"\n\n## Rules for this survey\n\n{survey_rules}")
        if agent_rules:
            parts.append(f"\n\n## Additional rules for this agent\n\n{agent_rules}")
        return "".join(parts)

    def _qa_precheck_ground_truth(self) -> Dict[str, Any]:
        return qa_checks.build_precheck_ground_truth(
            agent_id=self.card.agent_id,
            role=self.card.role,
            provider=self.card.model.provider,
            model_name=self.card.model.name,
            has_dedicated_rag=bool(self._retriever),
            has_shared_knowledge_repo=bool(self._knowledge_repo_retriever),
            role_pack=self.card.role_pack if role_packs.get_role_pack_text(self.card.role_pack) else None,
            has_web_search="web_search" in self.card.tools,
        )

    def _qa_precheck_prompt(self, ground_truth: Dict[str, Any], survey_title: str, survey_description: str) -> str:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        display = self.card.display_name or self.card.role
        project_line = survey_title if not survey_description else f"{survey_title}: {survey_description}"
        caps = ground_truth["capabilities"]
        return (
            "Before starting the actual survey task, confirm your configuration so a human "
            "reviewer can verify you understood it correctly, rather than assuming you did.\n\n"
            f"You are agent ID \"{ground_truth['agent_id']}\", display name \"{display}\", role "
            f"\"{ground_truth['role']}\", running as model \"{ground_truth['model']}\". The current "
            f"date and time is {now}. The project you are working on is \"{project_line}\".\n\n"
            "For this survey you have been granted exactly these capabilities: "
            f"dedicated RAG corpus: {caps['dedicated_rag_corpus']}. Shared survey knowledge "
            f"repository: {caps['shared_knowledge_repo']}. Standard role knowledge pack: "
            f"{caps['role_pack'] or 'none'}. Web search: {caps['web_search']}.\n\n"
            "Respond with ONLY a JSON object, no other text, in exactly this shape, restating the "
            "configuration above accurately. Do not add any capability or knowledge source beyond "
            "what was just stated, and do not answer the actual survey questions yet: this turn "
            "is only your configuration check.\n"
            "{\n"
            '  "agent_id": "<copy exactly>",\n'
            '  "role": "<copy exactly>",\n'
            '  "model": "<copy exactly, provider/name>",\n'
            '  "capabilities": {\n'
            '    "dedicated_rag_corpus": <true or false>,\n'
            '    "shared_knowledge_repo": <true or false>,\n'
            '    "role_pack": "<pack name, or null if none>",\n'
            '    "web_search": <true or false>\n'
            "  },\n"
            '  "acknowledgement": "<1-2 sentences confirming you understand the assignment and '
            'will attempt it as an expert in your role>"\n'
            "}"
        )

    def run_qa_precheck(self, survey_title: str, survey_description: str = "") -> None:
        """A single, un-repeated preliminary turn: the agent is told its
        real, actual configuration and asked to restate it, and that
        restatement is verified against ground truth deterministically (see
        qa_checks.py), not merely trusted. A mismatch (a hallucinated
        capability, or a comprehension failure) is logged plainly, not
        hidden, so a human reviewer can see it before trusting this agent's
        actual answers. Logged as this agent's second conversation-trace
        entry: `orchestrator.py` already logs a `spawn_declared` entry (see
        `spawning/spawn.py::declare_root`) before this agent is even
        constructed, so the precheck is the first entry the agent itself is
        responsible for, not the trace's absolute first entry.

        Always goes through the direct provider (get_provider), never
        `_resolve_provider()`'s OpenManus branch, even for a card with
        runtime_backend="openmanus": this is a single fixed-format
        self-report call with no need for multi-turn tool use, so routing
        it through a whole isolated-subprocess ReAct loop would only add
        latency for no benefit."""
        ground_truth = self._qa_precheck_ground_truth()
        provider = MeteredProvider(get_provider(self.card.model.provider), self.card.model.provider, self.budget)
        messages = [
            {"role": "system", "content": self._role_description()},
            {"role": "user", "content": self._qa_precheck_prompt(ground_truth, survey_title, survey_description)},
        ]
        response = provider.complete(
            messages,
            model=self.card.model.name,
            temperature=self.card.model.temperature,
            max_tokens=min(self.card.model.max_tokens, 512),
            top_p=self.card.model.top_p,
            seed=self.card.model.seed,
            **self._provider_kwargs(self.card.model),
        )
        claimed = _extract_json_object(response.text)
        verification = qa_checks.verify_precheck_response(claimed, ground_truth)
        self.storage.write_qa_precheck(self.card.agent_id, ground_truth, response, claimed, verification)

    def _context_chunks(self, query: str) -> List[str]:
        return (
            self._role_pack_chunks()
            + self._rag_chunks(query)
            + self._knowledge_repo_chunks(query)
            + self._web_search_chunks(query)
        )

    def _role_pack_chunks(self) -> List[str]:
        # A standard role knowledge pack is a fixed professional-domain
        # primer (see role_packs/), not something retrieved by relevance.
        # It is included in full, every run, exactly like a human panelist
        # in that role would already know this material going in, rather
        # than looking it up per question.
        text = role_packs.get_role_pack_text(self.card.role_pack)
        if not text:
            return []
        self.storage.write_tool_call(
            self.card.agent_id,
            tool="role_pack",
            detail={"role_pack": self.card.role_pack},
        )
        return [f"[role knowledge: {self.card.role_pack}] {text}"]

    def _rag_chunks(self, query: str) -> List[str]:
        if not self._retriever:
            return []
        chunks = self._retriever.top_k(query, self.card.rag.top_k)
        self.storage.write_tool_call(
            self.card.agent_id,
            tool="rag_retrieval",
            detail={
                "corpus_path": self.card.rag.corpus_path,
                "query": query,
                "top_k": self.card.rag.top_k,
                "retrieved_sources": [c.source for c in chunks],
            },
        )
        return [f"[{c.source}] {c.text}" for c in chunks]

    def _knowledge_repo_chunks(self, query: str) -> List[str]:
        if not self._knowledge_repo_retriever:
            return []
        top_k = app_config.rag_defaults().get("top_k", 5)
        chunks = self._knowledge_repo_retriever.top_k(query, top_k)
        self.storage.write_tool_call(
            self.card.agent_id,
            tool="knowledge_repo_retrieval",
            detail={
                "corpus_path": f"{KNOWLEDGE_REPO_DIRNAME}/ (shared, survey-level)",
                "query": query,
                "top_k": top_k,
                "retrieved_sources": [c.source for c in chunks],
            },
        )
        return [f"[shared knowledge: {c.source}] {c.text}" for c in chunks]

    def _web_search_chunks(self, query: str) -> List[str]:
        if "web_search" not in self.card.tools:
            return []
        try:
            results = search_as_dicts(query, top_k=5, allowed_hosts=self.card.permissions.network)
        except WebSearchError as exc:
            # An optional grounding tool being unavailable (no API key,
            # network failure) does not fail the agent: it proceeds with
            # whatever other context it has, exactly like a RAG corpus
            # that happens to retrieve nothing. The failure is logged, not
            # hidden, so a reviewer can see the agent never actually got
            # to search rather than assuming it did.
            self.storage.write_tool_call(
                self.card.agent_id, tool="web_search", detail={"query": query, "error": str(exc)}
            )
            return []
        self.storage.write_tool_call(
            self.card.agent_id,
            tool="web_search",
            detail={"query": query, "results": results},
        )
        return [f"[web: {r['title']} ({r['url']})] {r['content']}" for r in results]

    @staticmethod
    def _provider_kwargs(model: ModelSpec) -> Dict[str, Any]:
        """Card-level provider options (num_ctx, think). Sent only to the
        Ollama provider and only when set, so every other provider and every
        older card receives exactly the call it received before."""
        if model.provider != "ollama":
            return {}
        kw: Dict[str, Any] = {}
        if getattr(model, "options", None):
            kw["options"] = dict(model.options)
        if getattr(model, "think", None) is not None:
            kw["think"] = model.think
        return kw

    def _resolve_provider(
        self,
        instrument: Any = None,
        instrument_params: Optional[Dict[str, Any]] = None,
        model_provider: Optional[str] = None,
    ) -> Any:
        """The single seam Phase 2 (docs/architecture/governance-layer-and-runtime-backends-plan.md
        tasks 13-14) needed into Agent.run(): the default path is unchanged
        (get_provider(...) -> a direct single-completion call, exactly as
        before this method existed), and a card that opts into
        runtime_backend="openmanus" gets an OpenManusProvider instead, which
        satisfies the exact same LLMProvider.complete(...) interface. Every
        caller downstream of this point (run_with_guardrails, parsing,
        retries, storage.write_guarded_run) is unaware which one it got.

        `instrument`/`instrument_params` are optional and only used to build
        Phase 3's `instrument_submit` tool via `tools/registry.py`'s own
        matching optional parameters — omitting them here (the default for
        every existing caller/test) simply means that tool is absent from
        the resulting registry, exactly as before this parameter existed.

        `model_provider` overrides which provider name is used, defaulting
        to `self.card.model.provider` when omitted — Phase 4's escalation
        check in run() passes the escalation target's provider here when a
        hierarchical level triggers it, so an OpenManus-backed run can
        genuinely switch providers (e.g. local ollama -> cloud openai) for
        just that run, without mutating the card itself."""
        provider_name = model_provider or self.card.model.provider
        if self.card.runtime_backend == "direct_completion":
            return get_provider(provider_name)
        if self.card.runtime_backend == "openmanus":
            from .runtime.openmanus import OpenManusProvider
            from .tools.registry import build_registry

            return OpenManusProvider(
                model_provider=provider_name,
                agent_id=self.card.agent_id,
                did=self.card.did.id,
                tools=build_registry(self, instrument=instrument, instrument_params=instrument_params),
                storage=self.storage,
            )
        raise AgentCardError(
            f"Agent card {self.card.agent_id!r} has unknown runtime_backend={self.card.runtime_backend!r}; "
            "expected 'direct_completion', 'expert' or 'openmanus'."
        )

    def run(
        self,
        instrument: Instrument,
        instrument_params: Dict[str, Any],
        survey_title: str = "",
        survey_description: str = "",
        escalation: Optional[Dict[str, Any]] = None,
    ) -> GuardedRun:
        self.storage.notify(self.card.agent_id, "start", "")
        # Manual-provider agents skip the automated QA precheck: a human is
        # already pasting every one of that agent's responses by hand, so an
        # automated self-verification call has no model to call.
        if self.card.model.provider != "manual" and self.card.qa_precheck:
            self.run_qa_precheck(survey_title, survey_description)

        if getattr(instrument, "needs_agent_id", False):
            # A per-agent instrument (the Delphi round shows each agent its
            # own earlier answer) needs to know which agent it is serving.
            instrument_params = {**instrument_params, "_agent_id": self.card.agent_id}
        role_description = self._role_description()
        if self.card.runtime_backend == "expert" or hasattr(instrument, "steps"):
            return self._run_expert(instrument, {**instrument_params, "_title": survey_title, "_description": survey_description}, role_description)
        # Same derived query drives every context source (dedicated RAG,
        # the survey's shared knowledge repo, and web search): role plus
        # the criteria being weighed is the one query that's actually
        # available before the model has said anything.
        query_for_context = f"{self.card.role}: {instrument_params.get('dimensions', [])}"
        context_chunks = self._context_chunks(query_for_context)

        messages = instrument.build_messages(role_description, context_chunks, instrument_params)
        self.storage.write_prompt(self.card.agent_id, messages)

        # Phase 4 model-tiering escalation (docs/architecture/governance-layer-and-runtime-backends-plan.md
        # §4/Phase 4): the survey may declare {"threshold": N, "model": {...}}
        # meaning "any hierarchical level with more than N criteria escalates
        # this run to the configured model instead of the card's own." Every
        # existing caller/card/survey (escalation omitted or {}, or a card
        # with escalation_exempt=True) is completely unaffected: effective_model
        # stays self.card.model and this whole block is a no-op.
        effective_model = self.card.model
        if (
            escalation
            and not self.card.escalation_exempt
            and self.card.model.provider != "manual"
            and hasattr(instrument, "levels_for_panel")
            and escalation.get("threshold") is not None
            and escalation.get("model")
        ):
            levels_for_escalation = instrument.levels_for_panel(instrument_params)
            triggered = escalated_level_ids(levels_for_escalation, escalation["threshold"])
            if triggered:
                effective_model = ModelSpec(**escalation["model"])
                self.storage.write_model_escalation(
                    self.card.agent_id,
                    reason=f"level(s) {', '.join(triggered)} exceed {escalation['threshold']} criteria",
                    levels=triggered,
                    from_model=f"{self.card.model.provider}/{self.card.model.name}",
                    to_model=f"{effective_model.provider}/{effective_model.name}",
                )

        provider = self._resolve_provider(
            instrument=instrument, instrument_params=instrument_params, model_provider=effective_model.provider
        )

        extra_call_kwargs = None
        if self.card.model.provider == "manual":
            extra_call_kwargs = {"manual_dir": str(self.storage.agent_dir(self.card.agent_id) / "manual_input")}
        elif self.card.runtime_backend == "openmanus" and hasattr(instrument, "levels_for_panel"):
            # Phase 3: a hierarchical instrument run through OpenManus gets
            # decomposed into one InstrumentSubmit-gated step per level
            # (runtime/openmanus.py's "survey_panel" flow) instead of one
            # whole-response ReAct loop, so a model's per-level convention
            # mistake costs one tool-call retry instead of a whole-response
            # reject-and-repair round. messages (the whole-response prompt
            # built above) is still sent to run_with_guardrails/storage as
            # the logged prompt/fallback, but the panel flow drives its own
            # per-level prompts built here, not that one.
            levels = instrument.levels_for_panel(instrument_params)
            level_messages = {
                lvl["id"]: instrument.build_level_messages(lvl["id"], role_description, context_chunks, instrument_params)
                for lvl in levels
            }
            extra_call_kwargs = {"flow": "survey_panel", "levels": levels, "level_messages": level_messages}
        elif self.card.runtime_backend == "openmanus" and instrument.name == "bwm":
            # 2026-09-01: a flat (non-hierarchical) bwm instrument on an
            # openmanus-backend card gets the two-turn deterministic flow
            # (_openmanus_driver.py::_run_bwm_two_stage) instead of the
            # plain whole-response ToolCallAgent loop above's tool-calling
            # elicitation, which combining free-text reasoning with a
            # structured tool-call submission proved fragile for small
            # local models. See agentic-experiment-design-decisions.md
            # (project-veritas) for the full experimental log.
            extra_call_kwargs = {
                "flow": "bwm_two_stage",
                "codes": instrument_params["dimensions"],
                "labels": instrument_params.get("dimension_labels", {}),
                "context_chunks": context_chunks,
            }

        run = run_with_guardrails(
            MeteredProvider(provider, effective_model.provider, self.budget),
            instrument,
            messages,
            instrument_params,
            model=effective_model.name,
            temperature=effective_model.temperature,
            max_tokens=effective_model.max_tokens,
            top_p=effective_model.top_p,
            seed=effective_model.seed,
            repeats=self.card.sampling.repeats,
            max_retries_on_malformed=self.card.sampling.max_retries_on_malformed,
            agreement_threshold=self.card.sampling.agreement_threshold,
            denylist_patterns=self.card.guardrails.denylist_patterns,
            extra_call_kwargs=extra_call_kwargs,
            provider_kwargs=self._provider_kwargs(effective_model),
        )
        self.storage.write_guarded_run(
            self.card.agent_id, run, card=self.card, instrument_params=instrument_params, context_chunks=context_chunks,
            usage=self.budget.totals(),
        )
        return run

    def _run_expert(self, instrument: Instrument, params: Dict[str, Any], system: str) -> GuardedRun:
        """Questionnaires always come here, since they are answered section by
        section. A card that did not choose the expert runtime gets the
        checks and corrections only: no search turns and no reviewer."""
        from .runtime.expert import ExpertProvider
        from .tools.registry import build_registry

        card, model = self.card, self.card.model
        chosen = card.runtime_backend == "expert"
        provider = ExpertProvider(
            MeteredProvider(get_provider(model.provider), model.provider, self.budget),
            instrument=instrument, params=params, system=system, role=card.role,
            tools=build_registry(self) if model.provider != "manual" else {}, storage=self.storage, agent_id=card.agent_id,
            spec=card.harness if chosen else replace(card.harness, own_view_first=False, review=False, max_tool_calls=0),
            max_repairs=card.sampling.max_retries_on_malformed, denylist=card.guardrails.denylist_patterns,
            provider_name=model.provider, role_pack=role_packs.get_role_pack_text(card.role_pack) or "",
        )
        messages = instrument.build_messages(system, [], params)
        self.storage.write_prompt(card.agent_id, messages)
        manual = {"manual_dir": str(self.storage.agent_dir(card.agent_id) / "manual_input")} if model.provider == "manual" else {}
        run = run_with_guardrails(
            provider, instrument, messages, params, model=model.name, temperature=model.temperature, max_tokens=model.max_tokens,
            top_p=model.top_p, seed=model.seed, repeats=card.sampling.repeats,
            max_retries_on_malformed=0,  # the runtime has already corrected what can be corrected
            agreement_threshold=card.sampling.agreement_threshold, denylist_patterns=card.guardrails.denylist_patterns,
            extra_call_kwargs=manual, provider_kwargs=self._provider_kwargs(model),
        )
        evidence = {e["id"]: e for found in provider._evidence.values() for e in found}
        self.storage.write_guarded_run(
            card.agent_id, run, card=card, instrument_params=params, context_chunks=[f"[{i}] {e['text']}" for i, e in evidence.items()],
            usage=self.budget.totals(),
        )
        return run
