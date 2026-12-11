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

Round 2 (Delphi): one card per round-1 agent and repeat that has an accepted round-1 answer (id suffix -r1, -r2,
-r3, one repeat, the seed of that round-1 repeat, the round-1 DID, no configuration self-check), instrument bwm_delphi,
the agent's own round-1 answers inline in survey.yaml, and the group feedback rendered in plain words from a JSON file
of group numbers (made from the round-1 fit by make_group_feedback.py in the trustrouter repo). A repeat with no
accepted round-1 answer gets no round-2 card; it is listed in r2-manifest.json.

Usage (from the repository root):
    python3 scripts/build_trustrouter_agent_panel_dec2026.py                 (round 1)
    python3 scripts/build_trustrouter_agent_panel_dec2026.py r2 FEEDBACK.json (round 2, after round 1 is checked)
    python3 scripts/build_trustrouter_agent_panel_dec2026.py routing SPEC.json (routing task, secondary)

Routing task (secondary, pre-registration Section 3 and its amendment): each of the 36 agents routes the 40 described
records of the human second-round questionnaire (Parts 3 and 4 of round2_spec.json in the trustrouter repo), in its
words, three repeats, instrument choice_grid. The four record pages are shown in the questionnaire's order (humans get
them in random order). Context 32768 and output 12288 tokens for the reasoning models (gpt-oss, qwen3-next, deepseek-r1, qwen4), since
40 answers and the reasoning need more room than one comparison.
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
# Roster amendment of 2026-12-08 (Dan): bigger models and a newer engine. The registered panel of 2026-12-06 (MODELS_V1,
# Ollama 0.40.15) stays in surveys/tr-agent-panel-dec2026 and is reported as a sensitivity result; the amended panel is
# built here and runs round 1 again in full on Ollama 0.40.21, which qwen4 needs.
RUN_ID = "tr-agent-panel-dec2026b"
OUT = REPO_ROOT / "surveys" / RUN_ID
DID_SEED = "trustrouter-agent-panel-dec2026"

# (Ollama tag, slug, max output tokens). Reasoning models get 8192 so that their reasoning does not use up the
# budget before the answer (pre-registration, section 3). qwen3-next raised to 12288 on 2026-12-06 (amendment of that
# date): its reasoning used up 8192 on the six-dimension comparison; 12288 plus the longest prompt (2628) fits num_ctx.
MODELS_V1 = [
    ("gpt-oss:120b", "gptoss-120b", 8192),
    ("qwen3-next:80b", "qwen3next-80b", 12288),
    ("llama4:scout", "llama4-scout", 4096),
    ("gemma3:27b", "gemma3-27b", 4096),
    ("mistral-small3.2:24b", "mistralsmall32-24b", 4096),
    ("phi4:14b", "phi4-14b", 4096),
]

# Amended roster (2026-12-08): mistral-small3.2:24b becomes mistral-large:123b (same family), phi4:14b becomes
# deepseek-r1:70b (no larger Phi exists), and qwen4:35b-a3b is added. The two new reasoning models get 12288 like
# qwen3-next. Unchanged models keep their agent ids, so their DIDs and seeds match round 1 of 2026-12-06.
MODELS = [
    ("gpt-oss:120b", "gptoss-120b", 8192),
    ("qwen3-next:80b", "qwen3next-80b", 12288),
    ("llama4:scout", "llama4-scout", 4096),
    ("gemma3:27b", "gemma3-27b", 4096),
    ("mistral-large:123b", "mistrallarge-123b", 4096),
    ("deepseek-r1:70b", "deepseekr1-70b", 12288),
    ("qwen4:35b-a3b", "qwen4-35b", 12288),
]

# Routing output budget per model where 12288 is not enough (harness fix under item 9 of the pre-registration,
# 2026-12-11 00:00): qwen4:35b-a3b used up 12288 tokens on reasoning in 2 of its first 13 routing calls (empty answer,
# done_reason=length). Its longest routing prompt is 7159 tokens, so 24576 still fits the routing context of 32768.
ROUTING_MAX_TOKENS = {"qwen4-35b": 24576, "gptoss-120b": 24576, "deepseekr1-70b": 24576}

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
               qa_precheck: bool = True, seed: int = 1, repeats: int = 3, suffix: str = "", instrument: str = "bwm",
               num_ctx: int = 16384):
    card = new_card(
        agent_id=agent_id(slug, role_slug) + suffix,
        role=role_name,
        role_description=role_desc,
        system_prompt_template="config/prompts/expert_panel_system.txt",
        model=ModelSpec(provider="ollama", name=model, temperature=0.3, max_tokens=max_tokens, top_p=1.0, seed=seed,
                        options={"num_ctx": num_ctx}),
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


ROUTING_RULES = "You are one member of an expert panel. The panel is asked how construction records should be stored.\n"


def routing_params(spec_file: Path) -> dict:
    """Intro, record pages and options in the words of the human second-round questionnaire."""
    spec = json.loads(spec_file.read_text(encoding="utf-8"))
    intro = next(q["text"] for part in spec for q in part["questions"] if q["code"] == "R2ROUTEINTRO")
    pages, options = [], None
    for part in spec:
        if part.get("randomization_group") != "R2TYPES":
            continue
        grid = next(q for q in part["questions"] if q["type"] == "F")
        single = [q for q in part["questions"] if q["type"] == "L"]
        items = [{"code": f"{grid['code']}_{sub['code']}", "text": sub["text"]} for sub in grid["subs"]]
        items += [{"code": q["code"], "text": q["text"]} for q in single]
        pages.append({"header": grid["text"], "items": items})
        opts = [{"code": a["code"], "text": a["text"]} for a in grid["answers"]]
        if options is not None and opts != options:
            raise ValueError("record pages offer different options")
        options = opts
    return {"intro": intro, "pages": pages, "options": options}


def build_routing(spec_file: Path) -> list:
    if any((OUT / "routing").rglob("result.json")):
        raise SystemExit("the routing task already has results; refusing to rebuild over them (move the folder first)")
    params = routing_params(spec_file)
    n_items = sum(len(p["items"]) for p in params["pages"])
    if n_items != 40:
        raise SystemExit(f"expected 40 records, found {n_items}")
    manifest = []
    for model, slug, max_tokens in MODELS:
        d = OUT / "routing" / slug
        (d / "agents").mkdir(parents=True, exist_ok=True)
        survey = {
            "id": f"{RUN_ID}-routing-{slug}",
            "title": "Expert panel on storing construction records: where would you store each record?",
            "description": "Routing task. Each panel member chooses a storage option for 40 described records.",
            "instrument": "choice_grid",
            "instrument_params": params,
            "created_at": "2026-12-02T00:00:00+00:00",
        }
        (d / "survey.yaml").write_text(yaml.safe_dump(survey, sort_keys=False, allow_unicode=True), encoding="utf-8")
        (d / "rulefile.md").write_text(ROUTING_RULES, encoding="utf-8")
        big = max_tokens > 4096
        for role_slug, role_name, role_desc in ROLES:
            card = build_card(model, slug, ROUTING_MAX_TOKENS.get(slug, 12288 if big else max_tokens), role_slug, role_name, role_desc,
                              qa_precheck=False, instrument="choice_grid", num_ctx=32768 if big else 16384)
            card.write(d / "agents" / f"{card.agent_id}.json")
        manifest.append({"survey": f"routing/{slug}", "model": model, "agents": len(ROLES), "items": n_items})
    return manifest


def pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def render_feedback(cmp: dict, fb: dict) -> str:
    """Plain-language group result of round 1 for one comparison. Numbers come from the feedback file only."""
    codes, labels = cmp["dimensions"], cmp["labels"]
    if fb["codes"] != codes:
        raise ValueError(f"feedback codes {fb['codes']} do not match comparison {cmp['id']} {codes}")
    order = sorted(range(len(codes)), key=lambda i: -fb["mean"][i])
    lines = [f"{fb['n_answers']} first-round answers were pooled. The group weight is the share of importance the "
             f"group gives each criterion (the {len(codes)} weights add up to 100%). The range is where the group "
             "value lies with 95% probability. The last two numbers are the share of answers that named the "
             "criterion most important and least important."]
    for i in order:
        c = codes[i]
        lo, hi = fb["ci95"][i]
        lines.append(f"- {c} ({labels[c]}): group weight {pct(fb['mean'][i])} (range {pct(lo)} to {pct(hi)}); "
                     f"named most important in {pct(fb['best_share'][c])} of answers, least important in "
                     f"{pct(fb['worst_share'][c])}.")
    return "\n".join(lines)


def round1_answers(sd: Path) -> dict:
    """Accepted round-1 answers of every agent in one round-1 survey folder, {agent_id: {sample: payload}}."""
    out = {}
    for cp in sorted((sd / "agents").glob("*.json")):
        aid = json.loads(cp.read_text())["agent_id"]
        res = sd / "agents" / aid / "result.json"
        if not res.exists():
            continue
        r = json.loads(res.read_text())
        for o in r.get("sample_outcomes", []):
            if o["outcome"] == "success" and o.get("accepted_index") is not None:
                p = r["accepted_payloads"][o["accepted_index"]]
                keep = ("best", "worst", "best_to_others", "others_to_worst", "reasoning")
                out.setdefault(aid, {})[str(o["sample_idx"])] = {k: p[k] for k in keep if k in p}
    return out


def build_round2(feedback_file: Path) -> tuple:
    if any((OUT / "r2").rglob("result.json")):
        raise SystemExit("round 2 already has results; refusing to rebuild over them (move the folder first)")
    feedback = json.loads(feedback_file.read_text())
    manifest, missing = [], []
    for cmp in COMPARISONS:
        text = render_feedback(cmp, feedback[cmp["id"]])
        for model, slug, max_tokens in MODELS:
            sid = f"{cmp['id']}__{slug}"
            answers = round1_answers(OUT / "r1" / sid)
            d = OUT / "r2" / sid
            (d / "agents").mkdir(parents=True, exist_ok=True)
            params = survey_params(cmp)
            params.update(round1_answers=answers, group_feedback=text)
            survey = {
                "id": f"{RUN_ID}-r2-{sid}",
                "title": f"Expert panel on storing construction records: {cmp['name']} (second round)",
                "description": "Round 2 of 2 (Delphi). Each panel member sees its own first-round answer and the "
                               "anonymised group result, and keeps or revises its answer.",
                "instrument": "bwm_delphi",
                "instrument_params": params,
                "created_at": "2026-12-02T00:00:00+00:00",
            }
            (d / "survey.yaml").write_text(yaml.safe_dump(survey, sort_keys=False, allow_unicode=True), encoding="utf-8")
            (d / "rulefile.md").write_text(comparison_rules(cmp), encoding="utf-8")
            n = 0
            for role_slug, role_name, role_desc in ROLES:
                base = agent_id(slug, role_slug)
                for k in range(3):
                    if str(k) not in answers.get(base, {}):
                        missing.append({"survey": f"r2/{sid}", "agent": base, "round1_sample": k})
                        continue
                    card = build_card(model, slug, max_tokens, role_slug, role_name, role_desc, qa_precheck=False,
                                      seed=1 + k, repeats=1, suffix=f"-r{k + 1}", instrument="bwm_delphi")
                    card.write(d / "agents" / f"{card.agent_id}.json")
                    n += 1
            manifest.append({"survey": f"r2/{sid}", "comparison": cmp["id"], "model": model, "agents": n})
    return manifest, missing


def write_manifest(rnd: str, manifest: list, extra: dict) -> None:
    files = sorted(p for p in (OUT / rnd).rglob("*") if p.is_file())  # built fresh, so only the survey files
    hashes = {str(p.relative_to(OUT)): sha256(p) for p in files}
    hashes["config/prompts/expert_panel_system.txt"] = sha256(REPO_ROOT / "config/prompts/expert_panel_system.txt")
    (OUT / f"{rnd}-manifest.json").write_text(json.dumps({"surveys": manifest, **extra, "sha256": hashes}, indent=1),
                                              encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "routing":
        spec = Path(sys.argv[2])
        manifest = build_routing(spec)
        write_manifest("routing", manifest, {"spec_file": spec.name, "spec_sha256": sha256(spec)})
        n = sum(m["agents"] for m in manifest)
        print(f"Built {len(manifest)} routing survey folders, {n} agents, {n * 3} planned calls of 40 records each")
        return
    if len(sys.argv) > 1 and sys.argv[1] == "r2":
        fb = Path(sys.argv[2])
        manifest, missing = build_round2(fb)
        write_manifest("r2", manifest, {"feedback_file": fb.name, "feedback_sha256": sha256(fb),
                                        "no_round1_answer": missing})
        n = sum(m["agents"] for m in manifest)
        print(f"Built {len(manifest)} round-2 survey folders, {n} round-2 cards (one call each); "
              f"{len(missing)} repeats without an accepted round-1 answer get no card")
        return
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
