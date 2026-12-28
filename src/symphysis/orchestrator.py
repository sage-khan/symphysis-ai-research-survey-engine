"""Drives one full survey run: spawn agents, run the configured instrument,
solve the agent-panel posterior, optionally combine with a human panel
(HAWC-BWM), and write the report.
"""

from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from . import app_config, integrity, questionnaire_report
from .agent import KNOWLEDGE_REPO_DIRNAME, Agent
from .agent_card import AgentCard, AgentCardError, load_card, signer_for
from .budget import RunStopped
from .config import SurveyConfig
from .instruments.ahp import AHPInstrument, build_full_matrix
from .instruments.bwm import BWMInstrument
from .instruments.bwm_delphi import BWMDelphiInstrument
from .instruments.choice_grid import ChoiceGridInstrument
from .instruments.hierarchical_bwm import HierarchicalBWMInstrument
from .instruments.questionnaire import PROMPT_VERSION, QuestionnaireInstrument
from .identity import attestation
from .policy.authorization import PermissionError_
from .providers.base import ProviderError
from .runtime.openmanus import OpenManusProviderError
from .reporting import (
    render_ahp_charts,
    render_ahp_report,
    render_charts,
    render_hierarchical_bwm_charts,
    render_hierarchical_bwm_report,
    render_methodology_section,
    render_per_agent_detail_section,
    render_pipeline_findings_section,
    render_report,
)
from .solvers import ahp as ahp_solver
from .solvers import bwm_bayesian, bwm_classical
from .solvers import hierarchical_bwm as hbwm_solver
from .solvers import questionnaire as questionnaire_solver
from .questionnaire import QuestionnaireError
from .audit.logger import SurveyStorage
from .spawning import spawn as agent_spawn
from .spawning import pipeline as agent_pipeline

# Every instrument this app can run a survey with. Adding a new method
# (Delphi, TOPSIS, and the rest of the candidates in README's Future
# Enhancements) means adding a new Instrument implementation plus a
# _solve_<name> function below and one new entry here; nothing else in
# this module, in Agent, or in storage needs to change to support it.
INSTRUMENTS = {
    "bwm": BWMInstrument(),
    "bwm_delphi": BWMDelphiInstrument(),
    "choice_grid": ChoiceGridInstrument(),
    "ahp": AHPInstrument(),
    "hierarchical_bwm": HierarchicalBWMInstrument(),
    "questionnaire": QuestionnaireInstrument(),
}


def _load_human_responses(path: Path) -> List[Dict[str, Any]]:
    """Generic per-expert JSON list: [{"expert_id", "best", "worst",
    "best_to_others", "others_to_worst"}, ...]. Any exporter (including a
    LimeSurvey export loader) can produce this shape."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"Expected a JSON list of expert responses in {path}")
    return data


def _per_agent_entries(
    card: AgentCard, qa_status: Optional[bool], payload: Dict[str, Any]
) -> tuple[Dict[str, Any], Dict[str, Any]]:
    """One (per_agent_meta, per_agent_detail) pair for a single accepted
    sample payload. Factored out of the run_survey() loop so
    regenerate_report() can build the exact same shapes when replaying
    already-accepted samples from disk instead of freshly-run ones."""
    meta = {
        "agent_id": card.agent_id,
        "did": card.did.id,
        "role": card.role,
        "model": card.model.name,
        "provider": card.model.provider,
        "rag_enabled": card.rag.enabled,
    }
    answer = {k: v for k, v in payload.items() if k not in ("reasoning", "sources_used", "evidence")}
    if "levels" in payload:
        # hierarchical_bwm's reasoning lives per level, not as one
        # top-level field; concatenate each level's own reasoning into one
        # readable block rather than showing "(no reasoning field
        # returned)" for a response that in fact gave a full, per-level
        # justification.
        reasoning = "\n\n".join(
            f"[{lid}] {lvl_answer.get('reasoning', '(no reasoning field returned)')}"
            for lid, lvl_answer in payload["levels"].items()
        )
    else:
        reasoning = payload.get("reasoning", "(no reasoning field returned)")
    detail = {
        "agent_id": card.agent_id,
        "display_name": card.display_name,
        "role": card.role,
        "model": f"{card.model.provider}/{card.model.name}",
        "did": card.did.id,
        "qa_precheck_passed": qa_status,
        "answer": answer,
        "reasoning": reasoning,
        "sources_used": payload.get("sources_used"),
    }
    return meta, detail


def _solve_and_write_report(
    survey: SurveyConfig,
    codes: List[str],
    storage: SurveyStorage,
    agent_payloads: List[Dict[str, Any]],
    per_agent_meta: List[Dict[str, Any]],
    per_agent_detail: List[Dict[str, Any]],
    pipeline_findings: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Solve the configured instrument over already-collected agent
    payloads and write the report/charts/combined_results/integrity
    manifest. Shared by run_survey() (payloads from a live agent panel run)
    and regenerate_report() (payloads replayed from each agent's own
    already-accepted samples/*.json on disk, so a hand-edited sample or a
    hand-edited rulefile that doesn't change any answer still gets
    reflected without re-running the whole survey against live providers)."""
    if survey.instrument == "questionnaire":
        result = _solve_questionnaire(survey, agent_payloads, per_agent_meta)
        questionnaire = survey.instrument_params["questionnaire"]
        storage.write_report(questionnaire_report.render(result, questionnaire))
        (storage.report_dir / "responses.csv").write_text(questionnaire_report.to_csv(result, questionnaire), encoding="utf-8")
        storage.write_combined_results(result)
        integrity.write_manifest(survey.root)
        return result
    if survey.instrument == "choice_grid":
        raise ValueError("The choice_grid instrument has no survey report yet; its answers are in each agent's result.json.")
    if survey.instrument == "ahp":
        result = _solve_ahp(survey, codes, agent_payloads, per_agent_meta)
        report_md = render_ahp_report(result)
        chart_paths = render_ahp_charts(result, storage.report_dir / "charts")
    elif survey.instrument == "hierarchical_bwm":
        result = _solve_hierarchical_bwm(survey, agent_payloads, per_agent_meta)
        report_md = render_hierarchical_bwm_report(result)
        chart_paths = render_hierarchical_bwm_charts(result, storage.report_dir / "charts")
    else:
        result = _solve_bwm(survey, codes, agent_payloads, per_agent_meta)
        report_md = render_report(result)
        chart_paths = render_charts(result, storage.report_dir / "charts")

    report_md += "\n\n" + render_methodology_section(survey.instrument, len(agent_payloads), chart_paths)
    report_md += "\n\n" + render_per_agent_detail_section(per_agent_detail)
    if pipeline_findings:
        report_md += "\n\n" + render_pipeline_findings_section(pipeline_findings)
    storage.write_report(report_md)

    storage.write_combined_results(result)
    # Written last, after every other output file exists: a SHA-256 of
    # everything the run actually produced, plus a plain SHA256SUMS file a
    # reviewer can check with nothing but sha256sum -c, no copy of this
    # app required. See integrity.py.
    integrity.write_manifest(survey.root)
    return result


SKIPPED_FILENAME = "skipped.json"


def _inputs_key(survey: SurveyConfig, card_path: Path) -> str:
    """What an agent's answers depend on. A resumed run keeps answers only
    while none of it has changed."""
    h = hashlib.sha256(card_path.read_bytes())
    h.update(json.dumps([survey.instrument, survey.instrument_params, survey.title, survey.description, survey.escalation], sort_keys=True, default=str).encode())
    shared = [survey.root / "rulefile.md", *sorted((survey.root / KNOWLEDGE_REPO_DIRNAME).rglob("*"))]
    for path in shared:
        if path.is_file():
            h.update(path.name.encode() + path.read_bytes())
    h.update(app_config.load_global_rulefile().encode())
    if survey.instrument == "questionnaire":
        h.update(PROMPT_VERSION.encode())
    return h.hexdigest()


def _finished_payloads(storage: SurveyStorage, card: AgentCard, key: str) -> Optional[List[Dict[str, Any]]]:
    path = storage.agents_dir / card.agent_id / "result.json"
    if not path.exists():
        return None
    done = json.loads(path.read_text(encoding="utf-8"))
    complete = done.get("inputs_sha256") == key and done.get("accepted_count", 0) >= card.sampling.repeats
    return done["accepted_payloads"] if complete else None


def _qa_status(agent_dir: Path) -> Optional[bool]:
    """Whether the agent restated its configuration correctly; None when it
    was not asked."""
    path = agent_dir / "qa_precheck.json"
    return json.loads(path.read_text(encoding="utf-8"))["verification"]["all_match"] if path.exists() else None


def _concurrency(provider: str) -> int:
    limits = app_config.get_config().get("concurrency") or {}
    return max(1, int(limits.get(provider, limits.get("default", 1))))


def run_survey(
    survey: SurveyConfig,
    *,
    resume: bool = False,
    on_progress: Optional[Callable[[str, str, str], None]] = None,
    should_stop: Callable[[], bool] = lambda: False,
) -> Dict[str, Any]:
    """Run every agent, then solve and report.

    Agents of different providers run side by side, each provider with its
    own limit (`concurrency` in the configuration). Results are put back in
    card order, so the report does not depend on who finished first.
    `resume` keeps agents that already finished with exactly these inputs."""
    if survey.instrument not in INSTRUMENTS:
        raise ValueError(f"Unknown instrument '{survey.instrument}'. Known: {sorted(INSTRUMENTS)}")
    instrument = INSTRUMENTS[survey.instrument]
    storage = SurveyStorage(survey.root)
    if on_progress:
        storage.on_progress = on_progress

    # hierarchical_bwm has no single flat "dimensions" list (see
    # instruments/hierarchical_bwm.py's instrument_params shape); its
    # per-level dimensions are read directly from instrument_params by
    # _solve_hierarchical_bwm instead.
    codes: List[str] = survey.instrument_params.get("dimensions", [])

    pipeline_findings: Dict[str, Any] = {}
    setup_review_result = agent_pipeline.run_setup_review(survey, storage)
    if setup_review_result is not None:
        pipeline_findings["setup_review"] = setup_review_result
        if "error" in setup_review_result:
            print(f"Pipeline stage 'setup_review' did not complete: {setup_review_result['error']}")

    def run_one(card: AgentCard, card_path: Path) -> Dict[str, Any]:
        """{"payloads"} plus "skipped" or "pending" text. A misconfigured or
        uncredentialed agent (missing key, permission violation, bad card)
        must not take down the panel: it is skipped, with the reason."""
        try:
            key = _inputs_key(survey, card_path)
            kept = _finished_payloads(storage, card, key) if resume else None
            if kept is not None:
                (storage.agent_dir(card.agent_id) / SKIPPED_FILENAME).unlink(missing_ok=True)
                storage.notify(card.agent_id, "done", "kept from the earlier run")
                return {"payloads": kept}
            if should_stop():
                raise RunStopped("the run was stopped before this agent started")
            # Declared before the agent does anything else: its first trail
            # entry is the fact of its own spawn (DID, capabilities, model).
            agent_spawn.declare_root(storage, card, survey_id=survey.id, runtime_backend=card.runtime_backend)
            run = Agent(card, card_path, storage, should_stop=should_stop).run(
                instrument,
                survey.instrument_params,
                survey_title=survey.title,
                survey_description=survey.description,
                escalation=survey.escalation,
            )
            if should_stop() and not run.accepted:  # cut off, which is not the same as giving no valid answer
                raise RunStopped("the run was stopped before this agent had answered")
        except (ProviderError, PermissionError_, AgentCardError, OpenManusProviderError, QuestionnaireError, OSError, ValueError) as exc:
            # Answers from an earlier run stay on disk; this marks them as not part of the latest one.
            (storage.agent_dir(card.agent_id) / SKIPPED_FILENAME).write_text(
                json.dumps({"reason": str(exc) if isinstance(exc, RunStopped) else f"{type(exc).__name__}: {exc}"}), encoding="utf-8")
            storage.notify(card.agent_id, "skipped", str(exc))
            return {"payloads": [], "skipped": f"[{card.agent_id}] {type(exc).__name__}: {exc}"}
        agent_dir = storage.agent_dir(card.agent_id)
        (agent_dir / SKIPPED_FILENAME).unlink(missing_ok=True)
        result = json.loads((agent_dir / "result.json").read_text(encoding="utf-8"))
        (agent_dir / "result.json").write_text(json.dumps({**result, "inputs_sha256": key, "prompt_version": PROMPT_VERSION if survey.instrument == "questionnaire" else None}, indent=2), encoding="utf-8")
        attestation.write(agent_dir, survey.id, json.loads(card_path.read_text(encoding="utf-8")), signer_for(card))
        storage.notify(card.agent_id, "waiting for a person" if run.pending_manual else "done",
                       f"{len(run.accepted)} of {card.sampling.repeats} repeats accepted")
        pending = f"[{card.agent_id}] {run.pending_manual}" if run.pending_manual else None
        return {"payloads": [r.payload for r in run.accepted], "pending": pending}

    skipped_notices: List[str] = []
    cards: List[tuple[AgentCard, Path]] = []
    for card_path in survey.agent_cards:
        try:
            cards.append((load_card(card_path), card_path))
        except (AgentCardError, ValueError, TypeError) as exc:
            skipped_notices.append(f"[{card_path.stem}] the card could not be read: {exc}")

    outcomes: Dict[Path, Dict[str, Any]] = {}
    # Same-model agents next to each other, so a local server does not reload weights for every agent.
    queue = sorted(cards, key=lambda c: c[0].model.name)
    lanes: Dict[str, List[tuple[AgentCard, Path]]] = {}
    for card, path in queue:
        lanes.setdefault("openmanus" if card.runtime_backend == "openmanus" else card.model.provider, []).append((card, path))
    pools = [ThreadPoolExecutor(max_workers=_concurrency(lane), thread_name_prefix=f"agents-{lane}") for lane in lanes]
    try:
        futures = {pool.submit(run_one, *job): job[1] for pool, jobs in zip(pools, lanes.values()) for job in jobs}
        for future in as_completed(futures):
            outcomes[futures[future]] = future.result()
    finally:
        for pool in pools:
            pool.shutdown(wait=True, cancel_futures=True)

    agent_payloads: List[Dict[str, Any]] = []
    per_agent_meta: List[Dict[str, Any]] = []
    per_agent_detail: List[Dict[str, Any]] = []
    pending_notices: List[str] = []
    for card, card_path in cards:
        outcome = outcomes[card_path]
        if outcome.get("skipped"):
            skipped_notices.append(outcome["skipped"])
        if outcome.get("pending"):
            pending_notices.append(outcome["pending"])
        qa_status = _qa_status(storage.agents_dir / card.agent_id)
        for i, payload in enumerate(outcome["payloads"]):
            agent_payloads.append(payload)
            meta, detail = _per_agent_entries(card, qa_status, payload)
            per_agent_meta.append({**meta, "sample": i})
            per_agent_detail.append(detail)

    if should_stop():
        raise RunStopped(f"The run was stopped. {len(agent_payloads)} finished questionnaires or judgements are kept. Continue the run to do the rest.")

    if skipped_notices:
        print("Skipped agents (misconfigured or uncredentialed):")
        for notice in skipped_notices:
            print(f"  - {notice}")

    if pending_notices:
        print("Waiting on manually-pasted responses:")
        for notice in pending_notices:
            print(f"  - {notice}")

    if not agent_payloads:
        raise RuntimeError(
            "No agent produced a valid, schema-passing response; nothing to solve."
            + (" All configured agents are waiting on a manual paste; see notices above." if pending_notices else "")
            + (" Some agents were skipped; see notices above." if skipped_notices else "")
        )

    response_review_result = agent_pipeline.run_response_review(survey, storage, per_agent_detail, codes)
    if response_review_result is not None:
        pipeline_findings["response_review"] = response_review_result
        if "error" in response_review_result:
            print(f"Pipeline stage 'response_review' did not complete: {response_review_result['error']}")

    return _solve_and_write_report(
        survey, codes, storage, agent_payloads, per_agent_meta, per_agent_detail, pipeline_findings
    )


def regenerate_report(survey: SurveyConfig) -> Dict[str, Any]:
    """Re-solve and re-render the report/charts from each agent's own
    already-accepted samples/*.json on disk, without calling any provider
    or LLM. For an agent whose samples were hand-edited after the original
    run (correcting a malformed value, say), this picks up that edit; for
    every other agent it reproduces the exact same accepted payloads the
    original run already collected. Agents with no samples on disk (never
    run, or every sample was rejected) are skipped, exactly like a live
    run skips a misconfigured agent, and are reported the same way."""
    storage = SurveyStorage(survey.root)
    codes: List[str] = survey.instrument_params.get("dimensions", [])

    agent_payloads: List[Dict[str, Any]] = []
    per_agent_meta: List[Dict[str, Any]] = []
    per_agent_detail: List[Dict[str, Any]] = []
    skipped_notices: List[str] = []

    for card_path in survey.agent_cards:
        card = load_card(card_path)
        agent_dir = storage.agents_dir / card.agent_id
        samples_dir = agent_dir / "samples"
        sample_paths = sorted(samples_dir.glob("sample_*.json")) if samples_dir.exists() else []
        if (agent_dir / SKIPPED_FILENAME).exists():
            skipped_notices.append(f"[{card.agent_id}] skipped in the latest run; its older answers are not used")
            continue
        if not sample_paths:
            skipped_notices.append(f"[{card.agent_id}] no accepted samples found on disk to replay")
            continue

        qa_status = _qa_status(agent_dir)
        for i, sample_path in enumerate(sample_paths):
            payload = json.loads(sample_path.read_text(encoding="utf-8"))
            agent_payloads.append(payload)
            meta, detail = _per_agent_entries(card, qa_status, payload)
            per_agent_meta.append({**meta, "sample": i})
            per_agent_detail.append(detail)

    if skipped_notices:
        print("Skipped agents (no accepted samples to replay):")
        for notice in skipped_notices:
            print(f"  - {notice}")

    if not agent_payloads:
        raise RuntimeError(
            "No agent has any accepted sample on disk to replay; nothing to solve. "
            "Run the survey at least once first (`symphysis run`)."
        )

    return _solve_and_write_report(survey, codes, storage, agent_payloads, per_agent_meta, per_agent_detail)


def _solve_bwm(
    survey: SurveyConfig, codes: List[str], agent_payloads: List[Dict[str, Any]], per_agent_meta: List[Dict[str, Any]]
) -> Dict[str, Any]:
    agent_classical = [
        bwm_classical.solve_bwm(codes, p["best"], p["worst"], p["best_to_others"], p["others_to_worst"])
        for p in agent_payloads
    ]
    agent_bayesian = bwm_bayesian.solve(codes, agent_payloads, method="auto")

    result: Dict[str, Any] = {
        "survey_id": survey.id,
        "title": survey.title,
        "dimensions": codes,
        "instrument": "bwm",
        "agent_panel": {
            "num_agents": len(agent_payloads),
            "per_agent_meta": per_agent_meta,
            "bayesian": _bayesian_to_dict(agent_bayesian),
            "classical_consistency": [
                {"consistent": c.consistent, "cr": c.consistency_ratio} for c in agent_classical
            ],
        },
    }

    human_path_str = survey.weighting.get("human_responses_path")
    if human_path_str:
        human_path = survey.root / human_path_str
        human_responses = _load_human_responses(human_path)
        human_bayesian = bwm_bayesian.solve(codes, human_responses, method="auto")
        alphas = survey.weighting.get("alpha_sweep", [0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0])
        headline_alpha = survey.weighting.get("headline_alpha", 0.6)

        combined = bwm_bayesian.combine_panels(human_bayesian, agent_bayesian, alphas)
        result["human_panel"] = {"num_experts": len(human_responses), "bayesian": _bayesian_to_dict(human_bayesian)}
        result["hawc_bwm"] = {
            "headline_alpha": headline_alpha,
            "sweep": {str(a): _bayesian_to_dict(r) for a, r in combined.items()},
        }

    return result


def _solve_questionnaire(survey: SurveyConfig, payloads: List[Dict[str, Any]], meta: List[Dict[str, Any]]) -> Dict[str, Any]:
    samples = [{"agent_id": m["agent_id"], "sample": m["sample"], "payload": p} for m, p in zip(meta, payloads)]
    agents = {m["agent_id"]: m for m in meta}
    return {
        "survey_id": survey.id, "title": survey.title, "instrument": "questionnaire",
        "agent_panel": {"num_agents": len(agents), "num_samples": len(payloads), "per_agent_meta": list(agents.values())},
        "questions": questionnaire_solver.solve(survey.instrument_params["questionnaire"], samples),
    }


def _solve_ahp(
    survey: SurveyConfig, codes: List[str], agent_payloads: List[Dict[str, Any]], per_agent_meta: List[Dict[str, Any]]
) -> Dict[str, Any]:
    solutions = [
        ahp_solver.solve_ahp(codes, build_full_matrix(codes, p["comparisons"]))
        for p in agent_payloads
    ]
    aggregated = ahp_solver.aggregate_individual_priorities(solutions)

    individual_solutions = [
        {
            "agent_id": meta["agent_id"],
            "weights": {c: float(s.weights[i]) for i, c in enumerate(codes)},
            "lambda_max": s.lambda_max,
            "consistency_ratio": s.consistency_ratio,
            "consistent": s.consistent,
        }
        for meta, s in zip(per_agent_meta, solutions)
    ]

    return {
        "survey_id": survey.id,
        "title": survey.title,
        "dimensions": codes,
        "instrument": "ahp",
        "agent_panel": {
            "num_agents": len(agent_payloads),
            "per_agent_meta": per_agent_meta,
            "individual_solutions": individual_solutions,
            "aggregated_weights": {c: float(aggregated[i]) for i, c in enumerate(codes)},
        },
    }


def _solve_hierarchical_bwm(
    survey: SurveyConfig, agent_payloads: List[Dict[str, Any]], per_agent_meta: List[Dict[str, Any]]
) -> Dict[str, Any]:
    level_defs: List[Dict[str, Any]] = survey.instrument_params["levels"]

    level_solutions: Dict[str, hbwm_solver.LevelSolution] = {}
    levels_result: Dict[str, Any] = {}
    for lvl in level_defs:
        lid = lvl["id"]
        level_payloads = [p["levels"][lid] for p in agent_payloads]
        solution = hbwm_solver.solve_level(lvl["dimensions"], level_payloads)
        solution.level_id = lid
        level_solutions[lid] = solution
        levels_result[lid] = {
            "name": lvl.get("name", lid),
            "codes": solution.codes,
            "weights": solution.weights,
            "classical_consistency": solution.classical_consistency,
            "bayesian": solution.bayesian,
        }

    global_weights = hbwm_solver.compute_global_weights(level_defs, level_solutions)
    populated_equations = hbwm_solver.render_populated_equations(level_defs, level_solutions)

    return {
        "survey_id": survey.id,
        "title": survey.title,
        "dimensions": list(global_weights.keys()),
        "instrument": "hierarchical_bwm",
        "agent_panel": {
            "num_agents": len(agent_payloads),
            "per_agent_meta": per_agent_meta,
            "levels": levels_result,
            "global_weights": global_weights,
            "populated_equations": populated_equations,
            "composite_formula": survey.instrument_params.get("composite_formula"),
        },
    }


def _bayesian_to_dict(res: bwm_bayesian.BayesianResult) -> Dict[str, Any]:
    return {
        "criteria": res.criteria,
        "method": res.method,
        "num_experts": res.num_experts,
        "agg_mean": res.agg_mean.tolist(),
        "agg_ci_lower": res.agg_ci_lower.tolist(),
        "agg_ci_upper": res.agg_ci_upper.tolist(),
        "credal_matrix": res.credal_matrix.tolist(),
    }
