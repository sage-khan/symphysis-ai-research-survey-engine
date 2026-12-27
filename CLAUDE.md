# CLAUDE.md — Symphysis

## Agent and subagent concurrency

**Never launch more than 2 Agent/Task subagents at once without asking the user first.** Never fire off a fresh batch until the prior ones have finished, or the user has explicitly said it's fine to proceed. This includes a task that is itself known to internally fan out into further parallel subagents (e.g. graphify's semantic-extraction step spawning several chunk subagents per repo) — count those toward the total too, not just the top-level launches.

**Why this is a hard rule, not a preference:** on 2026-08-31, launching 8 parallel background agents at once (running the graphify knowledge-graph pipeline across this repo and sibling project repos) exhausted the account's Anthropic API session usage cap, and every in-flight agent failed mid-task. The user's own words at the time: "next time ask if you want to spawn more than 2 agents... I want all the work done but when you run the agents, it fucks up my complete usage count. already anthropic has fucked up the token limits." Usage headroom on this account is a real, already-strained resource, not something to spend freely on parallelism.

**How to apply:** Before launching Agent/Task calls, count how many are about to go out in that one message. If the total is more than 2, stop and ask whether to proceed at that concurrency or to batch the work (2 at a time, waiting for completion between batches) instead.

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- For codebase questions, first run `graphify query "<question>"` when graphify-out/graph.json exists. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).

## On-demand rules (path-scoped, outside the 150k always-on budget)

Some rule detail lives in `.claude/rules/` files with `paths:` frontmatter. Claude Code loads them only when a matching file is read or edited, so they do not count toward the instruction limit. **When a task of the kind below starts, read the file first, even before any matching file is opened.** Never move a behaviour rule (no em dashes, citation format, authorship, save-before-read, secrets, agent cap) into a path-scoped file: those must stay always-on. Mirrors the project-veritas split of 2026-10-14.

| Task | Read first |
|---|---|
| Large data files, chunked or atomic edits | `file-io-detail.md` |
| PDF, Office or image extraction | `file-conversion-non-text.md` |
| Docker, CI, Terraform, Kubernetes, dependency or pre-commit changes | `gitops-hardening.md` |
| Creating or restructuring a code project | `software-directory-structure-detail.md` |
| Any `.drawio` work | `diagram-drawio.md` |
| Designing or planning an experiment, context cards, pre-registration, plan gate and approval | `agentic-experiment-planning.md` |
| Running an experiment, hardware and engine disclosure, hosted APIs, reliability and harness disclosure | `agentic-experiment-run.md` |
| Scoring or reviewing results, hand QA, failure catalogue, paired statistics, harness improvement | `agentic-experiment-quality.md` |
| Writing an email, status update or report to a co-author, supervisor or any reader (also in Chrome) | `email-and-updates.md` |
| Writing or editing any prose, email, comment, review reply or post as Dan (AI-tell catalogue, variation, self-check) | `ai-tells-detail.md` |

Originals from before this split: `.claude/rule-backups-2026-10-14-instruction-budget-split/`.

## Splitting Oversized Rule Files (Dan, 2026-12-05)

Claude Code warns when the always-on instructions (every CLAUDE.md plus each rule file without `paths:` frontmatter) pass
150k characters, and splitting one always-on file into several always-on files saves nothing. So when an always-on rule
file grows past about 10k characters, or the repo's always-on total passes about 135k, split that file by sub-topic in
the same pass. A short always-on core keeps the rules that must apply every turn, while procedure and reference detail
move into path-scoped files (on 2026-12-05 agentic experiment design became a core plus planning, run and quality parts,
and writing style a core plus an email part). Each new file gets a row in the task table of this CLAUDE.md, started if
there is none, so it is read at the start of that kind of task even before a matching file is opened. Behaviour rules
(no em dashes, the colon rules, citation format, authorship, save-before-read, secrets, agent cap) never leave the core,
even when the core stays over the threshold. Back up every original under `.claude/rule-backups-<date>-<label>/` first,
and check by script that each line of the original survives in the new files. A file mirrored in other repos is split
the same way in every repo that holds it. Mirrored in `~/.claude/CLAUDE.md` and the CLAUDE.md of every sage-khan repo;
change all together.

## Design and video skills (Dan, 2026-12-27)

Installed globally in `~/.claude/skills`, so they work in this repo too:

- `/awesome-design-md`: before any UI, page or dashboard work, read this repo's `DESIGN.md` (write one from the skill first if
  there is none), borrow rules from the reference systems, never a company's identity, and check by screenshots.
- `/watch`: watch a YouTube video or a local film (frames plus captions, read locally).

## Coding and video skills (Dan, 2026-12-27)

- **ponytail** (DietrichGebert/ponytail): write the least code that does the job; `/ponytail-review` before a commit. JetBrains measured about 15 % less code and 10 % lower cost on real tasks.
- **Matt Pocock skills** (mattpocock/skills): engineering skills (diagnosing bugs, TDD, planning, PRDs); run `/setup-matt-pocock-skills` once per repo.
- **skill-inspector** with the `skillspector` CLI (NVIDIA): scan any new skill before installing it (`skillspector scan <dir> --no-llm`).
- **watch**: watch a YouTube video or a local film (frames plus transcript) before writing about it or cutting it.

The first two are enabled for this repo in `.claude/settings.json`; all four are installed for the user on the laptop.
