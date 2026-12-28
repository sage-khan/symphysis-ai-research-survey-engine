"""The Agent Card: one portable JSON file that fully defines a spawnable
agent.

Give someone this JSON (and, if the DID is deterministic, the shared
master seed) and they can respawn an identical agent, anywhere, without
reading this app's source.

Every field that shapes agent behaviour lives in the card. Nothing about
prompts, hyperparameters, permissions, or identity is hardcoded in Python.
"""

from __future__ import annotations

import json
import platform
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import __version__ as RUNTIME_VERSION
from . import app_config
from .identity import keystore
from .identity.did import AgentIdentity

SCHEMA_VERSION = "1.0"
RUNTIME_BACKENDS = ("direct_completion", "expert", "openmanus")


class AgentCardError(Exception):
    pass


def _model_default(key: str, fallback: Any) -> Any:
    # Read through app_config (config/defaults.yaml, overridable via
    # Settings -> Config) rather than a literal, so changing the default
    # for newly-created agents never requires a code change. `fallback`
    # only applies if the config file itself is missing/unreadable.
    return app_config.model_defaults().get(key, fallback)


def _sampling_default(key: str, fallback: Any) -> Any:
    return app_config.sampling_defaults().get(key, fallback)


def _rag_default(key: str, fallback: Any) -> Any:
    return app_config.rag_defaults().get(key, fallback)


@dataclass
class ModelSpec:
    provider: str
    name: str
    temperature: float = field(default_factory=lambda: _model_default("temperature", 0.7))
    max_tokens: int = field(default_factory=lambda: _model_default("max_tokens", 1024))
    top_p: float = field(default_factory=lambda: _model_default("top_p", 1.0))
    seed: Optional[int] = field(default_factory=lambda: _model_default("seed", None))
    model_hash: Optional[str] = None  # optional content/digest binding, if the provider reports one
    # Provider-specific options passed through unchanged (Ollama: merged into
    # its "options", e.g. {"num_ctx": 16384}); empty for every older card.
    options: Dict[str, Any] = field(default_factory=dict)
    # Ollama top-level "think" (True/False or "low"/"medium"/"high"); None
    # leaves each model in its default reasoning mode.
    think: Any = None


@dataclass
class RagSpec:
    enabled: bool = False
    corpus_path: Optional[str] = None
    top_k: int = field(default_factory=lambda: _rag_default("top_k", 5))
    embedding_model: Optional[str] = field(default_factory=lambda: _rag_default("embedding_model", None))
    chunk_size: int = field(default_factory=lambda: _rag_default("chunk_size", 800))
    chunk_overlap: int = field(default_factory=lambda: _rag_default("chunk_overlap", 100))


@dataclass
class SamplingSpec:
    repeats: int = field(default_factory=lambda: _sampling_default("repeats", 3))
    max_retries_on_malformed: int = field(default_factory=lambda: _sampling_default("max_retries_on_malformed", 2))
    agreement_threshold: float = field(default_factory=lambda: _sampling_default("agreement_threshold", 0.0))


@dataclass
class PermissionsSpec:
    """What this agent may touch. Enforced by guardrails.py, not advisory."""

    data_scopes: List[str] = field(default_factory=list)   # glob patterns this agent's RAG/reads may match
    network: List[str] = field(default_factory=list)        # allowed outbound hosts, informational + checked by providers
    allowed_providers: List[str] = field(
        default_factory=lambda: ["ollama", "anthropic", "openai", "openrouter", "groq", "gemini", "xai", "manual"]
    )
    max_cost_usd: Optional[float] = None


@dataclass
class GuardrailsSpec:
    schema_validation: bool = True
    denylist_patterns: List[str] = field(default_factory=list)  # regex; raw output must not match any


@dataclass
class HarnessSpec:
    """How the `expert` runtime (runtime/expert.py) works for this agent."""

    own_view_first: bool = True  # answer once before seeing evidence, then weigh the evidence
    review: bool = True          # a separate reader checks the answers before they count
    section_size: int = 8        # most questions put to the model at once
    max_tool_calls: int = 6      # searches the model may start per section
    max_seconds: Optional[float] = 3600   # for the whole agent, all repeats
    max_total_tokens: Optional[int] = None


@dataclass
class DidSpec:
    method: str            # "did:key"
    id: str
    public_key_multibase: str
    deterministic: bool
    seed_derivation: Optional[str] = None  # human-readable description of how the seed was formed, if deterministic
    rotation: Optional[Dict[str, Any]] = None  # credential in which the previous key names this one, after a key change
    web: Optional[str] = None  # did:web where the public key is published, see identity/did_web.py


@dataclass
class EnvironmentSpec:
    runtime: str = "symphysis"
    runtime_version: str = RUNTIME_VERSION
    python_version: str = field(default_factory=platform.python_version)
    platform: str = field(default_factory=platform.platform)
    container_image: Optional[str] = None


@dataclass
class AgentCard:
    schema_version: str
    agent_id: str
    role: str
    role_description: str
    instrument: str
    system_prompt_template: str
    model: ModelSpec
    rag: RagSpec
    sampling: SamplingSpec
    permissions: PermissionsSpec
    guardrails: GuardrailsSpec
    did: DidSpec
    environment: EnvironmentSpec
    tools: List[str] = field(default_factory=list)
    display_name: Optional[str] = None  # human-facing name shown in the UI; falls back to role/agent_id if unset
    expertise: str = ""  # short structured profession/expertise line, distinct from the narrative role_description
    system_prompt_override: Optional[str] = None  # literal system-prompt text; takes precedence over system_prompt_template
    role_pack: Optional[str] = None  # id of a standard role knowledge pack (see role_packs/), or None for none
    rulefile: str = ""  # agent-specific behavioral rules, appended after the global rulefile (see app_config)
    # Which runtime/ backend (see docs/architecture/governance-layer-and-runtime-backends-plan.md
    # §4/Phase 2) drives this agent's completion: "direct_completion" (the
    # default, a single provider call, today's actual behavior for every
    # existing card), "expert" (evidence search, checks, correction and
    # review in this process, see runtime/expert.py) or "openmanus" (opt-in: routes through OpenManusBackend's
    # multi-turn ReAct loop instead). Any other value is rejected by
    # Agent.run() with a clear error rather than silently falling back.
    runtime_backend: str = "direct_completion"
    # Phase 4 model-tiering escalation (same plan doc, §4/Phase 4): when a
    # survey's escalation rule would otherwise route this agent's run to
    # the configured cloud-tier model (e.g. a hierarchical level with more
    # criteria than the survey's threshold), this per-agent-card opt-out
    # keeps it on its own configured model instead. False (participates in
    # escalation when the survey rule triggers) is the default for every
    # existing card, matching "no escalation" being the survey-level default.
    escalation_exempt: bool = False
    # The configuration self-check call before the task (agent.py::run_qa_precheck).
    # True for every older card; a Delphi round can switch it off for agents
    # that already passed it in round 1.
    qa_precheck: bool = True
    harness: HarnessSpec = field(default_factory=HarnessSpec)
    signatures: List[Dict[str, str]] = field(default_factory=list)  # see identity/card_signature.py

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "agent_id": self.agent_id,
            "role": self.role,
            "display_name": self.display_name,
            "expertise": self.expertise,
            "role_pack": self.role_pack,
            "rulefile": self.rulefile,
            "role_description": self.role_description,
            "instrument": self.instrument,
            "system_prompt_template": self.system_prompt_template,
            "system_prompt_override": self.system_prompt_override,
            "tools": self.tools,
            "runtime_backend": self.runtime_backend,
            "escalation_exempt": self.escalation_exempt,
            "qa_precheck": self.qa_precheck,
            "model": vars(self.model),
            "rag": vars(self.rag),
            "sampling": vars(self.sampling),
            "permissions": vars(self.permissions),
            "guardrails": vars(self.guardrails),
            "harness": vars(self.harness),
            "did": {k: v for k, v in vars(self.did).items() if k != "web" or v},
            "environment": vars(self.environment),
            **({"signatures": self.signatures} if self.signatures else {}),
        }

    def write(self, path: Path) -> None:
        """Signs the card when this machine holds its key. Without the key a
        card is written unsigned, never with a signature that no longer fits."""
        from .identity.card_signature import sign_card

        self.signatures = sign_card(self.to_dict(), signer_for(self))
        path.write_text(json.dumps(self.to_dict(), indent=2, sort_keys=False), encoding="utf-8")


def new_card(
    agent_id: str,
    role: str,
    role_description: str,
    system_prompt_template: str,
    model: ModelSpec,
    *,
    instrument: str = "bwm",
    rag: Optional[RagSpec] = None,
    sampling: Optional[SamplingSpec] = None,
    permissions: Optional[PermissionsSpec] = None,
    guardrails: Optional[GuardrailsSpec] = None,
    tools: Optional[List[str]] = None,
    display_name: Optional[str] = None,
    expertise: str = "",
    role_pack: Optional[str] = None,
    rulefile: str = "",
    system_prompt_override: Optional[str] = None,
    did_seed: Optional[str] = None,
    deterministic_did: Optional[bool] = None,  # follows did_seed unless set to False
    runtime_backend: str = "direct_completion",
    escalation_exempt: bool = False,
    qa_precheck: bool = True,
    harness: Optional[HarnessSpec] = None,
) -> AgentCard:
    """Build a fresh AgentCard, generating its DID now.

    By default the key is random and kept in this machine's key store, so
    only its holder can sign as this agent. Passing a did_seed gives the
    same DID on every machine instead; the seed is written into the card, so
    such an identity is reproducible but proves nothing about who signed."""

    if deterministic_did and did_seed is None:
        raise AgentCardError("A reproducible DID needs a did_seed.")
    if deterministic_did is False:
        did_seed = None
    if did_seed is None:
        identity = AgentIdentity.generate_random(agent_id)
        keystore.save(identity)
    else:
        identity = AgentIdentity.generate_deterministic(agent_id, did_seed)

    return AgentCard(
        schema_version=SCHEMA_VERSION,
        agent_id=agent_id,
        role=role,
        role_description=role_description,
        instrument=instrument,
        system_prompt_template=system_prompt_template,
        model=model,
        rag=rag or RagSpec(),
        sampling=sampling or SamplingSpec(),
        permissions=permissions or PermissionsSpec(),
        guardrails=guardrails or GuardrailsSpec(),
        tools=tools or [],
        display_name=display_name,
        expertise=expertise,
        role_pack=role_pack,
        rulefile=rulefile,
        system_prompt_override=system_prompt_override,
        runtime_backend=runtime_backend,
        escalation_exempt=escalation_exempt,
        qa_precheck=qa_precheck,
        harness=harness or HarnessSpec(),
        did=DidSpec(
            method="did:key",
            id=identity.did,
            public_key_multibase=identity.public_key_multibase,
            deterministic=identity.deterministic,
            seed_derivation=(f"sha256('{did_seed}:{agent_id}')" if did_seed is not None else None),
        ),
        environment=EnvironmentSpec(),
    )


def load_card(path: Path) -> AgentCard:
    if not path.exists():
        raise AgentCardError(f"Agent card not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))

    for required in ("schema_version", "agent_id", "role", "role_description", "instrument",
                      "system_prompt_template", "model", "did"):
        if required not in data:
            raise AgentCardError(f"Agent card {path} missing required field '{required}'")
    if data["schema_version"] != SCHEMA_VERSION:
        raise AgentCardError(
            f"Agent card {path} has schema_version={data['schema_version']!r}, "
            f"this runtime supports {SCHEMA_VERSION!r}"
        )

    return AgentCard(
        schema_version=data["schema_version"],
        agent_id=data["agent_id"],
        role=data["role"],
        role_description=data["role_description"],
        instrument=data["instrument"],
        system_prompt_template=data["system_prompt_template"],
        tools=data.get("tools", []),
        display_name=data.get("display_name"),
        expertise=data.get("expertise", ""),
        role_pack=data.get("role_pack"),
        rulefile=data.get("rulefile", ""),
        system_prompt_override=data.get("system_prompt_override"),
        runtime_backend=data.get("runtime_backend", "direct_completion"),
        escalation_exempt=data.get("escalation_exempt", False),
        qa_precheck=data.get("qa_precheck", True),
        harness=HarnessSpec(**data.get("harness", {})),
        signatures=data.get("signatures", []),
        model=ModelSpec(**data["model"]),
        rag=RagSpec(**data.get("rag", {})),
        sampling=SamplingSpec(**data.get("sampling", {})),
        permissions=PermissionsSpec(**data.get("permissions", {})),
        guardrails=GuardrailsSpec(**data.get("guardrails", {})),
        did=DidSpec(**data["did"]),
        environment=EnvironmentSpec(**data.get("environment", {})),
    )


def signer_for(card: AgentCard) -> Optional[AgentIdentity]:
    """The identity that can sign for this card here: its key from the key
    store, or the one its published seed gives. None if neither fits."""
    stored = keystore.load(card.did.id, card.agent_id)
    if stored:
        return stored
    derivation = card.did.seed_derivation or ""
    prefix, suffix = "sha256('", f":{card.agent_id}')"
    if card.did.deterministic and derivation.startswith(prefix) and derivation.endswith(suffix):
        identity = AgentIdentity.generate_deterministic(card.agent_id, derivation[len(prefix):-len(suffix)])
        if identity.did == card.did.id:
            return identity
    return None


def rotate_key(card: AgentCard) -> AgentCard:
    """Give the card a new random key. The old key signs a statement naming
    the new DID, so results made before and after can be tied together."""
    old = signer_for(card)
    if old is None:
        raise AgentCardError(f"The key of {card.agent_id} is not on this machine, so it cannot name a successor.")
    new = AgentIdentity.generate_random(card.agent_id)
    keystore.save(new)
    card.did = DidSpec(method="did:key", id=new.did, public_key_multibase=new.public_key_multibase, deterministic=False,
                       rotation=old.issue_credential("KeyRotation", {"previousDid": old.did, "newDid": new.did}),
                       web=card.did.web)
    return card


def rehydrate_identity(card: AgentCard, did_seed: Optional[str] = None) -> AgentIdentity:
    """Reconstruct the signing identity from a loaded card. For a
    deterministic card this requires the same seed used to create it (the
    card documents the derivation but, correctly, does not store the seed
    itself, since that would defeat the point of a keyed derivation)."""
    if not card.did.deterministic:
        raise AgentCardError(
            f"Card {card.agent_id} has a randomly generated DID; its private key is not in the card "
            "and cannot be rehydrated from it. It lives in the key store of the machine that made it."
        )
    if not did_seed:
        raise AgentCardError(
            f"Card {card.agent_id} has a deterministic DID; pass the matching did_seed to respawn its identity."
        )
    identity = AgentIdentity.generate_deterministic(card.agent_id, did_seed)
    if identity.did != card.did.id:
        raise AgentCardError(
            f"Rehydrated DID {identity.did} does not match card's recorded DID {card.did.id}; "
            "wrong seed, or the card was hand-edited."
        )
    return identity
