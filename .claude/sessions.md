# Session Log

Newest entry first. See `.claude/tasks.md` for the live working list this
log tracks against, and `.claude/memory.md` for durable decisions that
don't need re-litigating in a future session.

---

## 2026-12-28 (evening): did:web through GitHub Pages

Asked: another way to get `did:web` going without the university; then build it with GitHub Pages and publish a test agent.
Done: `identity/did_web.py`, `symphysis publish-did`, online check in `verify`, `pages.yml`, tests, docs. Ready, not online yet:
`did:web:sage-khan.github.io:symphysis-ai-research-survey-engine:agents:symphysis-test-agent`. Its card is on the laptop in
`~/.symphysis/did-web-test`, its key in the key store.
Open: Dan switches Pages on (Settings, Pages, Source "GitHub Actions"; the laptop token may not), then run `pages.yml` again
and `symphysis verify ~/.symphysis/did-web-test`. Later: showing the web identity in the interface, if wanted.

---

## 2026-12-28 (later): Which domain for `did:web`

Asked: only `veritas.ugr.es` is available; check the infrastructure notes and the server.
Found: the name suits `did:web` and is in public DNS, but HTTP and HTTPS from outside the university network fail, and the
server has nothing on port 443 except on the private network. The university opens a web server to the outside only after it
is registered; then come the firewall rule and the certificate. No record that the registration was filed.
Done: `docs/TODO.md` F6 and README updated. No code, nothing changed on the server.
Open: whether the registration was filed. Until then agents keep `did:key`.

---

## 2026-12-28: Large upgrade (questionnaires, expert runtime, identity, web interface)

Asked: use the awesome-design-md skill, recheck the UI, read the enhancement plans, review the software, research similar
tools, write a detailed TODO and complete it. Surveys from PDF, Word, Markdown, text and LimeSurvey, answered by different
agents on local models and OpenRouter-type APIs, with context, tools, guardrails, error correction, better prompts, speed,
a harness that works like a real expert, better DIDs and a better UI.

Done: everything in sections A to H of `docs/TODO.md` except `did:web`. Summary in the changelog entry of 2026-12-28,
faults in `diagnostics.md`, evidence and sources in `docs/planning/upgrade-review-2026-12-28.md`.

Found: small models anchor on any number in the evidence, even when it measures something else. Better wording did not
help; answering before seeing the evidence did in part (9 of 12 repeats kept their own estimate). Two agents with different
models at once made the local server slower (416 s against 222 s), since it reloads the model at every call. One small
survey, so an indication only.

Open: a paid check on OpenRouter (needs a key), the domain for `did:web`, the same panel on larger models, and L1 to L8 in
`docs/TODO.md`. The Tailscale deploy sign-in of 2026-12-12 still waits for its credential.

---

## 2026-09-06: Pipeline stages, setup-review and response-review as real child spawns

Asked: whether to bring in an external agent-orchestration framework
(deepagents, OpenManus, scale-agentex, vllm agentic-api, a "DeepSeek
harness") for a planner-plus-specialized-subagents survey pipeline, and to
list every subagent this pipeline should eventually cover.

Found before writing anything: this branch already vendors OpenManus with
a real `PlanningFlow` (unused by this codebase, by design; see the plan
doc's own principle that domain logic never leaves Symphysis's own code),
and `spawning/spawn.py`'s `mint_child`/`declare_child` were already fully
built and tested but called by nothing outside their own test file (Phase
3 task 19 in `docs/architecture/governance-layer-and-runtime-backends-plan.md`,
explicitly deferred). Recommended against adopting any external framework
wholesale; recommended finishing task 19 instead, generalized past its
original per-instrument-level scope.

Built: `spawning/pipeline.py` (config-driven pipeline stages, `survey.yaml`'s
new `pipeline:` key), `instruments/setup_review.py` and
`instruments/response_review.py` (meta-instruments reusing `Agent.run()`'s
existing machinery), wired into `orchestrator.py` before/after the panel
loop, a new report section, tests (`test_pipeline.py`,
`test_setup_review_instrument.py`, `test_response_review_instrument.py`,
`test_config_pipeline.py`: 21 new, all passing; full suite re-run,
322 passed/0 regressions). README/changelog/plan-doc status all updated in
the same change per `documentation-maintenance.md`.

Full 10-item subagent taxonomy and priority queue for the remaining 8
stages recorded in `.claude/tasks.md`; Dan to confirm/reorder before #1
(rejection/skip diagnostician) starts.

Same session, follow-up ask: a plan for LLM output watermarking (so a
claimed AI-panel response cannot be faked) plus a mechanism to verify a
survey's results genuinely came from this tool and were not deliberately
altered afterward. Wrote `docs/architecture/provenance-and-watermarking-plan.md`
(threat model, two-layer design: generation-time attestation signing,
buildable now with the existing did:key/Verifiable Credential
infrastructure; real statistical text watermarking, research-gated and
provider-dependent, not yet scoped for a start date). Nothing under this
plan is built yet; tracked in `.claude/tasks.md`.

---

## 2026-08-19 — Session continuity system (sessions.md, memory.md, tasks.md)

Set up the same session-continuity pattern used in
`coder-with-vibes-taylor-francis` and `ec-council`, applied here for
consistency across Dan's repos: this file (`.claude/sessions.md`, dated
append-only log, read first when resuming, written before ending any
session or risky operation), `.claude/memory.md` (durable decisions, not a
diary), and `.claude/tasks.md` (live working list, annotated with `DAN:`
lines for Dan's own decisions, folded into `docs/development/changelog.md`
once emptied per this repo's own `documentation-maintenance.md`). All three
live under `.claude/`, not the repo root, matching `creator-flow`'s
placement (a cleaner root, not cluttered with internal working files).

**Still open:** none from this pass. `memory.md` and `tasks.md` are freshly
seeded and will need real entries as work actually happens.
