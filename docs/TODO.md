# TODO: Symphysis

Created: 2026-10-14. Legend: [x] done, [~] in progress, [ ] open, [!] blocked or needs a decision.
Owner is Dan unless stated.

## Symphysis upgrade, requests of 2026-12-28 (Dan)

Each line is one request from Dan's prompt. The detailed work list built from them follows below once the research is in.

- [~] R1 Use the awesome-design-md skill and recheck how the UI can improve.
- [~] R2 Check our docs and project-veritas for existing enhancement plans.
- [ ] R3 Own review of the whole software and how it can improve.
- [ ] R4 Survey input from PDF, DOCX, MD, TXT and LimeSurvey files.
- [ ] R5 Different agents answer surveys, on local LLMs and on OpenRouter-type APIs.
- [ ] R6 Set different context per agent, with tool use and guardrails controlled per agent.
- [ ] R7 Error correction.
- [ ] R8 Prompts optimised for specific tasks instead of generic ones.
- [ ] R9 Speed.
- [ ] R10 Research similar tools and modules in other repos.
- [ ] R11 A Claude Code level harness, so agents answer like real experts.
- [ ] R12 Agent DID setup needs a lot of work.
- [ ] R13 UI/UX needs a lot of work.
- [ ] R14 Detailed TODO list, then complete it one by one.
- [ ] R15 Keep sessions.md and memory.md filled in.

## Try Symphysis on AgenticOS before writing more runtime code (added 2026-10-14, Dan approved)

Source: `project-veritas/docs/research/Work-in-progress/reviews/product-review-agenticos-oct2026.md` §5, and
`docs/planning/enhancement-opportunities-symphysis-ai-research-survey-engine-aug2026.md` (2026-10-14 section,
"Host platform option" and "Budget guard").

AgenticOS (`vstorm-co/agenticos`, Apache-2.0, cloned at `~/ProgramFiles/agenticos` @ `6f8d24c`, 2026-10-09) is a
self-hosted platform for building, versioning and governing agents: versioned agents, shared skills and context
files, recorded runs with tokens and cost, monthly budgets checked before each model request, approval policies,
a hash-chained audit log, container sandboxes, Ollama and vLLM among 27 providers. Symphysis today has its own
runtime layer (`runtime/ollama.py`, `runtime/openmanus.py`, see `docs/planning/governance-layer-and-runtime-backends-plan.md`).
The question: can a survey panel run on AgenticOS with less code than extending our runtime, and what would we lose?

- [ ] AO.1 Read before running: the piped installer, `docker-compose.yml`, `deploy/`, `backend/app/services/audit.py`,
  the agent and skill models, the API for creating agents and starting runs. Do not pipe the installer to a shell.
- [ ] AO.2 Where to run: Docker Compose is required. Not on the laptop (snap Docker cannot stop containers); on the
  veritas server only after checking free GPU, RAM and that nothing else is disturbed, in a throwaway project
  directory, removed afterwards (gitops.md 6.7). Point it at the existing Ollama endpoint; no hosted provider.
- [ ] AO.3 Map concepts: Symphysis agent card (did:key, capabilities, runtime_backend) to an AgenticOS agent and
  version; our skills and RAG corpus to its skills, context files and document search; our audit and lineage to
  its run records and audit chain; our capability-gated tools to its MCP registry and approval policies. Write
  the mapping as a table, with what has no counterpart (for example declared and attenuated spawning, lineage).
- [ ] AO.4 Pilot: one small existing survey (same instrument, same models, same seeds) run (a) on the current
  Symphysis runtime and (b) through AgenticOS via its API, with a thin adapter. Compare answers, failures,
  tokens, wall time and the code needed for (b).
- [ ] AO.5 Check what we would gain for free: per-agent budgets (note its known flaw: parallel runs can overshoot;
  test it), approval before a tool acts, recorded cost per run, the audit-verify command, sandboxed code tools.
- [ ] AO.6 Decision note in `docs/planning/`: adopt as a runtime backend (`runtime/agenticos.py`), borrow
  patterns only (budget guard, truncation checkpoint for the audit chain, socket-free sandbox), or reject, with
  the evidence from AO.4 and AO.5. Until then, freeze new runtime features that AgenticOS already provides.
- [ ] AO.7 Independent of the decision: add a budget guard to Symphysis (calls per run, time per run, tokens
  per day, reserved atomically before each model request), since the account usage cap has already stopped a
  run once.
