---
paths:
  - "**/experiment-record*"
  - "**/preregistration*"
  - "**/PREREGISTRATION*"
  - "**/pre-registration*"
  - "**/experiment/**"
  - "**/experiments/**"
  - "**/results/**"
  - "**/runs/**"
  - "**/harness/**"
  - "**/configs/**"
  - "**/agentic-experiment-design.md"
  - "**/paired_gate.py"
---

# Agentic Experiment Design: Quality Check, Statistics and Harness Improvement (path-scoped part, split 2026-12-05)

Part of `agentic-experiment-design.md`, whose always-on core holds rules 1 to 13, the terminology and
the limits. This part holds Harness improvement, Hand QA, Comparison statistics and Four claims (rules 29 to 37). Rule numbers continue from the core. Mirrored with the core in
every repo that holds it; change all four files together, and keep the design document and the skill
in step as the core's header says.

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

