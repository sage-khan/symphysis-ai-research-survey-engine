# Experiment Conduct: Reach the Goal, Replicate First, Do Not Stop at the First Failure

**Standing instruction, 2026-12-04 (Dan).** Applies to every experiment, benchmark, build or evaluation in every research,
paper and tooling repo of this family, whatever the method. WSP and VKG were examples, not the limit. When Dan writes
"etc", find the other cases of the same kind without being asked and deal with them too. Mirrored as
`.claude/rules/experiment-conduct.md` in `project-veritas`, `project-cogtwins` and every companion repo. Change all together.

## 1. Goal before method

- Open every plan with Dan's end goal in two or three plain sentences: what should work, for whom, and what would be
  published or deployed. If it is not clear, ask. Judge each step by that goal, not by the wording of a request or the
  name of a method. A method may change, and so may the paper's frame and title, when the evidence points to a better
  route to the same goal.
- Example (WSP): the goal is small models that write bad SPARQL made to write good SPARQL. Weight edits, a guided loop of
  edits by a frontier model, LoRA on generated examples and deterministic repair scripts (punctuation, format) may all be
  parts of the answer. A small model plus scripts that can run in production counts as a real result.

## 2. Replicate the paper first

- When a method comes from a paper, read all of it (appendices included) and reproduce its setup as written before
  changing anything: models, data, tools, budgets, number of turns and runs, acceptance rules.
- Show that our harness can reproduce one published positive result before reading our own negative result as evidence
  against the method.
- If hardware, cost or access prevents it, propose the closest setup, list every difference and its likely effect, and
  agree it with Dan before the run.

## 3. Before and during every run

- **API runs get a dry run first.** A free stand-in reads every input the real run will read and exercises every tool;
  list what can go wrong (auth, caching, timeouts, formats, caps, cost accounting) and fix it before spending. Then the
  smallest paid check, then the full run.
- **Every run, paid or not, is checked while it runs** (`interim-result-checks.md`); stop and fix a propagating error.
- Check that other users or jobs on a shared machine are not disturbed.

## 4. A bad result is investigated, not recorded and left

1. Read the outputs by hand and name each failure class (model, data, prompt, parameter, harness, format, scoring).
2. Fix what can be fixed with a small change, and say what was changed after seeing what.
3. For a blockage or repeated failure, do a literature review and deep research on that exact problem (sources saved to
   `project-veritas/misc/` first), then try what it suggests.
4. No one-size-fits-all. A fix that fails on one model is tried differently on the next, and each model gets its own
   diagnosis. Show the failure, then search for what works.
5. A method or result is frozen as failed only when the reasonable fixes are exhausted, the justification is written
   (what was tried, what the literature says, why it cannot work here), and Dan agrees to freeze.

## 5. Money and effort

- Never leave a result weak to save money or time. When more runs, turns or budget could change the answer, say so at
  once, with the evidence, the amount and the choices; Dan will decide. Never spend above an approved cap without his
  yes. A paper must never invite "if we had tried more, the result might be stronger".
- Ask for direction only after your own research, with a plan, options and a proposal (`decision-requests.md`).

## 6. What gets published

- The paper reports the method that works, first and mainly. Failed routes are summarised with how they were dealt with,
  in as much depth as the paper needs; the public repository carries the failed runs so readers can check.
- Honesty is not optional: no invented or unverified claim, no number without a file behind it. A win must be as well
  supported as a loss.

## 7. Keeping iteration honest (agreed by Dan, 2026-12-04)

- Iterate as much as needed on practice or development data. The locked test set is scored once, for the frozen system.
- If the system is changed after its test results are seen, the new claim needs a fresh locked set.
- The paper says how many variants were tried before the reported one and shows the controls (for example random edits,
  repair without the method), so the reported win is not read as one lucky pick.

## 8. Sessions, memory, records (Dan, 2026-12-04)

Every repo keeps, up to date and pushed:
- **`sessions.md`**: one dated entry per working session: what Dan asked, what was done, what was found, what is open.
- **`memory.md`**: the standing facts, decisions and preferences a new session needs.
- **Experiment logs, records and reports** (`experiment-record.md`): what happened, which choices were made and why, who
  decided, and the complete details, failures included.
Keep the file where the repo already has it; otherwise create it under `docs/experiment/` or `docs/`.

**Dan's words are shortened and cleaned** before they are written into any file: keep the instruction and its reason, drop
swearing and venting. Before anything goes to a public repository, the logs are read through and edited again (swearing,
private remarks, names and details not meant for publication).

## 9. Where sources go (Dan, 2026-12-04)

Every paper or page read is saved before it is read. Sources for VERITAS and its research companion repos go to
`project-veritas/misc/` (logged in `misc/SOURCES.md`). Other repos (blogs, course work, training and the like) keep them in
their own `references/` or literature folder, with the same provenance log.

Related: `agentic-experiment-design.md`, `experiment-record.md`, `interim-result-checks.md`, `decision-requests.md`.
