"""Survey CRUD, document parsing, run, results, and download endpoints."""

from __future__ import annotations

import io
import json
import re
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from .. import runs
from ..analytics import compute_analytics
from ..paths import SURVEYS_ROOT, survey_dir

from symphysis.intake import MAX_BYTES, IntakeError, read_survey  # noqa: E402 - `paths` puts src/ on the path
from symphysis.questionnaire import QuestionnaireError, normalise, with_codes  # noqa: E402

router = APIRouter(prefix="/api/surveys", tags=["surveys"])

_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}\Z")  # no slash and no leading dot, so an id stays inside its folder


def _safe_id(value: str, kind: str = "id") -> str:
    if not _ID_RE.match(value):
        raise HTTPException(400, f"Invalid {kind}: {value!r}. Use letters, digits, '-', '_' and '.', starting with a letter or digit.")
    return value


def _existing_survey_dir(survey_id: str) -> Path:
    d = survey_dir(_safe_id(survey_id, "survey_id"))
    if not (d / "survey.yaml").exists():
        raise HTTPException(404, f"No survey '{survey_id}'")
    return d


class CriterionIn(BaseModel):
    code: str
    label: str


class CreateSurveyIn(BaseModel):
    id: str
    title: str
    description: str = ""
    instrument: str = "bwm"
    criteria: List[CriterionIn] = []
    questionnaire: Optional[Dict[str, Any]] = None
    headline_alpha: float = 0.6
    alpha_sweep: List[float] = [0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0]


class RenameSurveyIn(BaseModel):
    title: str


class SurveyRulefileIn(BaseModel):
    content: str


@router.get("")
def list_surveys() -> List[Dict[str, Any]]:
    out = []
    for d in sorted(SURVEYS_ROOT.iterdir()):
        survey_yaml = d / "survey.yaml"
        if not survey_yaml.exists():
            continue
        data = yaml.safe_load(survey_yaml.read_text(encoding="utf-8")) or {}
        agents_dir = d / "agents"
        agent_count = len(list(agents_dir.glob("*.json"))) if agents_dir.exists() else 0
        out.append(
            {
                "id": data.get("id", d.name),
                "title": data.get("title", d.name),
                "description": data.get("description", ""),
                "instrument": data.get("instrument"),
                "agent_count": agent_count,
                "has_results": (d / "report" / "combined_results.json").exists(),
                "run_status": runs.get_status(d.name)["status"],
                "created_at": data.get("created_at"),
            }
        )
    return out


@router.get("/{survey_id}")
def get_survey(survey_id: str) -> Dict[str, Any]:
    d = _existing_survey_dir(survey_id)
    data = yaml.safe_load((d / "survey.yaml").read_text(encoding="utf-8")) or {}
    return {**data, "run_status": runs.get_status(survey_id)}


def _editable(draft: Dict[str, Any]) -> Dict[str, Any]:
    if draft.get("questionnaire"):
        with_codes(draft["questionnaire"])
    return draft


@router.post("/parse")
async def parse_document(file: UploadFile = File(...)) -> Dict[str, Any]:
    """Reads the document; nothing is saved. The person checks the questions
    and sends them to POST /api/surveys."""
    data = await file.read(MAX_BYTES + 1)
    try:
        return _editable(read_survey(file.filename or "", data))
    except IntakeError as exc:
        raise HTTPException(400, str(exc)) from exc


class ReadWithModelIn(BaseModel):
    text: str
    provider: str = "ollama"
    model: str


@router.post("/parse-with-model")
def parse_with_model(body: ReadWithModelIn) -> Dict[str, Any]:
    """For documents whose layout defeats the ordinary reader. The model may
    only mark questions that occur word for word in the text."""
    from symphysis.intake.assisted import read_with_model
    from symphysis.providers import ProviderError, get_provider

    try:
        return _editable(read_with_model(body.text, get_provider(body.provider), body.model))
    except IntakeError as exc:
        raise HTTPException(422, str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(502, str(exc)) from exc


class ProposeConceptIn(BaseModel):
    concept: str
    provider: str = "ollama"
    model: str


@router.post("/propose-concept")
def propose_concept(body: ProposeConceptIn) -> Dict[str, Any]:
    """An LLM call, nothing written to disk: given a plain-language study
    description, draft a title, description, instrument choice with
    justification, and a criteria list for the researcher to review, edit,
    and submit through the normal POST /api/surveys below. Mirrors the
    agent proposer's propose-then-approve shape, applied to the survey
    itself rather than its agent panel."""
    from ..survey_proposer import SurveyProposalError, propose_survey_concept

    try:
        return propose_survey_concept(body.concept, body.provider, body.model)
    except SurveyProposalError as exc:
        raise HTTPException(502, f"{exc} Raw response: {exc.raw_text[:800]}") from exc


@router.post("")
def create_survey(body: CreateSurveyIn) -> Dict[str, Any]:
    survey_id = _safe_id(body.id, "id")
    d = survey_dir(survey_id)
    if (d / "survey.yaml").exists():
        raise HTTPException(409, f"Survey '{survey_id}' already exists.")
    if body.instrument == "questionnaire":
        params = {"questionnaire": _checked(body.questionnaire)}
    elif body.instrument not in ("bwm", "ahp"):
        raise HTTPException(400, f"Surveys of type '{body.instrument}' are set up in survey.yaml, not here.")
    elif not body.criteria:
        raise HTTPException(400, "At least one criterion is required.")

    else:
        params = {"dimensions": [c.code for c in body.criteria], "dimension_labels": {c.code: c.label for c in body.criteria}}

    (d / "agents").mkdir(parents=True, exist_ok=True)
    survey_yaml = {
        "id": survey_id,
        "title": body.title,
        "description": body.description,
        "instrument": body.instrument,
        "instrument_params": params,
        "weighting": {
            "headline_alpha": body.headline_alpha,
            "alpha_sweep": body.alpha_sweep,
        },
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    (d / "survey.yaml").write_text(yaml.dump(survey_yaml, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return get_survey(survey_id)


def _checked(questionnaire: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    try:
        return normalise(questionnaire or {})
    except (QuestionnaireError, TypeError, ValueError, AttributeError) as exc:
        raise HTTPException(422, "\n".join(getattr(exc, "problems", [f"The questionnaire cannot be read: {exc}"]))) from exc


@router.put("/{survey_id}/questionnaire")
def set_questionnaire(survey_id: str, body: Dict[str, Any]) -> Dict[str, Any]:
    """Replaces the questions. Refused once answers exist, because they were
    given to the old wording."""
    d = _existing_survey_dir(survey_id)
    data = yaml.safe_load((d / "survey.yaml").read_text(encoding="utf-8")) or {}
    if data.get("instrument") != "questionnaire":
        raise HTTPException(409, "This survey does not use a questionnaire.")
    if runs.get_status(survey_id)["status"] == "running" or any(d.glob("agents/*/result.json")):
        raise HTTPException(409, "Agents have already answered these questions. Make a new survey for a new wording.")
    data["instrument_params"] = {"questionnaire": _checked(body)}
    (d / "survey.yaml").write_text(yaml.dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return get_survey(survey_id)


@router.patch("/{survey_id}")
def rename_survey(survey_id: str, body: RenameSurveyIn) -> Dict[str, Any]:
    """Renames a survey's display title. The survey_id itself (the URL slug
    and directory name) is intentionally immutable: every agent card's
    permissions.data_scopes and rag.corpus_path bake in the literal
    `surveys/<id>/...` path, so renaming the id would require rewriting
    every agent card in the survey too. The title is what's shown everywhere
    in the UI; this is what "renaming a project" means in practice."""
    d = _existing_survey_dir(survey_id)
    data = yaml.safe_load((d / "survey.yaml").read_text(encoding="utf-8")) or {}
    if not body.title.strip():
        raise HTTPException(400, "Title cannot be empty.")
    data["title"] = body.title.strip()
    (d / "survey.yaml").write_text(yaml.dump(data, sort_keys=False), encoding="utf-8")
    return get_survey(survey_id)


@router.delete("/{survey_id}")
def delete_survey(survey_id: str) -> Dict[str, str]:
    d = _existing_survey_dir(survey_id)
    if runs.get_status(survey_id)["status"] == "running":
        raise HTTPException(409, "This survey is running. Stop it first.")
    shutil.rmtree(d)
    return {"status": "deleted"}


@router.get("/{survey_id}/rulefile")
def get_survey_rulefile(survey_id: str) -> Dict[str, str]:
    """This survey's own rules, applied to every agent in it: between the
    global rulefile (every survey) and an individual agent's own rulefile
    (see Agent._rules_section). Empty by default, no separate file until
    something is actually saved here."""
    d = _existing_survey_dir(survey_id)
    path = d / "rulefile.md"
    return {"content": path.read_text(encoding="utf-8") if path.exists() else ""}


@router.put("/{survey_id}/rulefile")
def set_survey_rulefile(survey_id: str, body: SurveyRulefileIn) -> Dict[str, str]:
    d = _existing_survey_dir(survey_id)
    (d / "rulefile.md").write_text(body.content, encoding="utf-8")
    return {"content": body.content}


@router.get("/{survey_id}/preflight")
def preflight_survey(survey_id: str) -> Dict[str, Any]:
    """Whether every provider this survey's agents actually use is
    reachable right now (Ollama running with models pulled, hosted-provider
    API keys set), checked before the Run button is used, not discovered
    partway through a run. See symphysis.preflight for the same check the
    CLI runs, printed as its first verbose output."""
    from symphysis.preflight import check_agent_card_paths_providers, status_to_dict

    d = _existing_survey_dir(survey_id)
    card_paths = sorted((d / "agents").glob("*.json"))
    statuses = check_agent_card_paths_providers(card_paths)
    return {"providers": [status_to_dict(s) for s in statuses], "all_ok": all(s.ok for s in statuses)}


@router.post("/{survey_id}/run")
def run_survey_endpoint(survey_id: str, resume: bool = False) -> Dict[str, Any]:
    d = _existing_survey_dir(survey_id)
    agents_dir = d / "agents"
    if not list(agents_dir.glob("*.json")):
        raise HTTPException(400, "This survey has no agents yet. Add at least one before running.")
    try:
        runs.start_run(survey_id, d, resume=resume)
    except RuntimeError as exc:
        raise HTTPException(409, str(exc)) from exc
    return runs.get_status(survey_id)


@router.post("/{survey_id}/stop")
def stop_survey(survey_id: str) -> Dict[str, Any]:
    """The run ends after the model calls now in progress. Finished agents
    are kept, and a run with resume=true continues from there."""
    _existing_survey_dir(survey_id)
    runs.stop_run(survey_id)
    return runs.get_status(survey_id)


@router.get("/{survey_id}/responses.csv")
def get_responses_csv(survey_id: str):
    from fastapi.responses import FileResponse

    path = _existing_survey_dir(survey_id) / "report" / "responses.csv"
    if not path.exists():
        raise HTTPException(404, "No answers yet; run the survey first.")
    return FileResponse(path, media_type="text/csv", filename=f"{survey_id}-responses.csv")


@router.get("/{survey_id}/run-status")
def run_status(survey_id: str) -> Dict[str, Any]:
    _existing_survey_dir(survey_id)
    return runs.get_status(survey_id)


@router.get("/{survey_id}/results")
def get_results(survey_id: str) -> Dict[str, Any]:
    d = _existing_survey_dir(survey_id)
    combined_path = d / "report" / "combined_results.json"
    report_path = d / "report" / "report.md"
    if not combined_path.exists():
        raise HTTPException(404, "No results yet; run the survey first.")
    return {
        "combined_results": json.loads(combined_path.read_text(encoding="utf-8")),
        "report_markdown": report_path.read_text(encoding="utf-8") if report_path.exists() else "",
        "charts": [p.name for p in sorted((d / "report" / "charts").glob("*.png"))] if (d / "report" / "charts").exists() else [],
    }


@router.get("/{survey_id}/analytics")
def get_analytics(survey_id: str) -> Dict[str, Any]:
    """Weight-elicitation analytics: every accepted sample's Best/Worst pick
    and reasoning, grouped by agent, plus a Best/Worst frequency count per
    criterion and an honest accounting of which configured agents didn't
    contribute (and why: skipped, zero-accepted, pending manual, not run).
    Derived entirely from what's on disk; never fabricates a result for an
    agent that didn't produce one."""
    d = _existing_survey_dir(survey_id)
    is_running = runs.get_status(survey_id)["status"] == "running"
    return compute_analytics(d, is_running=is_running)


@router.get("/{survey_id}/charts/{chart_name}")
def get_chart(survey_id: str, chart_name: str):
    from fastapi.responses import FileResponse

    d = _existing_survey_dir(survey_id)
    if not re.match(r"^[a-zA-Z0-9_.-]+\.png$", chart_name):
        raise HTTPException(400, "Invalid chart filename.")
    path = d / "report" / "charts" / chart_name
    if not path.exists():
        raise HTTPException(404, "Chart not found.")
    return FileResponse(path, media_type="image/png")


@router.get("/{survey_id}/integrity")
def get_integrity_manifest(survey_id: str) -> Dict[str, Any]:
    """The SHA-256 manifest written right after this survey's last run (see
    orchestrator.run_survey), if one exists yet. This is the record to cite
    or archive; verify_integrity below is how to check it still matches."""
    from symphysis import integrity

    d = _existing_survey_dir(survey_id)
    manifest = integrity.load_manifest(d)
    if manifest is None:
        raise HTTPException(404, "No integrity manifest yet; run the survey first.")
    return manifest


@router.get("/{survey_id}/verify-integrity")
def verify_integrity(survey_id: str) -> Dict[str, Any]:
    """Recomputes every file's hash right now and compares against the
    stored manifest: an honest pass/fail, not a similarity score. Use this
    to confirm a survey folder (this copy, or one received from someone
    else) has not been altered since its manifest was generated."""
    from symphysis import integrity

    d = _existing_survey_dir(survey_id)
    result = integrity.verify(d)
    if result.manifest_root_hash is None:
        raise HTTPException(404, "No integrity manifest yet; run the survey first.")
    return integrity.verification_to_dict(result)


@router.get("/{survey_id}/download")
def download_survey(survey_id: str):
    d = _existing_survey_dir(survey_id)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in d.rglob("*"):
            if path.is_file():
                zf.write(path, arcname=str(path.relative_to(d.parent)))
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{survey_id}.zip"'},
    )
