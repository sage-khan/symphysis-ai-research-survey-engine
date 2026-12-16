# Agentic Experiment Design (standing rule, from 2026-10-11; context section added 2026-10-12)

Applies to every new experiment in project-veritas and family repos: FCA, Symphysis, VKG, ontology generation,
CSV handling, document processing. Detail, ladders and report template: skill `agentic-experiment-design`.
Full design document: `docs/guides/agentic-experiment-design.md`.

**Keep three things in step (Dan, 2026-10-14).** Any change to this rule is made in the same pass in (1) the full design
document `project-veritas/docs/guides/agentic-experiment-design.md`, in its body sections with rationale and sources, not
only as a note; (2) the skill; (3) this rule in all eight mirrored repos. Dan reads the design document, not the rule files.

**Split 2026-12-05 (instruction budget).** This file is the always-on core, with rules 1 to 13, the
terminology and the limits. The other rules are path-scoped and load when experiment files are touched; read the
matching part at the start of that kind of task, even before a matching file is opened. The four files
are mirrored together and change together.

- `agentic-experiment-planning.md`: Document (19 to 21), Context (22 to 24), Plan check, rehearsal and
  approval gate (38).
- `agentic-experiment-run.md`: Run (14 to 18), Reliability, noise and disclosure (25 to 28).
- `agentic-experiment-quality.md`: Harness improvement (29 to 32), Hand QA and the failure catalogue
  (33 to 35), Comparison statistics (36), Four claims behind a harness gain (37).

Rule 15 stays in force every turn as a secrets rule, so never send NADARA or any secret or restricted
data to a hosted API.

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
    For every LLM or SLM call in every stage (data or example generation, teacher, judge, builder, evaluated model) the
    raw record is kept for review and reproducibility (Dan, 2026-12-16):
    - the exact request (messages and all settings) and the raw response as received, stream chunks included;
    - the reasoning the model returns (thinking blocks, reasoning fields, summaries). Request it wherever the provider
      offers it, decided before the run because it can change the settings. Where only a summary or nothing comes back,
      the record says so, and reasoning is never written from memory;
    - model ID, provider, time, usage, cost and stop reason, and the full session transcripts of agent harnesses.
    A script that keeps only the answer text is a harness error. Logs go into the repo, compressed and with secrets
    removed, while the run is going; files too large for git stay on the server with a manifest.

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
