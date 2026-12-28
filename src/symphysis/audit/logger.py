"""Per-survey / per-agent persistent folder layout.

surveys/<survey-id>/
    survey.yaml
    agents/<agent-id>.json   # the portable Agent Card (source config)
    agents/<agent-id>/       # written at runtime:
        card.json             #   copy of the card actually used for this run
        did.json              #   this agent's did:key + public key (from the card)
        prompt.md             #   the exact outgoing prompt (system + user messages), every provider
        conversation.jsonl    #   one line per event: raw completion, rejection, or tool_call (RAG retrieval)
        thoughts.md           #   human-readable reasoning trace, accepted samples only
        samples/sample_NN.json / .md
        filled_survey.md      #   the consolidated, human-readable completed survey across all accepted samples
        result.json           #   final accepted InstrumentResult set + guardrail summary
    report/
        report.md
        charts/*.png
        combined_results.json

Every file here is plain text (Markdown/JSON/JSONL) by design, so the full
trace of what an agent was asked, what it retrieved, what it answered, and
why is readable and diffable on any platform without this app installed.

Moved here from the top-level `storage.py` as part of the governance-layer
extraction (`docs/architecture/governance-layer-and-runtime-backends-plan.md`
Phase 0): this module is the audit trail's write path, one of the three
pillars (identity/policy/audit) that layer organizes existing code around.
The on-disk contract above is unchanged by the move.
"""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List

from .. import qa_checks
from ..agent_card import AgentCard
from ..guardrails import GuardedRun
from ..providers.base import ProviderResponse
from ..questionnaire_report import render_filled


class SurveyStorage:
    def __init__(self, survey_root: Path) -> None:
        self.root = survey_root
        # Called with (agent_id, what it is doing, detail); the web UI's live view.
        self.on_progress: Callable[[str, str, str], None] = lambda *_: None
        self.agents_dir = self.root / "agents"
        self.report_dir = self.root / "report"
        self.report_dir.mkdir(parents=True, exist_ok=True)
        (self.report_dir / "charts").mkdir(parents=True, exist_ok=True)

    def agent_dir(self, agent_id: str) -> Path:
        d = self.agents_dir / agent_id
        (d / "samples").mkdir(parents=True, exist_ok=True)
        return d

    def init_agent(self, card: AgentCard, card_source: Path) -> None:
        d = self.agent_dir(card.agent_id)
        shutil.copy(card_source, d / "card.json")
        (d / "did.json").write_text(
            json.dumps(
                {
                    "agent_id": card.agent_id,
                    "did": card.did.id,
                    "method": card.did.method,
                    "public_key_multibase": card.did.public_key_multibase,
                    "deterministic": card.did.deterministic,
                    "seed_derivation": card.did.seed_derivation,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    def notify(self, agent_id: str, activity: str, detail: str = "") -> None:
        self.on_progress(agent_id, activity, detail)

    def append_conversation(self, agent_id: str, entry: Dict[str, Any]) -> None:
        d = self.agent_dir(agent_id)
        entry = {**entry, "logged_at": datetime.now(timezone.utc).isoformat()}
        with (d / "conversation.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

    def write_prompt(self, agent_id: str, messages: List[Dict[str, str]]) -> None:
        """The exact outgoing prompt, for every provider (not only the manual
        one, which already writes its own copy for the human to paste into a
        chat UI). Written once per agent since the same messages are reused
        across all of that agent's repeated samples."""
        d = self.agent_dir(agent_id)
        parts = [f"# Prompt sent to {agent_id}\n"]
        for msg in messages:
            parts.append(f"## {msg['role']}\n\n{msg['content']}\n")
        (d / "prompt.md").write_text("\n".join(parts), encoding="utf-8")

    def write_tool_call(self, agent_id: str, tool: str, detail: Dict[str, Any]) -> None:
        """Log a discrete tool-use event (currently: RAG retrieval) into the
        same conversation trace as completions/rejections, so 'what tools
        were used, how, when, and on what' is answerable from one file."""
        self.append_conversation(agent_id, {"kind": "tool_call", "tool": tool, **detail})

    def write_model_escalation(
        self, agent_id: str, *, reason: str, levels: List[str], from_model: str, to_model: str
    ) -> None:
        """Phase 4 model-tiering (docs/architecture/governance-layer-and-runtime-backends-plan.md):
        logged into the same conversation trace as everything else, so 'why
        did this agent's run use a different model than its card
        configures' is answerable from the trail exactly as transparently
        as a tool call or a QA precheck — see agent.py::run()'s escalation
        check, the only caller."""
        self.append_conversation(
            agent_id,
            {"kind": "model_escalated", "reason": reason, "levels": levels, "from_model": from_model, "to_model": to_model},
        )

    def write_qa_precheck(
        self,
        agent_id: str,
        ground_truth: Dict[str, Any],
        response: ProviderResponse,
        claimed: Any,
        verification: Dict[str, Any],
    ) -> None:
        """Logged as this agent's first *self-answered* conversation-trace
        entry (see Agent.run_qa_precheck) — preceded only by the
        `spawn_declared` entry `spawning/spawn.py::declare_root`/
        `declare_child` writes before the agent is even constructed: the
        agent was told its real configuration and asked to restate it, and
        that restatement was checked against ground truth deterministically,
        not merely trusted. Written both to conversation.jsonl (so it
        appears in the Conversation Log alongside everything else) and to a
        dedicated qa_precheck.json (so a reviewer or the Analytics tab can
        check pass/fail without parsing the log)."""
        d = self.agent_dir(agent_id)
        entry = {
            "ground_truth": ground_truth,
            "response": _response_dict(response),
            "claimed": claimed,
            "verification": verification,
        }
        self.append_conversation(agent_id, {"kind": "qa_precheck", **entry})
        (d / "qa_precheck.json").write_text(json.dumps(entry, indent=2), encoding="utf-8")

    def write_guarded_run(
        self,
        agent_id: str,
        run: GuardedRun,
        card: AgentCard | None = None,
        instrument_params: Dict[str, Any] | None = None,
        context_chunks: List[str] | None = None,
        usage: Dict[str, Any] | None = None,
    ) -> None:
        d = self.agent_dir(agent_id)
        available_tags = qa_checks.extract_source_tags(context_chunks or [])
        # A rerun of one agent replaces its earlier samples: stale
        # sample_NN files from a run with more accepted samples would
        # otherwise sit beside the new ones and be read as current.
        for stale in (d / "samples").glob("sample_*"):
            stale.unlink()

        for i, response in enumerate(run.raw_completions):
            self.append_conversation(agent_id, {"kind": "raw_completion", "index": i, "response": _response_dict(response)})
        for i, rej in enumerate(run.rejected):
            self.append_conversation(agent_id, {"kind": "rejected", "index": i, **rej})

        total_attempts = len(run.accepted) + len(run.rejected)
        thoughts_lines = [
            f"# Reasoning trace: {agent_id}\n",
            "**What a \"Sample\" is:** this agent was asked the exact same "
            f"task independently {total_attempts} time(s) in total (not a sequence "
            "of different questions). Repeated, independent sampling is a guardrail against "
            "treating any single completion as ground truth. "
            f"{len(run.accepted)} of those attempt(s) passed schema validation and are shown "
            f"below, numbered in the order they were accepted; {len(run.rejected)} were rejected "
            "(malformed JSON, a missing rating, a denylist match, etc.); see the Conversation "
            "Log tab for every rejected attempt and why.\n",
        ]
        sources_checks: List[Dict[str, Any]] = []
        is_questionnaire = "questionnaire" in (instrument_params or {})
        for i, result in enumerate(run.accepted):
            sample_path_json = d / "samples" / f"sample_{i:02d}.json"
            sample_path_md = d / "samples" / f"sample_{i:02d}.md"
            sample_path_json.write_text(json.dumps(result.payload, indent=2), encoding="utf-8")
            if is_questionnaire:
                self._write_questionnaire_sample(sample_path_md, i, run, thoughts_lines)
                continue
            reasoning = result.payload.get("reasoning", "(no reasoning field returned)")
            thinking = _extract_thinking(run.accepted_raw[i]) if i < len(run.accepted_raw) else None
            sources_check = qa_checks.verify_sources_used(result.payload.get("sources_used"), available_tags)
            sources_checks.append(sources_check)
            sources_line = _render_sources_check(sources_check)
            if sources_check["genuine"] is False:
                # A claimed source that was never actually available: log it
                # as its own conversation-trace event, not only buried in
                # thoughts.md, so a reviewer scanning the log for problems
                # sees it directly.
                self.append_conversation(
                    agent_id,
                    {
                        "kind": "fabricated_source_citation",
                        "sample_index": i,
                        "fabricated": sources_check["fabricated"],
                        "available_tags": available_tags,
                    },
                )
            sample_path_md.write_text(
                f"# Sample {i + 1} of {len(run.accepted)}\n\n"
                f"- Best: {result.payload.get('best')}\n"
                f"- Worst: {result.payload.get('worst')}\n\n"
                + (f"## Full reasoning trace (model's own \"thinking\")\n\n{thinking}\n\n" if thinking else "")
                + f"## Stated reasoning (submitted with the answer)\n\n{reasoning}\n\n"
                + f"## Sources cited\n\n{sources_line}\n",
                encoding="utf-8",
            )
            thoughts_lines.append(f"## Sample {i + 1} of {len(run.accepted)} (Best: {result.payload.get('best')}, Worst: {result.payload.get('worst')})\n")
            if thinking:
                thoughts_lines.append(f"**Full reasoning trace (model's own \"thinking\"):**\n\n{thinking}\n")
            thoughts_lines.append(f"**Stated reasoning (submitted with the answer):**\n\n{reasoning}\n")
            thoughts_lines.append(f"**Sources cited:** {sources_line}\n")
        (d / "thoughts.md").write_text("\n".join(thoughts_lines), encoding="utf-8")

        result_summary = {
            "agent_id": agent_id,
            "accepted_count": len(run.accepted),
            "rejected_count": len(run.rejected),
            "flagged_low_agreement": run.flagged_low_agreement,
            "agreement": run.agreement,
            "usage": usage,
            "accepted_payloads": [r.payload for r in run.accepted],
            "sources_checks": sources_checks,
            "sample_outcomes": run.sample_outcomes,
            "consistency": [_bwm_consistency(r.payload, instrument_params) for r in run.accepted],
            "accepted_calls": [_call_metadata(r) for r in run.accepted_raw],
            "engine": next((_call_metadata(r).get("engine") for r in run.raw_completions if _call_metadata(r).get("engine")), None),
        }
        (d / "result.json").write_text(json.dumps(result_summary, indent=2), encoding="utf-8")

        if card is not None and instrument_params is not None:
            (d / "filled_survey.md").write_text(
                render_filled(card, instrument_params["questionnaire"], [r.payload for r in run.accepted]) if is_questionnaire
                else _render_filled_survey(card, instrument_params, run), encoding="utf-8"
            )

    @staticmethod
    def _write_questionnaire_sample(path: Path, i: int, run: GuardedRun, thoughts: List[str]) -> None:
        reasons = "\n".join(f"- **{qid}:** {a.get('reason', '')}" for qid, a in run.accepted[i].payload["answers"].items())
        thinking = _extract_thinking(run.accepted_raw[i])
        text = f"## Repeat {i + 1} of {len(run.accepted)}\n\n{reasons}\n"
        if thinking:
            text += f"\n<details><summary>Model's own thinking</summary>\n\n{thinking}\n\n</details>\n"
        path.write_text(text, encoding="utf-8")
        thoughts.append(text)

    def write_report(self, markdown: str) -> Path:
        path = self.report_dir / "report.md"
        path.write_text(markdown, encoding="utf-8")
        return path

    def write_combined_results(self, data: Dict[str, Any]) -> Path:
        path = self.report_dir / "combined_results.json"
        path.write_text(json.dumps(data, indent=2, default=_json_default), encoding="utf-8")
        return path


def _render_filled_survey(card: AgentCard, instrument_params: Dict[str, Any], run: GuardedRun) -> str:
    """A single, human-readable rendering of this agent's completed survey:
    what it was, in one file, without needing samples/*.json or
    conversation.jsonl open side by side."""
    codes: List[str] = instrument_params.get("dimensions", [])
    labels: Dict[str, str] = instrument_params.get("dimension_labels", {})

    lines = [
        f"# Filled survey: {card.display_name or card.agent_id}\n",
        f"- Agent ID: `{card.agent_id}`",
        f"- Role / expertise: {card.role}" + (f" ({card.expertise})" if card.expertise else ""),
        f"- Model: {card.model.provider}/{card.model.name}",
        f"- DID: `{card.did.id}`",
        f"- RAG: {'enabled, corpus ' + card.rag.corpus_path if card.rag.enabled else 'disabled'}",
        f"- Samples accepted: {len(run.accepted)} (requested: {card.sampling.repeats} independent attempts)\n",
    ]

    if run.accepted:
        lines.append("## Summary\n")
        lines.append("| Sample | Best | Worst |")
        lines.append("|---|---|---|")
        for i, result in enumerate(run.accepted):
            p = result.payload
            lines.append(f"| {i} | {p.get('best')} | {p.get('worst')} |")
        lines.append("")

    for i, result in enumerate(run.accepted):
        p = result.payload
        best, worst = p.get("best"), p.get("worst")
        lines.append(f"## Sample {i}\n")
        lines.append(f"**Best:** {best} ({labels.get(best, best)})  ")
        lines.append(f"**Worst:** {worst} ({labels.get(worst, worst)})\n")

        lines.append("### Best-to-Others\n")
        lines.append("| Criterion | Rating |")
        lines.append("|---|---|")
        for code in codes:
            lines.append(f"| {code} ({labels.get(code, code)}) | {p.get('best_to_others', {}).get(code, '-')} |")
        lines.append("")

        lines.append("### Others-to-Worst\n")
        lines.append("| Criterion | Rating |")
        lines.append("|---|---|")
        for code in codes:
            lines.append(f"| {code} ({labels.get(code, code)}) | {p.get('others_to_worst', {}).get(code, '-')} |")
        lines.append("")

        lines.append("### Reasoning\n")
        lines.append(p.get("reasoning", "(no reasoning field returned)") + "\n")

    if not run.accepted:
        lines.append("_No sample passed the guardrails; see conversation.jsonl for what was rejected and why._\n")

    return "\n".join(lines)


def _render_sources_check(check: Dict[str, Any]) -> str:
    """A one-line, human-readable summary of qa_checks.verify_sources_used's
    result, for embedding directly in thoughts.md and sample_NN.md."""
    if not check["reported"]:
        return "not reported by the model (no sources_used field in its response)"
    if check["genuine"]:
        return f"{', '.join(check['claimed']) or '(none claimed)'} (all claims verified genuine)"
    return (
        f"{', '.join(check['claimed'])}. FLAGGED: claimed "
        f"{', '.join(check['fabricated'])} which was not actually available in this prompt "
        f"(available: {', '.join(check['available_tags'])})."
    )


def _extract_thinking(response: ProviderResponse) -> str | None:
    """Some models (Ollama's deepseek-r1, gemma4, etc.) return their internal
    chain-of-thought in a separate `message.thinking` field, distinct from the
    final answer in `message.content`/`response.text`. Surface it when
    present so a reviewer can see the model's actual reasoning process, not
    just the 1-3 sentence summary it was asked to submit alongside its
    answer. Returns None for providers/responses that don't have this field
    (nothing is invented)."""
    thinking = response.thinking or (response.raw or {}).get("message", {}).get("thinking")
    return thinking.strip() if isinstance(thinking, str) and thinking.strip() else None


def _bwm_consistency(payload: Dict[str, Any], instrument_params: Dict[str, Any] | None) -> Dict[str, Any] | None:
    """Rezaei's output-based consistency ratio of one accepted flat BWM
    answer, so that the cut-off (0.10) can be applied per response from
    result.json without refitting. None for non-BWM payloads."""
    codes = (instrument_params or {}).get("dimensions")
    if not codes or not all(k in payload for k in ("best", "worst", "best_to_others", "others_to_worst")):
        return None
    try:
        from ..solvers.bwm_classical import solve_bwm

        sol = solve_bwm(list(codes), payload["best"], payload["worst"], payload["best_to_others"], payload["others_to_worst"])
        return {"consistency_ratio": round(float(sol.consistency_ratio), 6), "xi_star": round(float(sol.xi_star), 6),
                "consistent": bool(sol.consistent),
                "weights": {c: round(float(w), 6) for c, w in zip(sol.criteria, sol.weights)}}
    except Exception as exc:  # a solver failure is recorded, never hidden
        return {"error": f"{type(exc).__name__}: {exc}"}


def _call_metadata(response: ProviderResponse) -> Dict[str, Any]:
    """Tokens, timing and engine fingerprint of one call, read from the raw
    provider reply (Ollama field names); absent fields stay None."""
    raw = response.raw or {}
    return {
        "model": response.model,
        "finish_reason": response.finish_reason,
        "prompt_tokens": raw.get("prompt_eval_count"),
        "output_tokens": raw.get("eval_count"),
        "total_duration_ns": raw.get("total_duration"),
        "thinking_chars": len((raw.get("message") or {}).get("thinking") or ""),
        "engine": raw.get("_engine"),
        "request_options": raw.get("_request_options"),
    }


def _response_dict(response: ProviderResponse) -> Dict[str, Any]:
    return {"text": response.text, "model": response.model, "finish_reason": response.finish_reason, "raw": response.raw}


def _json_default(obj: Any) -> Any:
    if hasattr(obj, "tolist"):
        return obj.tolist()
    return str(obj)
