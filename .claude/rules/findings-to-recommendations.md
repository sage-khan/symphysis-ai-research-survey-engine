# Reporting Back: Read, Find the Cause, Research, Solve, Recommend

**Standing instruction, 2026-12-07 (Dan):** "You read the answer, analyze, give solutions to problems and then report to me.
I don't just want the issues, I want you to research, root cause analysis, more research, solutions (existing solutions or
your original ideas both), give me recommendations. That is what getting back means to me." Applies to every experiment,
run, check and result in every research repo. Mirrored as `.claude/rules/findings-to-recommendations.md` in every repo that
holds `experiment-conduct.md`. Change all together. It extends sections 4 and 5 of `experiment-conduct.md` and the
five-part form of `decision-requests.md`.

## What "getting back to Dan" means

A report never ends at the problem. Before Dan hears about a weak or failed result, a stuck run or a surprising number, the
work below is done and the report carries its outcome:

1. **Read the answers.** Open the actual outputs (queries, answers, transcripts, logs), not only scores, and name each
   failure class with one concrete example each (`agentic-experiment-quality.md`, hand QA).
2. **Root cause.** For each class, find why it happens: trace it to the prompt, the data (what the training examples did or
   did not show), the model, the harness, the scoring or the task. Test the suspected cause on a small sample where that is
   cheap, and say what was confirmed and what is still a guess.
3. **Research it.** Search the literature and known fixes for that exact failure (papers saved to `project-veritas/misc/`
   first, `experiment-conduct.md` section 4). Look at how others solved it, on the same kind of model or task.
4. **Solutions.** List the candidate fixes, both existing methods (cited) and our own ideas, each with what it changes, its
   cost in money and time, the evidence for it and the risk. Try the cheap ones on practice data before reporting, and report
   what happened.
5. **Recommendation.** One proposed route with the reason, the alternatives with their consequences, and what changes in the
   results under each, in the five-part form of `decision-requests.md`. Say what is already applied provisionally and what
   waits for Dan's yes (spend over a cap, anything on a locked test set, anything sent outside).

## Report shape

Short summary first (what ran, the number, the verdict), then per failure class: example, cause, research, solutions,
recommendation. Numbers come from files by script. Nothing is smoothed over; a cause that is only suspected is labelled so.

## Limits

- A check that finds nothing wrong needs only the one-line status; the full form applies when something is weak, wrong or
  surprising, and when a result is a win (what drove it, what still fails, what to do next).
- Iteration stays honest (`experiment-conduct.md` section 7): fixes are tried on practice data, the locked test is scored once
  for the frozen system, and a change after seeing test results needs a fresh locked set.
- Scheduled checks (crons) that end a run follow this rule in their final report, not in interim checks, which stay
  errors-only on frozen runs (`interim-result-checks.md`).
