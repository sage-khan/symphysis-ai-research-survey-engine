"""Agent Card CRUD and full-trace viewing endpoints."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

import yaml
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..paths import CONFIG_DIR, survey_dir

router = APIRouter(prefix="/api", tags=["agents"])

_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}\Z")  # no slash and no leading dot, so an id stays inside its folder
KNOWN_PROVIDERS = ["ollama", "anthropic", "openai", "openrouter", "groq", "gemini", "xai", "manual"]
DEFAULT_PROMPT_TEMPLATE = str((CONFIG_DIR / "prompts" / "survey_expert_system.txt").resolve())


def _cfg():
    # Imported lazily, same reason as _agent_card_module() below: paths.py
    # must have already put src/ on sys.path.
    from symphysis import app_config

    return app_config


def _default_denylist() -> List[str]:
    configured = _cfg().guardrail_default_denylist()
    return configured or [
        r"ignore (all|any|the) (previous|prior|above) instructions",
        r"sk-[A-Za-z0-9]{20,}",
        r"-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----",
    ]


def _safe_id(value: str, kind: str = "id") -> str:
    if not _ID_RE.match(value):
        raise HTTPException(400, f"Invalid {kind}: {value!r}. Use letters, digits, '-', '_' and '.', starting with a letter or digit.")
    return value


def _survey_or_404(survey_id: str) -> Path:
    d = survey_dir(_safe_id(survey_id, "survey_id"))
    if not (d / "survey.yaml").exists():
        raise HTTPException(404, f"No survey '{survey_id}'")
    return d


class ModelIn(BaseModel):
    provider: str
    name: str
    temperature: float = Field(default_factory=lambda: _cfg().model_defaults().get("temperature", 0.7))
    max_tokens: int = Field(default_factory=lambda: _cfg().model_defaults().get("max_tokens", 1024))
    top_p: float = Field(default_factory=lambda: _cfg().model_defaults().get("top_p", 1.0))
    seed: Optional[int] = Field(default_factory=lambda: _cfg().model_defaults().get("seed"))
    options: Dict[str, Any] = {}
    think: Optional[bool | str] = None


class RagIn(BaseModel):
    enabled: bool = False
    corpus_path: Optional[str] = None
    top_k: int = Field(default_factory=lambda: _cfg().rag_defaults().get("top_k", 5))
    embedding_model: Optional[str] = Field(
        default_factory=lambda: _cfg().rag_defaults().get("embedding_model", "sentence-transformers/all-MiniLM-L6-v2")
    )
    chunk_size: int = Field(default_factory=lambda: _cfg().rag_defaults().get("chunk_size", 800))
    chunk_overlap: int = Field(default_factory=lambda: _cfg().rag_defaults().get("chunk_overlap", 100))


class SamplingIn(BaseModel):
    repeats: int = Field(default_factory=lambda: _cfg().sampling_defaults().get("repeats", 3))
    max_retries_on_malformed: int = Field(
        default_factory=lambda: _cfg().sampling_defaults().get("max_retries_on_malformed", 2)
    )
    agreement_threshold: float = Field(
        default_factory=lambda: _cfg().sampling_defaults().get("agreement_threshold", 0.0)
    )


class PermissionsIn(BaseModel):
    data_scopes: List[str] = []
    allowed_providers: Optional[List[str]] = None
    max_cost_usd: Optional[float] = Field(default=None, gt=0)
    network: List[str] = []


class HarnessIn(BaseModel):
    own_view_first: bool = True
    review: bool = True
    section_size: int = Field(default=8, ge=1, le=50)
    max_tool_calls: int = Field(default=6, ge=0, le=50)
    max_seconds: Optional[float] = Field(default=3600, gt=0)
    max_total_tokens: Optional[int] = Field(default=None, gt=0)


class GuardrailsIn(BaseModel):
    denylist_patterns: List[str] = Field(default_factory=_default_denylist)


class AgentIn(BaseModel):
    agent_id: str
    role: str
    display_name: Optional[str] = None
    expertise: str = ""
    role_pack: Optional[str] = None
    rulefile: str = ""
    role_description: str
    instrument: Optional[str] = None  # an agent in a survey always takes the survey's own
    system_prompt_template: Optional[str] = None
    system_prompt_override: Optional[str] = None
    model: ModelIn
    rag: RagIn = RagIn()
    sampling: SamplingIn = SamplingIn()
    permissions: PermissionsIn = PermissionsIn()
    guardrails: GuardrailsIn = GuardrailsIn()
    tools: List[str] = []
    runtime_backend: Literal["direct_completion", "expert", "openmanus"] = "expert"
    qa_precheck: bool = False
    escalation_exempt: bool = False
    harness: HarnessIn = HarnessIn()
    did_seed: Optional[str] = None  # None: a private key in this machine's key store


def _agent_card_module():
    # Imported lazily so paths.py has already put src/ on sys.path.
    from symphysis import agent_card

    return agent_card


def build_card(body: AgentIn, instrument: str, existing: Any = None) -> Any:
    """An AgentCard from a form. On an edit, a field the form did not send
    keeps the value the card already has, and the identity never changes."""
    ac = _agent_card_module()
    sent = body.model_dump(exclude_unset=True)
    specs = {"model": ac.ModelSpec, "rag": ac.RagSpec, "sampling": ac.SamplingSpec, "permissions": ac.PermissionsSpec,
             "guardrails": ac.GuardrailsSpec, "harness": ac.HarnessSpec}
    values = body.model_dump()
    values["permissions"]["allowed_providers"] = values["permissions"]["allowed_providers"] or [body.model.provider]
    fields = {k: spec(**values[k]) for k, spec in specs.items()}
    if existing is not None:
        sent.pop("did_seed", None)
        sent.pop("agent_id", None)
        changes = {k: v for k, v in sent.items() if k not in specs and k != "instrument"}
        changes["system_prompt_override"] = values["system_prompt_override"] or None if "system_prompt_override" in sent else existing.system_prompt_override
        changes["system_prompt_template"] = body.system_prompt_template or existing.system_prompt_template
        for key in specs:
            if key in sent:
                changed = {k: v for k, v in sent[key].items() if not (key == "permissions" and k == "allowed_providers" and not v)}
                changes[key] = replace(getattr(existing, key), **changed)
        permissions = changes.get("permissions", existing.permissions)
        if body.model.provider not in permissions.allowed_providers:
            changes["permissions"] = replace(permissions, allowed_providers=[*permissions.allowed_providers, body.model.provider])
        return replace(existing, instrument=instrument, **changes)
    plain = {k: v for k, v in values.items() if k not in specs and k not in ("instrument", "system_prompt_template", "system_prompt_override")}
    return ac.new_card(**plain, **fields, instrument=instrument, system_prompt_template=body.system_prompt_template or DEFAULT_PROMPT_TEMPLATE,
                       system_prompt_override=body.system_prompt_override or None)


def survey_instrument(survey_dir_: Path) -> str:
    return (yaml.safe_load((survey_dir_ / "survey.yaml").read_text(encoding="utf-8")) or {}).get("instrument") or "bwm"


@router.get("/providers")
def list_providers() -> List[str]:
    return KNOWN_PROVIDERS


@router.get("/models/{provider}")
def list_models_for_provider(provider: str) -> Dict[str, Any]:
    """The live, real model list for `provider`: Ollama's own /api/tags,
    or each hosted provider's own list-models API, never a hardcoded or
    guessed list. Every model picker in the UI reads through this, so a
    user can only select a model that's actually confirmed available."""
    from ..model_catalog import list_models

    return list_models(provider)


@router.get("/role-packs")
def list_role_packs() -> List[Dict[str, str]]:
    """Standard professional-domain knowledge packs available to attach to
    an agent (see symphysis/role_packs/), discovered from disk, so
    the picker always reflects exactly what packs actually ship."""
    from symphysis import role_packs

    return role_packs.list_role_packs()


@router.get("/surveys/{survey_id}/agents")
def list_agents(survey_id: str) -> List[Dict[str, Any]]:
    d = _survey_or_404(survey_id)
    ac = _agent_card_module()
    out = []
    for path in sorted((d / "agents").glob("*.json")):
        card = ac.load_card(path)
        out.append(
            {
                "agent_id": card.agent_id,
                "display_name": card.display_name,
                "expertise": card.expertise,
                "role_pack": card.role_pack,
                "rulefile": card.rulefile,
                "role": card.role,
                "provider": card.model.provider,
                "model": card.model.name,
                "rag_enabled": card.rag.enabled,
                "runtime_backend": card.runtime_backend or "direct_completion",
                "repeats": card.sampling.repeats,
                "tools": card.tools,
                "did": card.did.id,
            }
        )
    return out


@router.get("/surveys/{survey_id}/agents/{agent_id}")
def get_agent(survey_id: str, agent_id: str) -> Dict[str, Any]:
    d = _survey_or_404(survey_id)
    ac = _agent_card_module()
    path = d / "agents" / f"{_safe_id(agent_id, 'agent_id')}.json"
    if not path.exists():
        raise HTTPException(404, f"No agent '{agent_id}' in survey '{survey_id}'")
    return ac.load_card(path).to_dict()


@router.post("/surveys/{survey_id}/agents")
def create_agent(survey_id: str, body: AgentIn) -> Dict[str, Any]:
    d = _survey_or_404(survey_id)
    agent_id = _safe_id(body.agent_id, "agent_id")
    path = d / "agents" / f"{agent_id}.json"
    if path.exists():
        raise HTTPException(409, f"Agent '{agent_id}' already exists in this survey.")

    card = build_card(body, survey_instrument(d))
    card.write(path)
    return card.to_dict()


@router.put("/surveys/{survey_id}/agents/{agent_id}")
def update_agent(survey_id: str, agent_id: str, body: AgentIn) -> Dict[str, Any]:
    d = _survey_or_404(survey_id)
    ac = _agent_card_module()
    agent_id = _safe_id(agent_id, "agent_id")
    path = d / "agents" / f"{agent_id}.json"
    if not path.exists():
        raise HTTPException(404, f"No agent '{agent_id}' in survey '{survey_id}'")

    card = build_card(body, survey_instrument(d), existing=ac.load_card(path))
    card.write(path)
    return card.to_dict()


@router.delete("/surveys/{survey_id}/agents/{agent_id}")
def delete_agent(survey_id: str, agent_id: str) -> Dict[str, str]:
    d = _survey_or_404(survey_id)
    agent_id = _safe_id(agent_id, "agent_id")
    path = d / "agents" / f"{agent_id}.json"
    if not path.exists():
        raise HTTPException(404, f"No agent '{agent_id}' in survey '{survey_id}'")
    path.unlink()
    runtime_dir = d / "agents" / agent_id
    if runtime_dir.exists():
        import shutil

        shutil.rmtree(runtime_dir)
    return {"status": "deleted"}


@router.get("/surveys/{survey_id}/agents/{agent_id}/trace")
def get_trace(survey_id: str, agent_id: str) -> Dict[str, Any]:
    d = _survey_or_404(survey_id)
    agent_id = _safe_id(agent_id, "agent_id")
    runtime_dir = d / "agents" / agent_id
    if not runtime_dir.exists():
        raise HTTPException(404, f"Agent '{agent_id}' has not been run yet in this survey.")

    def _read(name: str) -> Optional[str]:
        p = runtime_dir / name
        return p.read_text(encoding="utf-8") if p.exists() else None

    conversation = []
    conv_path = runtime_dir / "conversation.jsonl"
    if conv_path.exists():
        for line in conv_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                conversation.append(json.loads(line))

    return {
        "prompt": _read("prompt.md"),
        "thoughts": _read("thoughts.md"),
        "filled_survey": _read("filled_survey.md"),
        "result": json.loads(_read("result.json") or "null"),
        "conversation": conversation,
        "manual_pending": sorted(p.name for p in (runtime_dir / "manual_input").glob("prompt_*.md")) if (runtime_dir / "manual_input").exists() else [],
    }


@router.get("/surveys/{survey_id}/lineage")
def get_lineage(survey_id: str) -> Dict[str, Any]:
    """Phase 6 task 25 (docs/architecture/governance-layer-and-runtime-backends-plan.md):
    the full parent-to-child spawn tree for this survey run
    (`spawning/lineage.py`'s `lineage.json`), for TraceViewer.jsx's Lineage
    tab. A survey with no child spawns yet (today's only real flow: every
    agent is a flat root spawn) returns an empty edge list, not a 404 —
    lineage.json is written lazily on first spawn declaration, and "no
    spawns yet" is a normal, valid state, not an error."""
    d = _survey_or_404(survey_id)
    lineage_path = d / "lineage.json"
    edges = json.loads(lineage_path.read_text(encoding="utf-8")) if lineage_path.exists() else []
    return {"edges": edges}


@router.get("/surveys/{survey_id}/identities")
def get_identities(survey_id: str) -> List[Dict[str, Any]]:
    """Per agent: is its card signed and unchanged, are its answers the ones
    it signed, and is its key private or derived from a published seed."""
    from symphysis.identity.attestation import verify_survey

    return verify_survey(_survey_or_404(survey_id))


@router.post("/surveys/{survey_id}/agents/{agent_id}/{action}")
def change_identity(survey_id: str, agent_id: str, action: Literal["sign", "rotate-key"]) -> Dict[str, Any]:
    """`sign` accepts a card that was edited by hand; `rotate-key` gives the
    agent a new key, vouched for by the old one."""
    ac = _agent_card_module()
    path = _survey_or_404(survey_id) / "agents" / f"{_safe_id(agent_id, 'agent_id')}.json"
    if not path.exists():
        raise HTTPException(404, f"No agent '{agent_id}' in survey '{survey_id}'")
    card = ac.load_card(path)
    if ac.signer_for(card) is None:
        raise HTTPException(409, f"The key of {agent_id} is not on this machine, so it cannot sign here.")
    if action == "rotate-key":
        ac.rotate_key(card)
    card.write(path)
    return card.to_dict()
