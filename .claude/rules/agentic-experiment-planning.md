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

# Agentic Experiment Design: Planning and Design (path-scoped part, split 2026-12-05)

Part of `agentic-experiment-design.md`, whose always-on core holds rules 1 to 13, the terminology and
the limits. This part holds Document, Context and the plan gate (rules 19 to 24 and 38). Rule numbers continue from the core. Mirrored with the core in
every repo that holds it; change all four files together, and keep the design document and the skill
in step as the core's header says.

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

24a. **A new method is written out in full from its primary paper (Dan, 2026-12-25).** Methods such as weight-space
    programming (WSP), FuRA, evolution strategies on language-model weights or a new reward or optimiser variant are new and
    are not part of the training data of the model that must carry them out, so a prompt that only names them gets the model's
    guess. Every prompt, task file or context card for an agent that must apply such a method says in detail what the method is
    and how it is done, written from the primary source paper (read in full, appendices included, saved to `project-veritas/misc/`
    first): the procedure step by step, inputs and outputs, what the method may and may not use, the paper's own cautions and
    failure cases, and its setup (models, budgets, turns, acceptance rules). The source texts themselves go into the agent's reach as
    files where the sandbox allows, and the prompt cites each with its identifier; a summary alone is not enough. A bare name
    ("do WSP", "use FuRA") is a defect, since it measures the model's guess at the method and breaks replication
    (`experiment-conduct.md` section 2). The record says which source texts the agent was given.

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

