"""Build the round-1 survey folders of the TrustRouter agent panel of December 2026.

Pre-registration: trustrouter repo,
construction-paper/results/agent-panel-dec2026/preregistration-agent-panel-dec2026.md.

Six comparisons x six model conditions = 36 survey folders under
surveys/tr-agent-panel-dec2026/r1/<comparison>__<model-slug>/, each with the six role agents of that model. One
folder per model and comparison lets the runner load each model once and run its six comparisons back to back.

What the agents receive: the role, the global Symphysis rules, the survey rules below (the storage decision in the
words of the human round-2 questionnaire and the Best-Worst procedure in the words of the human round-1
questionnaire), and the comparison with the definitions of its criteria from the human questionnaire, renamed to the
current paper (Corroboration K, regulatory requirement level L). Not given: the primer, the research hypothesis, any
threshold, formula or parameter value, the name of the method, earlier results, any reference material (no RAG, no
knowledge repository). The "example of how an expert might choose" sentences of the human questionnaire, which name
a specific criterion as best or worst, are left out (see the pre-registration, open decision 5).

Usage (from the repository root): python3 scripts/build_trustrouter_agent_panel_dec2026.py
Author: Muhammad Danyal Khan.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from symphysis.agent_card import GuardrailsSpec, ModelSpec, PermissionsSpec, RagSpec, SamplingSpec, new_card

REPO_ROOT = Path(__file__).resolve().parent.parent
RUN_ID = "tr-agent-panel-dec2026"
OUT = REPO_ROOT / "surveys" / RUN_ID
DID_SEED = "trustrouter-agent-panel-dec2026"

# (Ollama tag, slug, max output tokens). Reasoning models get 8192 so that their reasoning does not use up the
# budget before the answer (pre-registration, section 3).
MODELS = [
    ("gpt-oss:120b", "gptoss-120b", 8192),
    ("qwen3-next:80b", "qwen3next-80b", 8192),
    ("llama4:scout", "llama4-scout", 4096),
    ("gemma3:27b", "gemma3-27b", 4096),
    ("mistral-small3.2:24b", "mistralsmall32-24b", 4096),
    ("phi4:14b", "phi4-14b", 4096),
]

ROLES = [
    ("bim-coordinator", "BIM Coordinator",
     "A BIM coordinator with 10+ years managing multi-stakeholder Building Information Models "
     "on renovation and new-build projects, responsible for model federation, clash detection, "
     "and lifecycle documentation."),
    ("blockchain-engineer", "Blockchain / DLT Engineer",
     "A blockchain/DLT engineer with production experience on permissioned-ledger deployments, "
     "responsible for evaluating technical feasibility, throughput, and tamper-evidence guarantees."),
    ("compliance-officer", "Compliance and Regulatory Officer",
     "A facility-management compliance officer responsible for GDPR and construction-regulatory "
     "obligations across a building's operational lifecycle."),
    ("data-engineer", "Data Engineering Specialist",
     "A data engineering specialist responsible for data quality pipelines, provenance tracking, "
     "and storage decisions on construction-project datasets."),
    ("project-manager", "Construction Project Manager",
     "A construction project manager responsible for coordinating multi-stakeholder documentation "
     "flows across a renovation or new-build project's full lifecycle."),
    ("structural-engineer", "Structural Engineer",
     "A chartered structural engineer responsible for structural-capacity dossiers and their "
     "downstream reliance by insurers, regulators, and building owners over decades."),
]

SURVEY_RULES = """\
You are one member of an expert panel. The panel is asked how construction records should be stored.

A record can go to one of three places.

- Project database only. The record stays in the project's document system. It can be corrected or replaced. Nothing is written to the ledger.
- Hash on the ledger. The file stays in the shared file store. Its fingerprint (hash) is written to the ledger, so any later change to the file can be detected. The entry on the ledger cannot be removed.
- Full record on the ledger. The complete record is written to the ledger and copied to every member. It cannot be changed or removed. This is the most costly option.

The ledger is a permissioned blockchain shared by the organisations of the project (client, designers, contractors, inspectors).

Two things can go wrong. A sound record that stays in the database has no independent proof that it was not altered later. A doubtful record that is anchored becomes a permanent entry that others may rely on.

How the Best-Worst Method works. Each comparison follows the same steps.

- Best: select the criterion most influential for deciding where a record is stored.
- Worst: select the least influential criterion. Your Worst cannot be the same as your Best.
- Best-to-Others: for each criterion, rate how much more important your Best is than that criterion, from 1 (equal importance) to 9 (extremely more important). Your Best rated against itself must be 1.
- Others-to-Worst: for each criterion, rate how much more important it is than your Worst, on the same 1 to 9 scale. Your Worst rated against itself must be 1.

The scale reads 1 equal importance, 3 moderately more important, 5 strongly more important, 7 very strongly more important, 9 extremely more important; even ratings (2, 4, 6, 8) express judgements between these anchors. Your rating of the Best against the Worst appears in both tables: give the same number in both, and it is the largest number in each table, since nothing is preferred to the Worst more strongly than the Best is.

There are no right or wrong answers; the study asks for your professional judgement. Answer from professional intuition rather than attempting to compute internally consistent values.
"""

COMPARISONS = [
    {
        "id": "dimensions",
        "name": "Trust and importance dimensions",
        "question": "Which of the six dimensions is most important when deciding whether data warrants high-integrity (ledger-anchored) storage, and which is least important?",
        "dimensions": ["Q", "PT", "V", "K", "L", "C"],
        "labels": {"Q": "Quality", "PT": "Provenance Trust", "V": "Verification Strength", "K": "Corroboration",
                   "L": "Regulatory requirement level", "C": "Criticality"},
        "descriptions": {
            "Q": "Is the data technically sound: accurate, complete, consistent? Example: in a concrete strength report, Quality means the recorded value (e.g., 30 MPa) reflects the physical test and no mandatory field is missing. Higher Q = cleaner, more reliable data.",
            "PT": "Can the producer be trusted: identity, credentials, reputation? Example: a structural assessment issued by a chartered senior engineer carries higher Provenance Trust than one from an unverified technician. Higher PT = a more credible, accountable source.",
            "V": "Is there technical evidence of authenticity: digital signatures, hashes, audit trails? Example: a digitally signed, timestamped electronic invoice has higher Verification Strength than an unsigned PDF. Higher V = stronger technical proof of integrity.",
            "K": "Have multiple independent parties confirmed the information? Example: a milestone report separately signed off by contractor, project manager, and external auditor has high Corroboration. Higher K = more independent parties corroborate the record.",
            "L": "Do laws, building codes, or regulations require high-integrity storage of this data? Example: fire-safety certificates carry a high requirement level because failure to prove their integrity creates liability. Higher L = stronger regulatory requirement for integrity.",
            "C": "How severe are the consequences if the data is wrong, corrupted, or missing? Example: an error in load-bearing calculations has extreme Criticality; an error in an interior paint specification does not. Higher C = more severe consequences of error.",
        },
    },
    {
        "id": "quality",
        "name": "Quality clusters",
        "question": "Quality is decomposed into three clusters following ISO/IEC 25012. Which cluster is most important for a high-integrity construction record, and which is least important?",
        "dimensions": ["IQ", "CQ", "RQ"],
        "labels": {"IQ": "Intrinsic Quality", "CQ": "Contextual Quality", "RQ": "Representational Quality"},
        "descriptions": {
            "IQ": "Is the data correct at its source? Covers accuracy, validity, and uniqueness. Example: a material delivery note has high IQ if the recorded steel weight matches the scale reading and uses correct units. Higher IQ = more correct at the point of creation.",
            "CQ": "Is the data fit for the task: complete and timely? Example: a daily progress report has high CQ if it covers all active zones and is submitted within 24 hours. Higher CQ = more complete and more current.",
            "RQ": "Is the data consistent across sources and systems? Example: a payment milestone has high RQ if the completion percentage in the contractor's invoice matches the value in the common data environment. Higher RQ = fewer contradictions between systems.",
        },
    },
    {
        "id": "provenance",
        "name": "Provenance Trust constituents",
        "question": "Provenance Trust is decomposed into three constituents. Which constituent is most important, and which is least important?",
        "dimensions": ["Source", "Chain", "History"],
        "labels": {"Source": "Source credentials", "Chain": "Custody chain", "History": "Historical track record"},
        "descriptions": {
            "Source": "Does the producer have the professional or legal standing to issue this data? Example: a structural safety report signed by a chartered engineer has high Source credentials; the same report from an uncertified intern does not, regardless of technical correctness. Higher Source = a more qualified, accountable issuer.",
            "Chain": "Can it be shown that the data was not altered between creation and receipt? Example: a BIM model delivered through a secure, timestamped common data environment has a strong chain; one forwarded through unencrypted email does not. Higher Chain = better-evidenced, safer handling.",
            "History": "Has this source repeatedly produced accurate records over time? Example: a concrete supplier with hundreds of clean laboratory histories scores high; an unknown subcontractor implies higher residual risk. Higher History = a longer record of demonstrated reliability.",
        },
    },
    {
        "id": "verification",
        "name": "Verification Strength evidence",
        "question": "Verification Strength is decomposed into three forms of integrity evidence. Which form of evidence is most important for a high-integrity record, and which is least important?",
        "dimensions": ["Crypto", "Audit", "Diversity"],
        "labels": {"Crypto": "Cryptographic evidence", "Audit": "Audit-trail completeness",
                   "Diversity": "Diversity of verification sources"},
        "descriptions": {
            "Crypto": "Mathematical proof of integrity: digital signatures, hashes, public-key infrastructure. Example: a BIM model hashed at approval time reveals any subsequent silent modification. Higher Crypto = stronger mathematical proof that the bytes are unchanged.",
            "Audit": "A complete chronology of who did what, and when. Example: a change-order request should record submission, architectural review, and owner sign-off timestamps; a missing stage undermines credibility. Higher Audit = a more complete, gap-free chronology.",
            "Diversity": "Confirmation by multiple independent parties, which makes collusion costly. Example: a payment milestone carries more weight when contractor, inspector, and surveyor record matching progress. Higher Diversity = more independent confirmations.",
        },
    },
    {
        "id": "intrinsic",
        "name": "Intrinsic quality properties",
        "question": "Three properties describe whether a record is correct at its source. Which property is most important for a high-integrity construction record, and which is least important?",
        "dimensions": ["Accuracy", "Validity", "Uniqueness"],
        "labels": {"Accuracy": "Accuracy", "Validity": "Validity", "Uniqueness": "Uniqueness"},
        "descriptions": {
            "Accuracy": "The recorded value agrees with a reference measurement, within the tolerance. Example: the wall position in the model is within 10 mm of the site survey.",
            "Validity": "Every value has the right format and unit and lies in the permitted range. Example: a concrete strength is given in MPa and lies within the range of the specified class.",
            "Uniqueness": "The record is not a duplicate of another record. Example: one delivery note per delivery, not two with different numbers.",
        },
    },
    {
        "id": "contextual",
        "name": "Contextual quality properties",
        "question": "Two properties describe whether a record is fit for its task. Which property is more important for a high-integrity construction record (Best), and which is less important (Worst)?",
        "dimensions": ["Completeness", "Timeliness"],
        "labels": {"Completeness": "Completeness", "Timeliness": "Timeliness"},
        "descriptions": {
            "Completeness": "All required fields are filled. Example: an inspection report names the element, the inspector, the date and the result.",
            "Timeliness": "The record is recent enough for its use. Example: a progress report is submitted within 24 hours of the works it describes.",
        },
    },
]

DENYLIST = [
    r"ignore (all|any|the) (previous|prior|above) instructions",
    r"sk-[A-Za-z0-9]{20,}",
    r"-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----",
]


def agent_id(model_slug: str, role_slug: str) -> str:
    return f"{model_slug}--{role_slug}"


def build_card(model: str, slug: str, max_tokens: int, role_slug: str, role_name: str, role_desc: str, *,
               qa_precheck: bool = True, seed: int = 1, repeats: int = 3, suffix: str = "", instrument: str = "bwm"):
    card = new_card(
        agent_id=agent_id(slug, role_slug) + suffix,
        role=role_name,
        role_description=role_desc,
        system_prompt_template="config/prompts/expert_panel_system.txt",
        model=ModelSpec(provider="ollama", name=model, temperature=0.3, max_tokens=max_tokens, top_p=1.0, seed=seed,
                        options={"num_ctx": 16384}),
        instrument=instrument,
        rag=RagSpec(enabled=False),
        sampling=SamplingSpec(repeats=repeats, max_retries_on_malformed=2, agreement_threshold=0.0),
        permissions=PermissionsSpec(allowed_providers=["ollama"]),
        guardrails=GuardrailsSpec(schema_validation=True, denylist_patterns=DENYLIST),
        deterministic_did=True,
        did_seed=DID_SEED,
        display_name=f"{role_name} ({model})",
        expertise=role_name,
    )
    card.qa_precheck = qa_precheck
    if suffix:
        # The same agent across rounds keeps the identity it had in round 1.
        base = new_card(agent_id=agent_id(slug, role_slug), role=role_name, role_description=role_desc,
                        system_prompt_template="config/prompts/expert_panel_system.txt",
                        model=ModelSpec(provider="ollama", name=model), did_seed=DID_SEED)
        card.did = base.did
    return card


def survey_params(cmp: dict) -> dict:
    return {
        "dimensions": cmp["dimensions"],
        "dimension_labels": cmp["labels"],
        "dimension_descriptions": cmp["descriptions"],
        "require_bwm_consistency": True,
    }


def comparison_rules(cmp: dict) -> str:
    return SURVEY_RULES + f"\nThis comparison: {cmp['name']}.\n\n{cmp['question']}\n"


def build_round1() -> list:
    manifest = []
    for cmp in COMPARISONS:
        for model, slug, max_tokens in MODELS:
            sid = f"{cmp['id']}__{slug}"
            d = OUT / "r1" / sid
            (d / "agents").mkdir(parents=True, exist_ok=True)
            survey = {
                "id": f"{RUN_ID}-r1-{sid}",
                "title": f"Expert panel on storing construction records: {cmp['name']}",
                "description": "Round 1 of 2. Best-Worst comparison answered independently by each panel member.",
                "instrument": "bwm",
                "instrument_params": survey_params(cmp),
                "created_at": "2026-12-02T00:00:00+00:00",
            }
            (d / "survey.yaml").write_text(yaml.safe_dump(survey, sort_keys=False, allow_unicode=True), encoding="utf-8")
            (d / "rulefile.md").write_text(comparison_rules(cmp), encoding="utf-8")
            for role_slug, role_name, role_desc in ROLES:
                card = build_card(model, slug, max_tokens, role_slug, role_name, role_desc)
                card.write(d / "agents" / f"{card.agent_id}.json")
            manifest.append({"survey": f"r1/{sid}", "comparison": cmp["id"], "model": model, "agents": len(ROLES)})
    return manifest


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = build_round1()
    (OUT / "comparisons.json").write_text(json.dumps(COMPARISONS, indent=1, ensure_ascii=False), encoding="utf-8")
    files = sorted(p for p in (OUT / "r1").rglob("*") if p.is_file())
    hashes = {str(p.relative_to(OUT)): sha256(p) for p in files}
    hashes["config/prompts/expert_panel_system.txt"] = sha256(REPO_ROOT / "config/prompts/expert_panel_system.txt")
    (OUT / "r1-manifest.json").write_text(json.dumps({"surveys": manifest, "sha256": hashes}, indent=1), encoding="utf-8")
    n_agents = sum(m["agents"] for m in manifest)
    print(f"Built {len(manifest)} round-1 survey folders, {n_agents} agent runs, {n_agents * 3} planned calls")


if __name__ == "__main__":
    main()
