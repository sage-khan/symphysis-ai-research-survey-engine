# Agentic Experiment Design (standing rule, from 2026-10-11; context section added 2026-10-12)

Applies to every new experiment in project-veritas and family repos: FCA, Symphysis, VKG, ontology generation,
CSV handling, document processing. Detail, ladders and report template: skill `agentic-experiment-design`.
Full design document: `docs/guides/agentic-experiment-design.md`.

**Keep three things in step (Dan, 2026-10-14).** Any change to this rule is made in the same pass in (1) the full design
document `project-veritas/docs/guides/agentic-experiment-design.md`, in its body sections with rationale and sources, not
only as a note; (2) the skill; (3) this rule in all eight mirrored repos. Dan reads the design document, not the rule files.

## Build

1. **Agentic by default.** Planner, executors, QA agent fed by real tool output (lint, engine load, SQL, SPARQL,
   coverage). One shared shape across experiments; only executors, tools and score differ.
2. **Deterministic first.** Anything a rule, parser, profiler or script can do is code, not an LLM: profiling, type
   maps, prefixes, merge and dedup, lint, scoring, obvious repairs, null normalisation. Use an LLM only where rules
   cannot decide, and log why.
3. **Make it work, then compare.** First get the best system running on the calibration site, then freeze, then
   ablate. Give small models rules, skills, retrieval, few-shot and tools before judging them.
4. **Best model per role**, from the local roster; test licensed and open models, licence type is an axis. The
   user picks the model, VERITAS recommends.
5. **Research before design.** Literature check through connectors, web and browser. Save every source used to
   `project-veritas/misc/` and log it in `misc/SOURCES.md` before reading it. Report what could not be fetched.
6. **Never fabricate** values, sources or numbers. Mark what is unverified. If the user is wrong on the evidence,
   say so in chat.

## Measure honestly

7. **Ladder.** Pick rungs from the skill's baseline ladder and pre-register them. Always include an equal-token
   control (repeated sampling with the verifier) and a tool-less reflection control before claiming a multi-agent gain.
8. **Three scores:** as written, after deterministic repair, after LLM repair. Manual repair by us is a
   diagnostic, never a result.
9. **Typed outcomes.** Every run is success, model failure, harness error, timeout, excluded or repaired (which
   kind). A harness error never counts as a model failure. Retries are bounded and counted.
10. **Investigate every failure.** Read the artefact, find the cause, fix the system if fixable. Never accept a
    zero from a script verdict alone. Back up failed experiments, do not delete them.
11. **No cheating.** No gold-derived hints in prompts, no probes visible to builders or optimisers, calibrate and
    optimise on a different site from the test, no dummy values. Post-hoc changes are labelled.
12. **Equal-compute honesty.** Claims are made at equal token budget or with cost beside them. Reasoning tokens
    count. Report optimiser tokens separately and the break-even in runs.
13. **Explainability.** Log every agent output, tool call, tool result and source chunk so each decision traces to
    its cause. Disclose the harness (rules, skills, tools, loops, budgets) with every result.

## Run

14. **Hardware disclosed** with every number: CPU, RAM, GPU and VRAM, driver, engine and version, model tag,
    digest, quantisation, context, parallel slots. The run row carries an engine fingerprint.
15. **Hosted APIs are allowed** when the model does not fit or local is too slow, budget at most 100 EUR per year
    unless the user says otherwise. Label every hosted run (provider, model, date, reason) and say it was not
    local. Never send NADARA or any secret or restricted data to an API.
16. **Prefer the veritas server** for heavy or long work (see gitops.md 6.7). Check the GPU is free first, since
    other jobs share it. Never mix engines inside one comparison.
17. **Do not buy memory first.** Before recommending more VRAM or RAM, try in order: fewer tokens and prefix reuse,
    fewer slots or smaller context, MoE expert offload (`llama-server --n-cpu-moe`), CPU/GPU hybrid runtimes
    (Colibri, KTransformers) after a measured check, hosted API for public data. Lossy KV eviction is not a default
    on extraction tasks. Quantisation changes the model: each one is its own row.
18. **Do not start Docker or install vLLM or SGLang** for a study unless a measured bottleneck needs it.

## Document

19. **Experiment record** (`experiment-record.md`) is opened at design time and appended at every run, fix and
    decision. Paper sections are drafted from it.
20. **Everything documented:** environment, pipeline, attempts, failures, strengths, limits, outputs, in `.md`.
    No PII, keys or secrets. Changelog entries for implementation changes.
21. **Order of work:** research, build, make it work, freeze and pre-register, run test sites, ablate, add
    decision layer, update the record at each step.

## Context

22. **Context is an input, and it differs per dataset.** Column names, units, derived fields, primary versus redundant
    sensors, ontology namespaces and naming conventions are not guessable from a schema. A study that gives the model
    only the schema measures its guessing, not its ability. Every task gets a **context ladder**, pre-registered:
    C0 schema or profile only; C1 + generic rules; C2 + a **context card** (documented facts about this source);
    C3 + retrieval over documentation and prior artefacts, few-shot from another site; C4 + the organisation's own data
    dictionary or glossary. Each result states the rung it used.
23. **Context card rules.** One card per dataset, source or ontology. Statements come from documentation (vendor docs,
    dataset READMEs, standards, the customer's dictionary), each with its source reference, never from the gold or from
    what we learned by authoring it. Facts that only we know (our derived columns, our rulings) are disclosed as
    such, kept in a separate section, and tested as their own card condition. The card is versioned, hashed and stored next to the
    data. Build and tune the card format on a calibration site, test on another.
24. **Separate the effects.** Run no card, documentation card and auto card (deterministic parsing first, LLM draft only
    where rules cannot decide) as separate card conditions, so the card's effect is not mixed with hints, retrieval or repair.
    Report the card's size in tokens beside the score. Check that the card does not restate a gold answer: each
    statement traces to a public source, and the list of sources goes in the record. A task the card makes a lookup is
    called a lookup.

## Reliability, noise and disclosure (2026-10-14, Dan; from the review batch of that date)

25. **pass^k and state-based grading.** Run each task k times (k at least 3). Report pass@1 (mean success over the
    repeats) and pass^k (share of tasks that succeed in all k repeats): an agent that is right two times in three is
    not reliable. When an agent changes a store or files, grade the final state (expected result present, nothing else
    changed), not the agent's own account of what it did.
26. **Noise band first.** Before comparing conditions, rerun the frozen system at least three times on the evaluation
    set (seeds or repeats). The spread is the noise band. A difference between conditions inside the band is reported
    as no difference. The band goes in the record.
27. **Ten-field harness disclosure** (extends 13). Every result states: (1) loop and stop conditions (step, turn,
    time limits); (2) tools and how they are offered (all in the prompt or on demand); (3) providers and routing;
    (4) prompt construction (rules, skills, cards, retrieved text, order, hashes); (5) memory and session (what
    persists, compaction); (6) planning and reasoning mode (planner, thinking budget); (7) extension points used
    (hooks, MCP, plugins); (8) interface (API, CLI, client and version); (9) failure handling (retries, repair, what
    happens on a format error, whether a failed run still emits an artefact); (10) security model (sandbox,
    permissions, network).
28. **Go or no-go before adding an LLM step.** Where deterministic code already does a job, write down before the run:
    the baseline score, the minimum gain that justifies the LLM step, and the latency and cost ceilings. Check that
    the baseline in the comparison is the real code, not a simplified copy. Decide by the pre-written threshold.

## Harness improvement (2026-10-18, Dan; from Harness2, Xu et al., 2026, arXiv:2610.14224 (preprint))

29. **Harness-improvement rung (L11), after the frozen ladder.** Contrastive Propose-Probe-Compose: one reference run, an
    invariant editor (planning, tool use, context, delegation) and a domain editor (domain facts) each propose a changed
    harness, both are run on the same task under matched model and environment, and a composer merges them from the
    behavioural contrasts. No gold or verifier is used. Pre-register k and the mode (parallel or sequential). Compare at
    equal total tokens with L5s and L7r, report editor tokens separately and the break-even in runs. Add the negative
    control **L7e, edit without execution evidence** (editor sees only the base trajectory): it can hurt, so a gain over it
    is not just more prompt. **Activation check:** every adopted edit carries evidence that the changed component ran in
    the scored runs (a beacon, an executed-node record, an output-survival check or an adherence measure), graded
    available, reached or carried; without it a gain is not credited to the edit (Harness-RSI, Wei et al., 2026,
    arXiv:2610.18813 (preprint)).
30. **Budget identity in code.** The run ledger asserts at the end that planned runs equal recorded runs and that every
    run has exactly one typed outcome; a mismatch fails loudly. A run is never silently dropped or double counted.
31. **Eight-component vocabulary** for harness disclosure fields 4 and 7: system prompt, guardrails, memory, skills, tool
    guidance and scripts, subagents, plugins. Invariant and domain edits are two named card conditions (they map to
    context rungs C1 and C2) so their effects stay separate.
32. **Improvement library is an artefact, and untrusted input.** Each adopted harness is stored with its evidence (traces,
    contrasts, scores), hashed and rollback-able. A human approves any executable skill before adoption. Treat library
    entries as a poisoning surface. An LLM judge, if ever used, is of a different family from the editor.
    **Admission is not evidence:** a held-out score used to propose, rank, admit or choose what to report is search
    feedback, so pre-register which of the four uses each outcome serves; the locked set stays untouched until the one
    scoring (rule 36); report the final round, never the peak round.

## Hand QA and the failure catalogue (2026-10-18, Dan)

33. **A script is never the only judge.** Read by hand every trial the script does not score correct, every strict-false
    trial, every harness error and a seeded 10 percent sample of script-correct trials. Judge by meaning: aliases ("T01",
    "Turbine 01", "T1"), expression, units and scale, rounding, extra columns, IRI against label, yes or no forms. Write
    each verdict with its reason; the hand verdict overrides the script. Report stored, script and final (hand) scores with
    the number of trials read. A pattern found by hand becomes a labelled scorer or system fix and every run is re-scored.
    No gate passes with an open review queue.
34. **Read the artefacts, not only the answers.** A bad ontology makes everything bad. Before any question is scored, look
    at each generated ontology as a diagram (classes, named relations with direction, data properties per class) and read
    the mapping map by map; check instance counts per class against table rows, parsing of every model output, prompt
    length against the context, the system prompt, thinking mode and the other parameters.
35. **Walk the failure catalogue.** Before a run is scored or a gate passed, tick the catalogue in §12b of
    `project-veritas/docs/guides/agentic-experiment-design.md` (environment, data, questions and gold, ontology, mapping,
    parsing and harness, context and parameters, scoring, reporting) for that run. Unchecked rows are written as not
    checked. Every new failure class found is added there with its origin.

## Comparison statistics (2026-10-18, Dan; method from the crw benchmark pre-registration, reimplemented, not copied)

36. **Fixed paired decision procedure.** Every comparison of two conditions on the same items uses one pre-registered
    procedure, with the reference code `project-veritas/scripts/paired_gate.py`:
    (a) **Interval method fixed by sample size alone:** paired bootstrap of the mean per-item difference (seeded, 10,000
    resamples), BCa below 300 items, percentile from 300 up, never chosen after seeing the skew. Below 10 items no verdict.
    (b) **Asymmetric gate:** WIN needs the interval's lower bound at or above a practical floor written in advance (default
    +0.05 on a 0 to 1 score); BEHIND needs only an upper bound at or below 0, no floor, so losses always show; anything
    else is INCONCLUSIVE ("threshold not established", not "no difference"). A point estimate above the floor with an
    interval reaching under it is INCONCLUSIVE. The interval covers item sampling only, not label or judge error.
    (c) **Pre-registration hash:** the pre-registration file (one primary metric per comparison, floor, systems, gold
    hash, normalisation rules, seed) is hashed with SHA-256 into the run manifest; the report refuses to compare runs
    whose hashes differ. Secondary metrics never declare the headline verdict. Items that are timeout, error or empty for
    either condition leave the paired delta (never scored 0); report each condition's failure rate and a worst-case bound.
    Latency keeps timeouts at the cap and uses the median of per-item paired differences. Tuning happens on a separate dev
    set; the locked set is scored once.

## Four claims behind a harness gain (2026-10-20, Dan; from Harness-RSI, Wei et al., 2026, arXiv:2610.18813 (preprint))

37. **Four labels per harness-improvement comparison.** Result tables carry **selection** (the number is unselected, or
    the inference accounts for selection), **activation** (the edit ran: rule 29), **attribution** (the edit, not variance
    or extra compute, caused the difference: the update isolated, the inference envelope matched, a margin beyond the
    noise band of rule 26) and **improvement** (the gain holds beyond the tasks that formed the edit, stated by task
    distance: held-out tasks, another site, and later probes of earlier distributions to test retention as the library
    grows). Each label is met, partial or not met, with its evidence. Audit our own claim with the four labels before it
    enters a paper. An LLM may order the audit queue, never decide it (rule 33).

## Plan check, rehearsal and approval gate (2026-11-10, Dan; from a dynamic-workflow write-up, Khan, Level Up Coding, 19 Oct 2026, a blog: indicative only, not citable)

38. **Gate any executable plan before it spends.** Applies to every planner whose output is run (lead-written plans, agent
    action lists in the data-operations pipeline). (a) **Check:** a whitelist of rules, each forbidding one thing (length,
    names outside the offered kit, forbidden syntax, no result assigned); a refusal returns a reason the model can act on,
    at most two repairs, each counted. It guards against our own planner's mistakes and is not a security boundary.
    (b) **Rehearse:** run the plan once on a free stand-in model at real prices with a time limit, and with the same budget
    value the real run will see; calibrate the stand-in on one real run and report the estimate error. (c) **Approve:** a
    policy (cost limit and share of budget) written in the pre-registration before any plan is priced; above it a person
    decides. (d) **One budget meter:** every worker reserves a call's price before the call and settles after; at the cap it
    waits for a person. (e) **Answer ledger:** replies stored under a fingerprint of question and sample index; a repeat is
    free; in replay mode a miss is a typed harness error and never reaches the network. A lead-written plan is always paired
    with a fixed plan at equal cost and with a fixed plan told to repeat its rounds. Verifiers (skeptics) are conditions with
    a pre-registered precision gain and recall cost. Detail: design document §12c.

## Terminology (2026-10-13, Dan)

Do not call a variant of an experiment an "arm". Use "condition" and name the type: **querying condition** (how questions are
asked: VKG, Schema-Only SQL, Mapping-Annotated SQL), **builder condition** (which builder or harness version), **card condition** (which context
card or hint), **repair condition** (deterministic or LLM repair), **engine condition** (runtime or second engine). A bare
"condition" is allowed only where the type is clear from the heading.
Code identifiers, file names and CSV columns may keep "arm"; the word is for code only. In papers, records, rules and
explanations always write "<type> condition" (decision of Dan, 2026-10-13).
SQL querying conditions (Dan, 2026-10-27): **Schema-Only SQL (SO-SQL)** gives the model the physical schema and sample rows
only; **Mapping-Annotated SQL (MA-SQL)** adds a data dictionary generated from the same mapping that defines the VKG. The
VKG and MA-SQL are two interfaces to one mapping; SO-SQL is the baseline. Older records keep "plain" and "documented" SQL.

## Limits

Never more than 2 subagents at once without asking (CLAUDE.md). Repo reviews are done directly, not through agents.
