"""Run one round of the TrustRouter agent panel of December 2026 on the DGX Spark's Ollama.

Usage (repository root, venv active, OLLAMA_BASE_URL set to the Spark):
    python3 scripts/run_trustrouter_agent_panel_dec2026.py r1 [--models slug,slug] [--rerun-agent SURVEY AGENT_ID]

Behaviour:
- Runs model by model (each model is loaded once and answers all its comparisons), in the order of MODELS in the
  builder script, then comparison by comparison, then agent by agent.
- Waits while Ollama holds a model that is not one of ours, so another user's job is never evicted (pre-registration,
  open decision 4). It polls /api/ps every two minutes and logs each wait.
- After the first call of each model, checks that Ollama runs it fully on the GPU (size_vram equals size). A model
  that is not fully on the GPU is a harness error: the run stops for that model and the ledger says so.
- Resumable: an agent whose result.json already holds one typed outcome per planned sample is skipped, unless it is
  named with --rerun-agent.
- Writes a ledger (runs/<round>-ledger.jsonl) with one line per agent run: survey, agent, DID, model, start and end
  time, typed outcomes, accepted count, engine fingerprint. Interim copies of the small files are pushed by the
  separate sync script, not here.
- Does not solve or report; that is done afterwards with `symphysis report` and the paper's nested model.

Author: Muhammad Danyal Khan.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from build_trustrouter_agent_panel_dec2026 import MODELS, OUT  # noqa: E402
from symphysis import integrity  # noqa: E402
from symphysis.agent import Agent  # noqa: E402
from symphysis.agent_card import load_card  # noqa: E402
from symphysis.audit.logger import SurveyStorage  # noqa: E402
from symphysis.config import load_survey_config  # noqa: E402
from symphysis.orchestrator import INSTRUMENTS  # noqa: E402
from symphysis.spawning import spawn as agent_spawn  # noqa: E402

BASE = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
OURS = {m for m, _, _ in MODELS}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def log(msg: str) -> None:
    print(f"[{now()}] {msg}", flush=True)


def loaded() -> list:
    return requests.get(f"{BASE}/api/ps", timeout=15).json().get("models", [])


def wait_until_free() -> None:
    while True:
        try:
            foreign = [m["name"] for m in loaded() if m["name"] not in OURS]
        except requests.RequestException as exc:
            log(f"WAIT: Ollama not reachable ({exc}); retry in 120 s")
            time.sleep(120)
            continue
        if not foreign:
            return
        log(f"WAIT: another user's model is loaded ({', '.join(foreign)}); retry in 120 s")
        time.sleep(120)


def gpu_check(model: str) -> dict:
    for m in loaded():
        if m["name"] == model:
            full = m.get("size_vram") == m.get("size")
            return {"model": model, "size": m.get("size"), "size_vram": m.get("size_vram"), "full_gpu": full,
                    "context_length": m.get("context_length"), "digest": m.get("digest")}
    return {"model": model, "full_gpu": None, "error": "model not loaded after call"}


def complete(agent_dir: Path, repeats: int) -> bool:
    res = agent_dir / "result.json"
    if not res.exists():
        return False
    outcomes = json.loads(res.read_text()).get("sample_outcomes", [])
    return len(outcomes) == repeats


def run_agent(survey_dir: Path, card_path: Path, ledger: Path) -> dict:
    survey = load_survey_config(survey_dir)
    storage = SurveyStorage(survey.root)
    card = load_card(card_path)
    start = now()
    entry = {"survey": str(survey_dir.relative_to(OUT)), "agent_id": card.agent_id, "did": card.did.id,
             "model": card.model.name, "seed": card.model.seed, "repeats": card.sampling.repeats, "start": start}
    try:
        agent_spawn.declare_root(storage, card, survey_id=survey.id, runtime_backend=card.runtime_backend)
        run = Agent(card, card_path, storage).run(
            INSTRUMENTS[survey.instrument], survey.instrument_params, survey_title=survey.title,
            survey_description=survey.description, escalation=survey.escalation)
        entry.update(outcomes=[o["outcome"] for o in run.sample_outcomes], accepted=len(run.accepted),
                     rejected=len(run.rejected),
                     engine=next((r.raw.get("_engine") for r in run.raw_completions if r.raw.get("_engine")), None))
    except Exception as exc:  # recorded as a harness error of the whole agent run, never dropped
        entry.update(outcomes=["harness_error"] * card.sampling.repeats, accepted=0,
                     error=f"{type(exc).__name__}: {exc}")
    entry["end"] = now()
    with ledger.open("a") as f:
        f.write(json.dumps(entry) + "\n")
    integrity.write_manifest(survey.root)
    return entry


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("round")
    ap.add_argument("--models", default="")
    ap.add_argument("--rerun-agent", nargs=2, metavar=("SURVEY", "AGENT_ID"))
    a = ap.parse_args()
    round_dir = OUT / a.round
    ledger = ROOT / "runs" / f"{a.round}-ledger.jsonl"
    ledger.parent.mkdir(exist_ok=True)

    if a.rerun_agent:
        sd = round_dir / a.rerun_agent[0]
        wait_until_free()
        e = run_agent(sd, sd / "agents" / f"{a.rerun_agent[1]}.json", ledger)
        log(f"RERUN {e['agent_id']}: {e['outcomes']}")
        return

    wanted = [s for s in a.models.split(",") if s] or [slug for _, slug, _ in MODELS]
    for model, slug, _ in MODELS:
        if slug not in wanted:
            continue
        surveys = sorted(p for p in round_dir.iterdir() if p.is_dir() and (p.name == slug or p.name.endswith(f"__{slug}")))
        checked = False
        failed_in_row = 0
        for sd in surveys:
            for cp in sorted((sd / "agents").glob("*.json")):
                card = load_card(cp)
                if complete(sd / "agents" / card.agent_id, card.sampling.repeats):
                    continue
                wait_until_free()
                e = run_agent(sd, cp, ledger)
                log(f"{sd.name} {card.agent_id}: {e['outcomes']} {e.get('error', '')}")
                failed_in_row = failed_in_row + 1 if set(e["outcomes"]) == {"harness_error"} else 0
                if failed_in_row >= 2:
                    # Two agents in a row with only harness errors (model not loadable, server down): stop this
                    # model instead of recording the same failure for every remaining agent; fix, then resume.
                    log(f"STOP {model}: two agents in a row with only harness errors; fix and resume")
                    break
                if not checked:
                    g = gpu_check(model)
                    with (ROOT / "runs" / f"{a.round}-gpu-checks.jsonl").open("a") as f:
                        f.write(json.dumps({**g, "time": now()}) + "\n")
                    log(f"GPU check {model}: {g}")
                    if g.get("full_gpu") is False:
                        log(f"STOP {model}: not fully on the GPU; harness error, see gpu-checks")
                        break
                    checked = g.get("full_gpu") is True
            else:
                continue
            break
    log("round finished")


if __name__ == "__main__":
    main()
