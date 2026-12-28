"""In-process background-run tracker.

A survey run calls real LLMs and a PyMC sampler, both slow enough that they
must not block the request/response cycle. This is a single-process,
in-memory tracker (a dict + a thread per run), adequate for one person
running this as an internal tool, not a distributed job queue.
"""

from __future__ import annotations

import threading
import time
import traceback
from pathlib import Path
from typing import Any, Dict, Optional

_STATUS: Dict[str, Dict[str, Any]] = {}
_STOP: Dict[str, threading.Event] = {}
_LOCK = threading.Lock()


def set_status(survey_id: str, status: str, message: Optional[str] = None) -> None:
    with _LOCK:
        _STATUS[survey_id] = {**_STATUS.get(survey_id, {}), "status": status, "message": message}


def get_status(survey_id: str) -> Dict[str, Any]:
    """`agents` holds, per agent, what it is doing right now and since when."""
    with _LOCK:
        current = _STATUS.get(survey_id, {"status": "idle", "message": None})
        return {**current, "agents": {k: dict(v) for k, v in current.get("agents", {}).items()}}


def stop_run(survey_id: str) -> None:
    with _LOCK:
        if survey_id in _STOP and _STATUS[survey_id]["status"] == "running":
            _STOP[survey_id].set()
            _STATUS[survey_id]["stopping"] = True


def start_run(survey_id: str, survey_root: Path, resume: bool = False) -> None:
    stop = threading.Event()
    with _LOCK:  # check and claim in one step, or two quick clicks start two runs
        if _STATUS.get(survey_id, {}).get("status") == "running":
            raise RuntimeError(f"Survey '{survey_id}' is already running.")
        _STATUS[survey_id] = {"status": "running", "message": None, "agents": {}, "started_at": time.time()}
        _STOP[survey_id] = stop

    def _progress(agent_id: str, activity: str, detail: str) -> None:
        with _LOCK:
            agent = _STATUS[survey_id]["agents"].setdefault(agent_id, {"started_at": time.time(), "steps": 0})
            agent.update(activity=activity, detail=detail, at=time.time(), steps=agent["steps"] + 1)

    def _run() -> None:
        from symphysis.budget import RunStopped
        from symphysis.config import load_survey_config
        from symphysis.orchestrator import run_survey

        try:
            run_survey(load_survey_config(survey_root), resume=resume, on_progress=_progress, should_stop=stop.is_set)
            set_status(survey_id, "complete")
        except RunStopped as exc:
            set_status(survey_id, "stopped", message=str(exc))
        except Exception as exc:  # noqa: BLE001 - report to the UI, don't crash the server
            # A run where every agent is waiting on a manually-pasted response
            # is not an error, it's expected and self-resolves once the human
            # pastes their replies and re-runs. orchestrator.run_survey's
            # message says so explicitly; surface that as a distinct status
            # rather than the red "error" state a real failure gets.
            if "waiting on a manual paste" in str(exc):
                set_status(survey_id, "pending_manual", message=str(exc).split("\n\n")[0])
            else:
                traceback.print_exc()  # the trace is for the server log; the page shows the reason
                set_status(survey_id, "error", message=str(exc))

    threading.Thread(target=_run, daemon=True, name=f"survey-run-{survey_id}").start()
