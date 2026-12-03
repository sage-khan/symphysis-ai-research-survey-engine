# Interim Result Checks: Read the Run While It Runs, Fix Errors Early

**Standing instruction, 2026-12-03 (Dan):** "In experiments always check the interim results and reports as well.
Sometimes there are errors you can find that need fixing, and you can save time instead of doing a 24 hour run, then
seeing results, then fixing them and wasting 24 hours. If you see results on, for example, a 1 hour basis and see that
there is an error propagating, you can fix and improve the run. This way is more optimized." Mirrored in
`project-veritas`, `project-cogtwins` and every companion experiment repo (`.claude/rules/interim-result-checks.md` in
each). Change all together.

## The rule

1. **Check every running experiment about once an hour**, and at the first output of every new stage (first rows of a
   new ontology, model, condition or round). A run of a few minutes is checked when it ends; a smoke run is checked
   before the full run starts.
2. **Read the actual output, not only "is it alive".** Each check opens the newest rows and logs and looks at:
   - typed outcomes so far (success, model failure, harness error, timeout, excluded) and their rates;
   - error, timeout, empty-answer, parse-failure and undetermined counts, and whether they are rising;
   - a handful of rows read by hand (the answer, the artefact, the reasoner or scorer verdict), as in hand QA;
   - throughput against the plan (rows per hour, ETA), memory, GPU (`100% GPU` on the Spark) and disk;
   - anything constant that should vary (all zeros, all the same answer, one class everywhere, empty files).
3. **When an error is propagating, stop it early.** If a bug, a broken input, a wrong parameter, a CPU fallback or a
   rising timeout rate is spoiling rows, stop or pause the run, find the cause, fix it, test the fix on a small
   sample, and restart the affected part. Do not let a known-bad run finish just to look at it afterwards.
4. **Write it down.** Every interim check that finds something, every stop, fix and restart goes into the experiment
   record with its time, what was seen, what was changed and which rows are affected (`experiment-record.md`). Rows
   produced before a fix are kept, labelled and excluded by rule, never deleted.
5. **Push the interim files** as `remote-sync-often.md` says, so the checks and their evidence are on the remote.

## Pre-registered and frozen runs

Interim checks are allowed and expected on confirmatory runs too, but they look only for **errors and harness
problems** (items 2 and 3), never at which condition is ahead. The hypothesis outcomes (comparisons between
conditions, verdicts, effect sizes) are not computed or read before the run ends and the analysis is written, so the
early look cannot bias the result. A harness fix during a confirmatory run is a labelled post-hoc change: it repairs
the harness, never the design or the analysis, and the record says which rows ran before and after it.

## Applies to

Every experiment, benchmark, batch job, training or evaluation run in these repos, on `veritas`, the DGX Spark, the
laptop or a hosted API, and to agent studies (read the transcripts of the first tasks, not only the scores).
