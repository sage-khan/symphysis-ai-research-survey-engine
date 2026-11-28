# Symphysis paper plan (OREJ)

Concept sheet for the Symphysis paper. The live manuscript is
`paper/symphysis-ai-panel-elicitation.tex`; this file fixes scope, research questions and the
experiment set before that draft is expanded. Tracked in project-veritas as P-SYM
(`docs/research/Work-in-progress/potential-papers/PAPER-TRACKER.md`, entry 15).

Written 2026-09-30, against `docs/planning/enhancements-experimentationsystem.md` and
`docs/architecture/governance-layer-and-runtime-backends-plan.md` §9.

## 1. Decision: one paper, framed as a governed harness, surveys as the evaluated workload

The planning documents move Symphysis from "AI research survey engine" towards "governed
experimentation harness, surveys as the first workload". The paper should follow that
framing, but only claim what is built at submission time.

- **Article type:** OREJ *Software Tool Article* (rationale for the tool, code, and
  demonstrated use). A *Research Article* would need the human-vs-AI result to carry the paper;
  that result depends on the human panel closing, which Symphysis does not control.
- **Eligibility:** OREJ requires the work to come from a Horizon 2020 or Horizon Europe
  project with at least one contributing author involved. Symphysis qualifies through
  Intelliwind (MSCA): it is the elicitation tool behind TrustRouter's trust-dimension weights.
  State that link in the Funding and Introduction sections.
- **Versioning:** OREJ publishes first and reviews openly afterwards, with versioned articles.
  Version 1 can report what exists now; the test-bench results (E3) can come as Version 2
  instead of blocking the first submission.

Working title (short, claim-first):

> **Symphysis: Governed, Reproducible AI-Agent Panels for Expert Elicitation and Beyond**

Fallback, closer to the current draft: "Symphysis: A Trust-First, Reproducible Multi-Agent
Engine for AI-Panel Expert Elicitation".

## 2. What the paper claims vs. what it does not

| Claim in v1 | Status | Evidence in repo |
|---|---|---|
| Portable Agent Card with `did:key` identity, respawnable panel | built | `agent_card.py`, `identity/did.py` |
| Enforced permissions, spawn declarations, lineage | built | `spawn.py`, Lineage UI, governance plan Phases 0-1 |
| Guardrails with reject-and-resample, repeated sampling, QA precheck incl. fabricated-citation check | built | `audit/logger.py`, guardrails, `diagnostics.md` |
| Two runtimes behind one protocol (single-call, OpenManus ReAct) | built | `runtime/base.py`, Phase 2 |
| Full per-agent audit trail + SHA-256 integrity manifest | built | `prompt.md`, `conversation.jsonl`, `thoughts.md`, `SHA256SUMS` per run |
| Bayesian hierarchical BWM solver verified against the reference JAGS implementation | built | solver tests, prior-bug fix |
| HAWC-BWM human + AI posterior pooling | built | `surveys/trustrouter-hawc-bwm*` |
| Reasoning capture labelled by kind (raw / summary / encrypted / none) | **build before v1** | §9.4 step 1 |
| Per-run environment manifest (model digest, git commit, prompt hashes, seeds) | **build before v1** | §9.4 step 1 |
| Generic scored task instrument + condition x model x seed runner with CIs and paired tests | v2 (E3) | §9.4 steps 2-3 |
| OTel GenAI export, faithfulness probes, multi-agent debate | out of scope, future work | §9.4 steps 5-6 |

Wording rule carried from the planning document: native thinking is described as
"provider-returned reasoning trace", never as "the model's actual reasoning". Cite the
faithfulness literature (Section 6) where this appears.

## 3. Contributions

1. A governed agent-panel harness in which identity, permissions, spawning and guardrails are
   enforced in code and recorded per run, not left to prompting conventions.
2. A reproducibility record per run: Agent Card, prompts, raw completions, rejections, tool
   calls, labelled reasoning evidence, environment manifest and integrity hashes.
3. A verified Bayesian hierarchical BWM solver and the HAWC-BWM pooling method.
4. An empirical cross-model study of one real hierarchical BWM instrument run across ten
   model/runtime arms, local and hosted, API and web-UI relay.

## 4. Research questions

- **RQ1 (consistency across models):** How much do solved criterion weights differ across
  model families, sizes and runtimes on the same instrument, and how does that spread compare
  with within-model sampling variance?
- **RQ2 (governance cost and value):** How often do the guardrails, QA prechecks and
  fabricated-citation checks fire per arm, and what do the rejected responses have in common?
- **RQ3 (reproducibility):** Rerunning an arm from its stored Agent Card and manifest, how
  close are the new weights to the original run?
- **RQ4 (human vs. AI, conditional):** Where the human panel has closed, where do HAWC-BWM
  pooled posteriors show agreement and divergence across the alpha sweep?
- **RQ5 (v2):** On a scored task, how much does the harness, RAG, or graph grounding change
  accuracy, latency and cost relative to the bare model?

## 5. Experiments

**E1: cross-model panel (data already collected).** TrustRouter 7-level hierarchical BWM
(L1, L2, L3a-L3e) in `surveys/`: local agentic panels (mistral:7b, qwen3:14b, phi4:14b,
llama3.1:8b), Claude CLI (Haiku, Sonnet), Gemini API (Flash), manual web-UI relay (ChatGPT,
Gemini Pro, Gemini Flash Thinking), plus the HAWC-BWM SLM run. Analysis: per-arm posterior
weights with credible intervals, rank agreement across arms (Kendall's W), consistency ratios,
acceptance/rejection rates per level. Needs no new runs, only an analysis script.

**E2: governance and reproducibility.** From the same runs: guardrail and QA-precheck event
counts by type and arm (RQ2). Rerun two arms (one local, one hosted) from stored cards and
compare weights (RQ3). The manual-relay arms cannot be rerun deterministically; report them as
such rather than hiding it.

**E3: condition test bench (Version 2).** After §9.4 steps 1-3. Conditions: bare model, model +
Symphysis harness, harness + RAG, harness + graph/ontology tool, on a scored task with gold
answers, 3-5 seeds, bootstrap CIs and exact McNemar tests. Candidate task: a question set with
gold answers from this programme. **Overlap warning:** the CogTwins VKG question set is already
the basis of the IAI2027 paper and P-SEC4. Reusing it here as a harness demonstration is
defensible only if the paper says so and reports harness behaviour, not VKG accuracy claims.
A second option with no overlap: a public benchmark subset (e.g. a small multi-hop QA set).

**E4: human vs. AI (when available).** HAWC-BWM on the LimeSurvey panel once it closes. If it
has not closed at submission, E4 moves to Version 2 and the abstract must not claim it.

## 6. Related work seeds (verified 2026-09-30 against arXiv records)

Saved copy: `project-veritas/misc/arxiv-meta-docgen-symphysis-2026-09-30.xml`.

- LLMs as survey respondents: Out of One, Many, Argyle et al., 2022, arXiv:2209.06899
  (preprint; published in Political Analysis 2023, cite the published version).
- LLMs inside AHP: LLM-Assisted AHP for Explainable Cyber Range Evaluation, Kampourakis et al.,
  2025, arXiv:2512.10487 (preprint); Transforming User Defined Criteria into Explainable
  Indicators with an Integrated LLM AHP System, Bang et al., 2025, arXiv:2601.05267 (preprint).
  Both use one LLM as the "expert"; neither governs a panel or pools with a human posterior.
- LLM agents as virtual respondents: Your Reviews Replicate You, Xuan et al., 2026,
  arXiv:2604.22756 (preprint).
- Agent reproducibility and harnesses: How Consistent Are LLM Agents?, Yagubyan, 2026,
  arXiv:2605.28840 (preprint); Harness Engineering for Predictable Agentic Systems, Dhage,
  2026, arXiv:2608.26197 (preprint).
- Trace and provenance: From Agent Traces to Trust, Wang et al., 2026, arXiv:2606.04990
  (preprint, survey).
- CoT faithfulness (already sourced in governance plan §9.1): Turpin et al., 2023,
  arXiv:2305.04388; Lanham et al., 2023, arXiv:2307.13702; Chen et al., 2025,
  arXiv:2505.05410; Korbak et al., 2025, arXiv:2507.11473.
- MCDM foundations already in the draft: Rezaei 2015 (BWM); Mohammadi and Rezaei 2020
  (Bayesian BWM); Saaty 1980 (AHP).
- Design references, not citations: Inspect AI, OpenTelemetry GenAI conventions (a versioned
  spec can be cited once its version is pinned).

Before any of these enter the `.tex`: check `LITERATURE_REVIEW_CATALOG.csv` and catalogue the
uncatalogued ones per project-veritas `literature-review.md`.

## 7. Figures and tables

- Fig. 1: architecture (control plane: card, permissions, spawn, guardrails; runtimes; audit
  trail). Concept only, no text banners.
- Fig. 2: one run's audit trail as a tree (card -> prompt -> samples -> rejections -> result).
- Fig. 3: E1 weights per criterion across arms (dot + interval plot).
- Table 1: capability matrix vs. neighbouring tools (Inspect AI, lm-evaluation-harness, HELM,
  Langfuse, single-LLM AHP papers): identity, enforced permissions, audit, MCDM solver, pooling.
- Table 2: E2 guardrail/QA event counts per arm.

## 8. Build list before v1 submission

1. §9.4 step 1: reasoning kind + reasoning-token capture per provider, per-run environment
   manifest.
2. `scripts/` analysis for E1/E2 (weights, Kendall's W, event counts) with outputs committed.
3. Rerun two arms for RQ3.
4. Update wording of "thinking" in README/docs to match Section 2's rule.

## 9. Timeline

Unchanged from the tracker: drafting Q4 2026 after TrustRouter and the survey paper are
submitted; v1 submission Q1 2027; E3 as Version 2.
