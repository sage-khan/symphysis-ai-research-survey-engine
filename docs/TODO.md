# TODO: Symphysis

Created: 2026-10-14. Legend: [x] done, [~] in progress, [ ] open, [!] blocked or needs a decision.
Owner is Dan unless stated.

## Symphysis upgrade, requests of 2026-12-28 (Dan)

Each R line is one request from the prompt; the work items that answer it are named beside it. Findings and sources behind
the items are in `docs/planning/upgrade-review-2026-12-28.md`.

- [~] R1 awesome-design-md skill, UI recheck: G
- [x] R2 Existing enhancement plans read (our `docs/planning/`, the 2026-12-28 UI review, project-veritas reviews)
- [~] R3 Own review of the whole software: findings in the review document, fixes in A to H
- [~] R4 PDF, DOCX, MD, TXT and LimeSurvey input: A
- [~] R5 Different agents answer surveys on local LLMs and OpenRouter-type APIs: B, C
- [~] R6 Context, tools and guardrails per agent: C, G
- [~] R7 Error correction: C
- [~] R8 Task-specific prompts: E
- [~] R9 Speed: D
- [~] R10 Research on similar tools: EDSL, Inspect AI, Scalable Delphi, harness guidance
- [~] R11 Claude Code level harness: C
- [~] R12 Agent DID setup: F
- [~] R13 UI/UX: G
- [~] R14 This list, completed one by one
- [~] R15 sessions.md and memory.md: H

### A. Survey intake
- [ ] A1 One questionnaire model: sections, and questions of type single, multi, scale, matrix, rank, number, text, with
  required, help text and show-if rules. Checked before a survey is saved.
- [ ] A2 LimeSurvey `.lss`: real groups, question types, answer options, subquestions and languages (today every question is
  read as a criterion and options are lost). External entities switched off.
- [ ] A3 Markdown, TXT, DOCX (tables and lists included) and PDF: read questions with their options.
- [ ] A4 Optional model-assisted reading for messy files, where every extracted question must be found word for word in
  the document, or it is dropped and reported.
- [ ] A5 `symphysis import <file>` on the command line, and the same reader behind the web upload.

### B. Answering ordinary surveys
- [ ] B1 `questionnaire` instrument (today only BWM, AHP and choice-grid studies can run).
- [ ] B2 Option order rotated per repeat and mapped back, since all nine models tested by Rupprecht et al. (2025) favour the
  last option.
- [ ] B3 Results: distribution, mean, median and panel agreement per question, reasons beside the numbers.
- [ ] B4 CSV export, one row per agent, sample and question.

### C. Harness, guardrails and error correction
- [ ] C1 `expert` runtime in our own process (no separate OpenManus environment): look up evidence, answer section by section,
  validate, correct, review, revise.
- [ ] C2 Tool calling for Ollama, OpenAI-compatible (OpenRouter, Groq, Gemini, xAI) and Anthropic models.
- [ ] C3 Validation errors go back to the agent with the exact field to fix; a valid answer is never lost to a bad revision.
- [ ] C4 Separate reviewer in a fresh context, since agents over-praise their own work. It checks evidence and consistency,
  never which opinion is right.
- [ ] C5 Limits per agent: turns, tool calls, seconds, tokens, cost.
- [ ] C6 `max_cost_usd`, `network` and `agreement_threshold` are stored in the card but never enforced. Enforce them.
- [ ] C7 Transient provider faults retried with a pause; harness errors kept apart from model failures.
- [ ] C8 Resume a stopped run without asking finished agents again.

### D. Speed
- [ ] D1 Agents run in parallel, with a limit per provider; local models grouped so one is not reloaded for each agent.
- [ ] D2 A shared knowledge base is indexed once per run, not once per agent.
- [ ] D3 JSON-schema output where the provider supports it, to cut repair rounds.
- [ ] D4 Measure before and after on a real local run.

### E. Prompts
- [ ] E1 New system prompt for experts: what the role looks at, how to weigh evidence, when to say "I cannot judge this".
- [ ] E2 Instructions per question type, only for the types present.
- [ ] E3 Prompt version and hash in every trace. Older cards keep their old prompt so earlier studies reproduce.
- [ ] E4 Survey and agent proposers updated for questionnaires, tools and limits.

### F. Agent identity
- [ ] F1 Keys: today every agent made in the web UI derives its private key from a seed published in this repository, and the
  card prints the seed. New agents get a random key in a private key store.
- [ ] F2 Cards signed (JWS over canonical JSON, as in the A2A specification); a changed card is refused at run time.
- [ ] F3 Each agent signs its own answers (hash of samples, prompt and model). This is Phase A of the provenance plan.
- [ ] F4 `symphysis verify` and key rotation, and the same checks in the UI.
- [ ] F5 Old seed-based cards still load, shown as "reproducible, not secret".
- [!] F6 `did:web`: needs a domain chosen by Dan.

### G. UI/UX
- [ ] G1 `DESIGN.md` at the root.
- [ ] G2 Readable type (proportional for prose, mono for IDs and numbers), sentence case, contrast of 4.5 to 1.
- [ ] G3 New survey: drop a file, check the questions in an editor, create.
- [ ] G4 Survey page ordered by the work: Questions, Panel, Knowledge, Run, Results.
- [ ] G5 Agent editor in sections: Identity, Model, Context, Tools, Limits and guardrails.
- [ ] G6 Live run view: what each agent is doing now.
- [ ] G7 Questionnaire results with distributions and reasons.
- [ ] G8 Links that survive a reload.
- [ ] G9 Bug: editing an agent resets its runtime, model options, thinking mode and precheck.
- [ ] G10 Security: model-written Markdown is put into the page as raw HTML.
- [ ] G11 Screenshots at desktop and phone width, read and compared with `DESIGN.md`.

### H. Proof and records
- [ ] H1 Tests for every item above; full suite green in a clean environment.
- [ ] H2 Real run on a local model, answers read by hand.
- [ ] H3 README, changelog, diagnostics, sessions.md, memory.md.

### Later, not started in this pass
- [ ] L1 Remaining pipeline stages in `.claude/tasks.md` (bias detection, provenance auditor and others).
- [ ] L2 Reasoning capture for every provider and the experiment matrix (`docs/planning/`, section 9).
- [ ] L3 Any MCP server as an agent tool, one tool group per card.
- [ ] L4 Delphi rounds for ordinary questionnaires, with a mediator summary.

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
