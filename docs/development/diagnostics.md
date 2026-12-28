# Diagnostics

Bugs found, their root cause, and the fix. Kept separate from
`changelog.md` (which tracks what changed) so root causes stay easy to find
later.

## Faults found during the upgrade of 2026-12-28

| Found by | Fault | Root cause | Fix |
|---|---|---|---|
| Uploading a PDF as knowledge | Always failed | `routers/knowledge.py` imported `.parsing`, which never existed under `routers/` | Uses `symphysis.intake.document_text` |
| Opening `...llama3.1-8b...` in the web UI | 400, though the survey is listed | The id check allowed no dot | Dots allowed after the first character; `..`, slashes and leading dots still refused |
| Editing an agent in the web form | Runtime, model options and precheck went back to defaults | The endpoint rebuilt the card from the form alone | Fields that were not sent keep their value |
| Reading the web code | A model's Markdown could run script in the page | `marked` output inserted without cleaning | DOMPurify in one shared component |
| Second run of a panel | An agent skipped this time still counted through its old answers | Only `result.json` was looked at | `skipped.json` marks the latest run |
| Stop button in the browser test | A stopped agent was listed as "rejected by guardrails" | An empty result looked the same as a refused one | Reported as stopped |
| Option editor in the browser test | Options of an uploaded survey were blank | The upload sent plain strings, the saved survey codes with labels | The upload sends codes too |
| Word file with automatic numbering | Questions ran together | Word stores the numbers in the style, not in the text | Numbering rebuilt from the document's definitions |
| `symphysis sign <folder>` | Traceback | A folder was read as a card | Refused with a plain message |

## Every deploy failed from 2026-11-17: Tailscale auth key expired; backend down since the veritas reboot

**Found:** 2026-12-12, CI/CD history. Every run on `main` from 2026-11-17 to 2026-12-12 ended red (29 failed, 6 cancelled by a newer push), while
Validate, Test and Package passed in every failed one. Only "Deploy to production server" failed, always at "Connect to
Tailscale", five attempts each ending in `backend error: invalid key: API key does not exist`. The last green run was
2026-09-30.

**Root cause:** the repository secret `TAILSCALE_AUTHKEY` was set on 2026-08-03. Tailscale auth keys expire after at
most 90 days and an expired key is deleted, hence "does not exist". No push happened between 2026-09-30 and
2026-11-17, so the first run after expiry was the first failure. The action itself now marks `authkey` as deprecated
in favour of an OAuth client.

Second finding while checking the server: the backend container `sage-backend` on `veritas` has been `Exited (255)`
since 2026-10-11 14:05 UTC, still on commit e4f8e96 (2026-09-30). It was started without a restart policy, so a host
restart left it down, and with deploys failing nothing brought it back. The frontend is a `nohup` Vite process and
is gone too (ports 8100 and 5180 closed).

**Fix:** (1) the deploy job now prefers a non-expiring sign-in: a Tailscale OIDC trust credential bound to this
repository and its `production` environment (needs `id-token: write`, no stored secret), or an OAuth client; the auth
key stays only as a fallback that warns. (2) `--restart unless-stopped` on the backend container. Needs one step in
the Tailscale admin console by the tailnet owner: create the trust credential (or OAuth client) with the `auth_keys`
scope and tag `tag:ci`, allow `tag:ci` to reach the server on 22, 8100 and 5180 in the policy, then set the repository
variables. The next push to `main` then deploys. The frontend still does not survive a host restart; open item.

**Manual deploy, 2026-12-14 (exception approved by the maintainer for this day only):** while the Tailscale sign-in
of the pipeline waits for the trust credential, the maintainer ordered the server to be updated by hand over
`ssh veritas`. At 09:18 CET the checkout `~/projects/symphysis-ai-research-survey-engine` was fast-forwarded from
e4f8e96 to 867a777 (`git pull --ff-only`; the untracked `surveys/bsi-hawc-bwm/` was left alone), and both services
were recreated with exactly the commands of the deploy step in `.github/workflows/ci-cd.yml` (backend container with
`--restart unless-stopped`, frontend Vite server through the PID file). Health checked from the server and over
Tailscale from a laptop: `/api/health` returned `{"status":"ok"}` and the frontend 200. Per the GitOps rules this is a
manual change outside the pipeline, hence recorded here; the next green deploy recreates both services from `main` and
closes it. Follow-up: the maintainer sets the Tailscale trust credential and the variables `TS_OIDC_CLIENT_ID` and
`TS_OIDC_AUDIENCE` (from 2026-12-15).

## Vendored OpenManus's ToolChoice.REQUIRED crashed the whole sample on one dropped tool call, instead of retrying

**Found:** live run of the real ReAct/tool-calling harness (`runtime_backend:
"openmanus_react"`, `_openmanus_driver.py`), TrustRouter L2, qwen3:14b,
2026-09-02. All 6 RAG-enabled agents (`*-rag-openmanus`) failed 100% of
samples (0/18 accepted), while all 6 matching base agents mostly succeeded
(14/18). Every RAG failure's `conversation.jsonl` entry was identical:
`provider call failed: OpenManusProviderError: ValueError: Tool calls
required but none provided`.

**Root cause:** vendored `app/agent/toolcall.py`'s `ToolCallAgent.act()`
raises a hard `ValueError(TOOL_CALL_REQUIRED)` the moment a step's
completion contains zero tool calls under `tool_choices = ToolChoice.
REQUIRED` (this survey-elicitation agent's setting, so a plain-text answer
is never silently accepted as a real one). `_openmanus_driver.py`'s
per-step loop had no handling for this exception at all: the first time it
happened, the whole sample died right there, with no retry and the model's
already-recorded (in `think()`, before `act()` raises) failed text attempt
simply discarded. A RAG agent's prompt sequence (retrieve from its own
dedicated corpus, then retrieve from the shared knowledge repo, THEN
submit) is one full extra tool round-trip longer than a base agent's
(retrieve from shared knowledge once, then submit), which was the visible
correlation, though see the note below on how deterministic this actually
is.

**Fix:** the flat (non-panel) step loop in `_run()` now catches
`ValueError(TOOL_CALL_REQUIRED)` specifically, increments the step counter,
appends one corrective user message ("you MUST call the tool, do not
restate the answer as plain text") to the agent's own memory, and retries
the step, up to 3 consecutive recoveries before re-raising (so a model that
is genuinely, persistently incapable of tool-calling still terminates via
this bound rather than looping to `max_steps` silently). This is the direct
tool-calling-path analogue of the "RAG context made qwen3:14b answer with
full criterion labels" entry above (same underlying idea: restate a
hard requirement at the actual point of generation, don't just state it
once earlier and hope it survives), but a different failure surface (the
tool-calling API's own hard enforcement, not a text/JSON-parsing drift).

**Important honesty note, checked before writing this up:** after applying
the fix, all 4 RAG agents re-tested (`compliance-officer`, `bim-coordinator`,
`data-engineer`, `structural-engineer`) passed 3/3 cleanly, but **the new
recovery path never actually fired for any of them** (`grep -c
tool_call_required_recovery */conversation.jsonl` = 0 across all four). So
while the fix is a real, independently-justified hardening of a genuine
crash-the-whole-sample bug in the vendored agent's REQUIRED-mode handling
(worth keeping regardless), it is NOT confirmed to be the actual cause of
the original 18/18 RAG failure -- that specific failure did not reproduce
on re-test even before the new recovery code could have intervened, which
points more toward a transient cause (the veritas server was running
concurrent Ollama model load from other phases of this same project at the
time of the original failing run) than a deterministic prompt-length/
recency defect. Recorded here plainly rather than claimed as a confirmed
fix for the specific incident, per this project's standing rule against
reporting an inflated success.

## RAG context made qwen3:14b answer with full criterion labels (or abandon JSON) instead of bare codes

**Found:** same live run (TrustRouter SLM Panel Run 1, level L1). Every RAG-enabled
agent (`*-rag-ollama`) failed 100% of samples (0 accepted / 15 attempted for
`bim-coordinator-rag-ollama`), while the matching base (non-RAG) agent for the
same role succeeded 5/5. Reading rejected samples: some used the full label
instead of the bare code (`"best": "DVS (Data Value Score)"` or
`"F (Technical Feasibility Fit)"` instead of `"DVS"`/`"F"`), and the worst
cases abandoned JSON entirely for a discursive markdown answer with headers
and prose reasoning, no JSON object at all.

**Root cause:** `instruments/bwm.py::build_messages` builds `user_parts = [task]`
(the JSON-schema instructions, using bare short codes) and then, only when
`context_chunks` is non-empty, *appends* the reference material after it
(`Reference material to ground your judgement:\n\n{joined}`) with nothing
after that. This survey's shared knowledge repository includes the real,
verbatim human-facing survey instrument (`trustrouter_expert_questionnaire_v5_real_survey_instrument.md`),
which correctly tells a HUMAN respondent to write out full labels ("Glossary
lock ... Use these exact four full labels in Best/Worst"). For a base agent
(short prompt: 3 shared-knowledge files only), the model still weighted the
earlier bare-code JSON-schema instruction correctly. For a RAG agent (the
same shared knowledge plus its own role-specific corpus chunks appended on
top), the reference material became long enough that a straightforward
recency effect took over: the LAST thing the model read before generating
was the human-survey glossary telling it to use full labels, not the JSON
schema stated earlier, so it followed the reference material's own
(correct-for-a-human, wrong-for-this-agent) convention instead.

**Fix:** `build_messages` now appends one final short reminder *after* the
reference material, restating (a) the exact bare-code list for this level
and (b) "respond with ONLY the JSON object" -- so the schema requirement is
the last thing read regardless of how much reference material precedes it.
This is the same class of fix already applied once in this codebase for a
different rule (the per-level self-rating ratio rule, restated locally
instead of stated once up front, see the "qwen2.5:32b still rated
Best-to-itself as 9" entry below) -- a rule stated early and only once loses
to whatever is read last, and the fix is always to restate it at the point
of generation, not to state it more emphatically earlier. New regression
test: `tests/test_bwm_instrument.py::test_build_messages_restates_bare_codes_after_context_so_it_is_read_last`.
Full suite: 309 passed.

**Not yet re-verified against a fresh live run** at the time this entry was
written -- the run was stopped after 4/12 L1 agents (all base, all correct)
to apply this fix, and restarted from scratch so every sample across all 7
levels uses the same, final prompt structure.

## Flat bwm.py crashed the whole run instead of rejecting one malformed sample: missing dict-type guard

**Found:** live run of the TrustRouter SLM Panel Run 1 (2026-09-01, qwen3:14b,
per-level flat-bwm surveys, see `scripts/build_trustrouter_slm_run1_per_level_surveys.py`)
on the veritas server. Level L1's `symphysis run` crashed the entire process
with an uncaught `AttributeError: 'str' object has no attribute 'items'` in
`instruments/bwm.py::parse`, aborting the whole survey (zero results written)
rather than rejecting the one malformed sample and continuing.

**Root cause:** `parse()` read `vec = data.get(field_name, {})` (for
`best_to_others`/`others_to_worst`) and immediately called `set(vec)` then
`vec.items()` with no check that `vec` was actually a JSON object. qwen3:14b
returned one sample with `best_to_others` as a bare string rather than an
object, something qwen2.5:14b/32b never produced in prior sessions, so this
path had never been exercised live before. `instruments/hierarchical_bwm.py`'s
`_validate_level_fields` already had the correct `isinstance(vec, dict)`
guard (added when that module was factored out for the Phase 3 per-level
flow) -- this fix was never backported to the older flat `bwm.py`, which is
what every per-level survey in this run actually uses.

**Fix:** `bwm.py::parse` now checks `isinstance(vec, dict)` before treating
it as one, appending a `"{field_name} must be an object"` error and
`continue`-ing to the next field instead of crashing, exactly mirroring
`hierarchical_bwm.py`'s existing guard. Also backported that module's
`isinstance(value, bool)` exclusion (Python's `bool` is a subclass of `int`,
so `1 <= True <= 9` is `True` and a bare `isinstance(value, int)` check would
silently accept a JSON boolean as a valid rating). New regression tests:
`tests/test_bwm_instrument.py::test_parse_rejects_best_to_others_that_is_not_an_object_instead_of_crashing`
and `::test_parse_rejects_a_boolean_rating_value`. Full `tests/test_bwm_instrument.py`
suite: 13 passed.

## GPU vs CPU inference on the veritas server: partially used, not unused, and not fixed here

**Found:** `nvidia-smi` fails outright on the veritas server (`Failed to initialize NVML:
Driver/library version mismatch`), which makes it look like the GPU is unreachable. Checking
further: `/proc/driver/nvidia/gpus/*/information` confirms a real GPU, an NVIDIA GeForce RTX
5080; `/proc/driver/nvidia/version` reports the loaded kernel module at `595.71.05`, while
NVML's userspace library reports `595.84`, a real version mismatch between the two halves of
the driver stack (usually caused by a package update that installed new userspace libraries
without the kernel module being rebuilt/reloaded, or vice versa; typically fixed by a driver
package realignment followed by a reboot to load the matching kernel module).

Despite `nvidia-smi` itself being broken, Ollama's own runtime does not go through it and still
partially uses the GPU: `ollama ps` consistently reported a `32%/68% CPU/GPU` split for
`qwen2.5:32b` throughout this session's slow validation run, and `top` confirmed genuine,
sustained CPU compute (1900%+, 19+ cores) alongside it, not an idle GPU. The RTX 5080 has 16GB
of VRAM; `qwen2.5:32b`'s own weights are 22GB, so roughly a third of its layers cannot fit in
VRAM and fall back to CPU regardless of driver health. `qwen2.5:14b` (9.0GB) and the other
already-pulled 7B-14B models comfortably fit within 16GB with room for context, and should run
without CPU spillover.

**Not fixed here, deliberately:** realigning the driver stack most likely requires an
`apt`-level driver package update and a reboot. This is a shared server currently running many
other stateful services (Postgres/TimescaleDB, Neo4j, Qdrant, OpenSearch, Redis, MinIO, and
several `veritas-svc-*` containers) that a reboot or a broken driver reinstall attempt could
disrupt; this was not attempted mid-session without the user's explicit go-ahead and without a
maintenance window that accounts for those other services.

**What this means practically:** for any model whose weights exceed roughly 14-15GB (leaving
headroom for context) on this specific GPU, expect partial CPU fallback and materially slower
generation, independent of whether the driver mismatch above is ever fixed. Prefer a model that
fits comfortably within 16GB VRAM when speed matters more than raw model size; the driver
mismatch is a separate, real issue worth fixing at a planned maintenance window, not a cause of
the specific slowness observed with `qwen2.5:32b` this session (that was VRAM capacity, not the
driver bug).

## Analytics classified an agent that was still running as "skipped"

**Found:** while investigating why a live run's `/analytics` showed a large number of agents as
"skipped" almost immediately after restarting, checked one such agent's own conversation log
directly: it had only a `qa_precheck` and a `tool_call` entry, no `raw_completion`, no
`rejected`, no `result.json`, meaning it had not actually failed at all, it simply had not
finished its first sample yet.

**Root cause:** `compute_analytics()` classified any agent with a runtime folder but no
`result.json` as `"skipped"` unconditionally, with no way to distinguish "the orchestrator
caught an error and moved on" (genuinely skipped) from "this agent just hasn't produced a
result yet" (still running). Both look identical on disk at the instant they're queried, since
`result.json` is only written once an agent's run completes. This directly fed the same false
impression during earlier long qwen2.5:32b runs this session, where progress looked stalled at
"N skipped" for long stretches that later turned out to just be normal, slow, still-in-flight
generation.

**Fix:** `compute_analytics()` now takes an `is_running: bool` parameter; when true, a
no-`result.json` agent is classified as the new `"in_progress"` status instead of `"skipped"`,
with its own message ("the survey is still running; this agent has not finished its samples
yet"). `GET /api/surveys/{id}/analytics` passes `is_running=(current run-status == "running")`.
The web UI's live progress panel and Analytics tab both render `in_progress` distinctly (amber,
"In progress") from the red "Skipped" state, and the progress bar's "done" count now excludes
`in_progress` agents (they are neither finished nor genuinely failed). 165/165 tests pass,
including a new regression test asserting the same on-disk state classifies differently
depending on `is_running`.

## qwen2.5:32b was too slow to validate in practice: reverted to qwen2.5:14b after the per-level fix

**Found:** qwen2.5:32b's own weights (22GB) exceed the veritas server's GPU VRAM (an RTX 5080,
16GB), confirmed via `ollama ps` reporting a persistent 32%/68% CPU/GPU split throughout the
run: roughly a third of the model's layers run on CPU. `top` confirmed genuine, sustained heavy
CPU load (1900%+, 19+ cores) during generation, not a hang. At this speed the full twelve-agent,
five-repeats-each hierarchical_bwm survey did not finish in over an hour and made only marginal
progress (2 of 8 attempted agents contributing after 40+ minutes).

**Root cause:** the earlier model-swap decision (see the "every small/mid local Ollama model
failed" entry above) picked the largest available model without checking it would fit the
GPU's actual VRAM, so most of the expected speed benefit of a real, non-CPU-only run was lost
to partial CPU fallback regardless of correctness.

**Fix:** with the per-level ratio-rule restatement now in place (a more surgical, better-
targeted fix for qwen2.5:14b's specific observed failure, rating Best-to-itself as 9 on L1),
reverted every local-model role back to qwen2.5:14b (9.0GB, comfortably fits the RTX 5080's
16GB VRAM with room for context, confirmed to run without CPU spillover). This tests the actual
hypothesis directly: was qwen2.5:14b's earlier L1 failure a genuine capability ceiling requiring
a larger model, or a prompt-clarity gap the per-level fix already closes. See the veritas
server's GPU/CPU inference investigation for the broader finding that the driver/NVML version
mismatch (`nvidia-smi` reports 595.84 vs the loaded kernel module's 595.71.05) prevents `nvidia-smi`
from running at all, though Ollama's own runtime still partially uses the GPU regardless; a
proper fix (likely a driver package realignment and reboot) was deliberately not attempted
mid-session on a shared server running many other stateful services.

## CI/CD still showed "no jobs run" after the line-1 YAML fix: a second schema error

**Found:** after quoting line 1's `name:` value (see the entry below), GitHub Actions still
reported no jobs running on push. Installed `actionlint` (not available in this environment by
default, downloaded the release binary directly) and ran it against the workflow file directly,
which a plain `yaml.safe_load()` cannot catch since the YAML itself is syntactically valid;
this is a GitHub-Actions-schema-level error, not a YAML-level one.

**Root cause:** the `deploy` job's `environment.url` field referenced `secrets.SYMPHYSIS_SERVER_HOST`.
The `environment.url` field only allows a specific, narrower set of contexts (`env`, `github`,
`inputs`, `job`, `needs`, `runner`, `strategy`, `vars`, `steps`); `secrets` is not among them.
GitHub Actions validates a workflow's entire job graph before running anything, so one job
having an invalid expression in a disallowed context appears to fail the whole run at the
validation stage, exactly matching "no jobs were run" rather than "one job failed."

**Fix:** removed the `url:` line from the deploy job's `environment` block (a purely cosmetic
convenience link in the GitHub UI's Environments view, not required for the deploy step itself
to run). `actionlint` now reports zero errors. The identical root-cause bug (the line-1 quoting
issue only, this repo's own deploy workflow never had the `secrets`-in-`environment.url`
mistake) was also found and fixed in `project-cogtwins`'s `ci-cd.yml`, which this repo's
workflow was modeled on.

## The shared default system prompt template hardcoded one survey's domain for every survey

**Found:** writing `docs/getting-started.md`'s walkthrough with a deliberately non-construction
example survey (three generic SRE failure modes), then reading the actual prompt an agent
received: it opened with "You are completing a structured Best-Worst Method expert-elicitation
survey for a construction-industry blockchain suitability framework (the Blockchain Suitability
Index, BSI)", regardless of the survey actually being run.

**Root cause:** `config/prompts/expert_panel_system.txt`, the file every agent card falls back
to (`web/backend/routers/agents.py`'s `DEFAULT_PROMPT_TEMPLATE`) unless it names a different
`system_prompt_template`, had BSI/construction wording baked into its shared default text, not
just into `bsi-hawc-bwm`'s own survey-specific rulefile and knowledge_repo (which correctly do
name BSI/construction, since that survey really is about BSI/construction). Any other survey
created without explicitly overriding this field, including through the web UI's New Survey
form, silently told every one of its agents it was doing BSI construction work.

**Fix:** genericized the shared default template's wording (now: "the specific criteria, their
meaning, and the survey's subject matter are given to you below, in the task itself and in any
rules or reference material provided alongside it"), which loses nothing for `bsi-hawc-bwm`
specifically since its actual domain framing already comes from its own rulefile, knowledge_repo
primer, and the instrument's own per-level criterion descriptions, none of which depend on this
shared file's wording. 164/164 tests pass (none asserted on the old hardcoded string).

## qwen2.5:32b still rated Best-to-itself as 9 on L1 with the ratio rule stated once, up front

**Found:** after swapping to qwen2.5:32b (see the entry above), re-ran and checked
blockchain-engineer-base-ollama's fresh output specifically (isolated from older, accumulated
batches in the same conversation.jsonl by its own qa_precheck timestamp, since a separate
tooling issue, described below, meant the file was never actually cleared between runs): 12 of
15 attempts still failed with `Level 'L1': best_to_others[best] must be 1, got 9`. The
ratio-vs-score rule was confirmed present in the exact prompt this agent received. L1 was the
only level with this failure; L2 through L3e, further from the rule statement in the prompt,
mostly succeeded at it.

**Root cause:** the ratio rule was stated once, in the shared intro, before all seven levels;
each level's own task text only pointed back to it ("see the ratio rule above"). L1 being the
level closest to that statement, not the farthest, ruled out "the rule faded from context" as
the explanation; something about L1 specifically (its four abstract, headline-sounding
criteria: Data Value Score, Technical Feasibility Fit, Economic Value, Attack Resistance) seems
to prime a "this is the most important decision, rate it emphatically" response that overrides
a rule stated once and only referenced, not restated, at the point of generation.

**Fix:** `instruments/hierarchical_bwm.py`'s per-level task template now restates the
self-comparison-is-1 rule locally, inline, for every level ("a ratio, not an importance score,
so Best-to-itself is exactly 1, never 9"), instead of only pointing back to the shared intro.
Deliberately kept in lowercase ("a ratio") rather than repeating "RATIO" in capitals seven
times, so the existing regression test asserting the canonical rule statement appears exactly
once still holds.

## docker exec's glob was expanded by the host shell, not the container's, so cleanup silently no-op'd

**Found:** while trying to isolate a specific run's rejection data, found the same agent's
`conversation.jsonl` contained multiple batches from different runs/models concatenated
together, even though each run was preceded by an explicit cleanup command.

**Root cause:** the cleanup was run as `ssh host "docker exec <container> rm -rf /app/surveys/.../*/conversation.jsonl"`.
The `*` glob is expanded by whichever shell first parses the command line, here the remote
host's own login shell (since the whole `docker exec ...` string is one argument to the outer
`ssh`), not a shell running inside the container. `/app/...` does not exist on the host
filesystem (it is a path inside the container's own filesystem namespace), so the host shell's
glob matched nothing and, per default (non-nullglob) bash behavior, passed the literal
unexpanded string `*/conversation.jsonl` through to `rm -rf` inside the container, which
silently found no file by that literal name (`-f` suppresses the "no such file" error) and
deleted nothing.

**Fix:** wrap the remote command in an explicit `bash -c '...'` so glob expansion happens
inside the container's own shell, where `/app/...` is real: `docker exec <container> bash -c
'rm -rf /app/surveys/.../*/conversation.jsonl ...'`. This is an operational mistake in how the
cleanup was invoked from outside the app, not a bug in Symphysis's own code; noted here because
it directly caused several minutes of misdiagnosis (attributing a fresh model's behavior to
stale leftover data from an earlier run) before being caught.

## Every small/mid local Ollama model failed the full seven-level hierarchical_bwm task

**Found:** after fixing max_tokens and the ratio-vs-score prompt warning (see the entry above),
re-ran the survey and every completed Ollama-backed agent still showed zero_accepted. Checked
each one's raw completion / rejection log directly:

- `gemma4:26b` (compliance-officer): degenerated into an infinite repetition loop
  (`{"L1": {"L1": {"L1": {...` nested hundreds of levels deep) on every one of 15 attempts,
  hitting max_tokens on pure repetition, not real content. A model-capability failure, not a
  prompt-clarity or token-budget one.
- `qwen2.5:14b` (bim-coordinator): still rated Best-to-itself as 9 on L1 in 12/15 attempts even
  with the explicit "never 9" warning now in the prompt (confirmed present in the running
  container's actual file). An instruction-following limit at this model size for this specific
  task, not a missing instruction.
- `deepseek-r1:14b` (blockchain-engineer): consistently malformed JSON (missing delimiters,
  unterminated objects) despite the larger token budget.
- `phi4:14b` (data-engineer): a mix of missing ratings for several criteria and non-integer
  decimal ratings (e.g. `others_to_worst[V]=1.8`) instead of the required 1-9 integers.

**Root cause:** the seven-level bundled response `hierarchical_bwm` asks for in one call is
simply too long and structurally demanding a generation task for these 7B-26B local models,
independent of the specific fixes already applied. This is a capability ceiling, not a further
prompt-wording gap.

**Fix:** moved every local-model role in `bsi-hawc-bwm` (BIM Coordinator, Blockchain/DLT
Engineer, Compliance Officer, Data Engineer, Construction Project Manager, Structural Engineer;
both their base and RAG variants) to `qwen2.5:32b`, the only meaningfully larger model already
pulled on the veritas server. Agent identity (DID, seed derivation) is keyed to `agent_id` and
survey id, never model name, so this is a pure model swap with no identity drift. If
`qwen2.5:32b` also proves unreliable at this task, the next escalation is splitting
`hierarchical_bwm` into one call per level (matching the flat `bwm` instrument's
proven-reliable single-level shape) rather than trying still-larger models indefinitely.

## hierarchical_bwm agents had every sample rejected: max_tokens left over from the old flat-BWM survey

**Found:** running the newly-converted bsi-hawc-bwm survey (see the hierarchical BWM changelog
entries), every Ollama-backed agent showed `zero_accepted` in `/analytics`, several with
malformed-JSON rejection reasons ("Expecting ',' delimiter", "No JSON object found in
response"). Checked one agent's raw completion log directly: `"finish_reason": "length"`, with
the response cut off mid-way through the very first level's `reasoning` field.

**Root cause:** every agent card in this survey still had `model.max_tokens: 1024`, sized for
the old flat `bwm` instrument's single-level response (one best/worst pick plus up to six
1-9 ratings each way, comfortably under 1024 tokens). `hierarchical_bwm` asks for the same
shape seven times in one response (L1 through L3e) plus a reasoning sentence per level; the
real response is several times longer than what these agents were ever configured to produce,
so Ollama's `num_predict` (which `max_tokens` maps to directly) cut every response off before
the JSON object closed.

**Fix:** raised `model.max_tokens` to 6144 across every agent in this survey. Also relevant but
not the primary cause: `deepseek-r1:14b` is a reasoning model whose visible completion can
include a chain-of-thought preamble before its final JSON, which eats further into a small
token budget; the more generous ceiling covers this too. Re-run and re-check `/analytics`
after any future instrument change that meaningfully lengthens the expected response shape,
rather than assuming an existing per-agent `max_tokens` value still fits.


## CI/CD workflow YAML was invalid, blocking every run since it was added

**Found:** GitHub Actions showed "Invalid workflow file: .github/workflows/ci-cd.yml#L1 -
You have an error in your yaml syntax" on every push since the workflow was created, so it
never actually ran validate/test/deploy despite existing in the repo.

**Root cause:** line 1 was `name: CI/CD: Symphysis`, an unquoted scalar value containing its
own `: ` (colon-space). YAML parses `key: value`, and a colon-space inside an unquoted value
is itself read as the start of another mapping, which is a parse error one level in. Confirmed
with `yaml.safe_load()` locally: `mapping values are not allowed here, line 1, column 12`.

**Fix:** quote the value: `name: "CI/CD: Symphysis"`. Verified the whole file parses and the
three expected jobs (`validate`, `test`, `deploy`) are present.


## Bayesian BWM concentration hyperprior was too informative

**Found:** verifying `bsi-survey-app`'s Bayesian BWM solver line-by-line
against the original author's (Majid Mohammadi) reference JAGS
implementation (`github.com/Majeed7/BayesianBWM`) before adopting it as this
app's solver.

**Root cause:** the reference model's concentration hyperprior is a
diffuse, near scale-free `Gamma(0.01, 0.01)` (mean approximately 1). The
ported implementation used `Gamma(1, 0.01)` (mean 100), which is
materially more informative and biases the posterior toward artificially
narrow credible intervals, i.e. toward looking more confident about expert
agreement than the data supports.

**Fix:** `solvers/bwm_bayesian.py` uses `Gamma(0.01, 0.01)`, matching the
reference model. Verified with a real PyMC/NUTS run: credible intervals are
non-degenerate after the fix.

## Ollama request timeout too short for a multi-model roster

**Found:** live end-to-end test on the veritas server running the 6-model
Ollama roster (Qwen, Gemma, Llama, Mistral, DeepSeek, Phi); hit
`ReadTimeout` at 300s.

**Root cause:** switching between several distinct models in one survey
makes Ollama cold-load each one from disk on its first request, and a
reasoning model (`deepseek-r1`) can spend a long time on chain-of-thought
before its final answer. `requests.post(..., timeout=300)` was hardcoded.

**Fix:** `providers/ollama_provider.py` defaults to 900s, configurable via
`OLLAMA_TIMEOUT_SECONDS`.

## A single uncredentialed or misconfigured agent crashed the whole survey

**Found:** while adding the Claude/manual "independent reviewer" tier;
running the full roster without `ANTHROPIC_API_KEY` set anywhere crashed
`run_survey` entirely at the first Claude agent.

**Root cause:** `orchestrator.py`'s per-agent loop had no error handling
around `Agent(...)`/`agent.run(...)`; any `ProviderError` (missing API key),
`PermissionError_`, or `AgentCardError` propagated up and killed the
process, discarding whatever other agents had already succeeded.

**Fix:** those three exception types are now caught per-agent, logged as a
"skipped" notice (distinct from a pending manual response, which is
expected and self-resolves), and the run continues with whichever agents
did work. Regression tests in `tests/test_orchestrator.py`.

## Two Ollama model families misread the BWM self-comparison convention

**Found:** the same 6-model roster test; `llama3.1:8b` and `gemma4:26b`
returned 0/5 accepted samples each despite the prompt already stating
"including Best itself, which must be 1."

**Root cause:** both models rated Best-to-itself as 9, i.e. read the 1-9
scale as an absolute importance score ("Best is the most important, so
rate it 9") rather than a ratio ("Best is exactly one time as important as
itself"). Not a solver or guardrail bug: the guardrails correctly rejected
every one of these malformed responses and never fabricated a fallback;
this was a prompt-clarity gap.

**Fix:** `instruments/bwm.py`'s default task template adds an explicit
ratio-vs-score explanation and a worked example using placeholder criteria
(X/Y/Z, chosen to not collide with real dimension codes such as "C" for
Criticality).

## Manual provider's index inference skipped a just-answered sample (two bugs, same root cause)

**Found (first time):** writing `tests/test_manual_provider.py`.

**Root cause:** `_next_index` inferred "which sample is this" purely from
which `prompt_NN.md`/`response_NN.txt` files already existed on disk. Two
sequential `complete()` calls for the same agent within one process (as
`run_with_guardrails` makes for `repeats > 1`) could not distinguish
"return the answer I was just given" from "move on to the next question"
once both files existed for the current index, so it silently skipped past
a freshly-answered sample instead of returning it.

**First fix (incomplete):** replaced file-state inference with an explicit
per-directory module-level call counter, so N sequential calls in one
process visit index 0, 1, 2, ... in order regardless of what's already on
disk.

**Found (second time):** live end-to-end test of the web UI. A CLI
invocation is a fresh process every time, so a counter that must reset
exactly once per `agent.run()` call happens to reset for free. The web
backend is a long-lived process: clicking "Run survey" a second time (after
pasting a manual response) reuses the same process, so the counter had
already advanced past index 0 from the first click and never revisited it,
reporting "still waiting on sample 1" forever even after sample 0's answer
was pasted and consumed.

**Second fix (correct):** removed the module-level counter entirely.
`guardrails.run_with_guardrails` already knows which sample index it is
asking for on each loop iteration; it now passes `sample_idx` explicitly to
the provider (only for providers that opted in via `extra_call_kwargs`,
currently just `manual`), so the provider needs no state of its own at all.
No assumption about process lifetime to violate.

## Chart rendering crashed on a negative error-bar value

**Found:** `pytest` failure in `test_orchestrator.py` after a fresh
`pip install` pulled a newer matplotlib than had been used before (which
tightened its `yerr` validation), then reproduced live against real data:
a single-agent `mistral:7b` run against the veritas server's Ollama
produced `agg_ci_lower[0] = 0.5289173888573906` fractionally *above*
`agg_mean[0] = 0.5289173888573904`.

**Root cause:** `render_charts` (`reporting.py`) computed each error-bar
half as `mean - ci_lower` / `ci_upper - mean` with no floor. With very few
effective samples (a one-agent panel, or any criterion whose bootstrap
draws collapse to a single value, see `solvers/bwm_bayesian.solve_bootstrap`
with `K=1`), the mean and the 2.5th/97.5th percentiles are computed from
the same identical values by two different floating-point code paths
(`np.mean` vs `np.percentile`) and can disagree by a few ULPs, landing the
"lower" bound a sliver above the mean. matplotlib rejects any negative
`yerr` outright rather than clamping it, so this crashed chart generation
after `report.md` and `combined_results.json` had already been written,
so a run with perfectly valid results still surfaced as a hard failure.

**Fix:** `reporting.py` clips each error-bar half to `max(0.0, ...)` before
passing it to `ax.bar`. Verified: the exact production values above render
without error, and the full test suite (41 passed, 1 skipped) is green.

## Every RAG-enabled agent was silently skipped: corpus root never matched its own scope

**Found:** live end-to-end run on the veritas server (2026-08-03), a fresh
17-agent panel built for the TrustRouter survey uploaded from the real
LimeSurvey 185662 export. All six base-Ollama agents produced samples in
order; every RAG-enabled sibling (`*-rag-ollama`) was silently absent, with
no error printed and no `conversation.jsonl` ever written for it, jumping
straight to the next agent in the roster.

**Root cause:** `Agent.__init__` (`agent.py`) calls
`check_data_scope(card.rag.corpus_path, card.permissions)` with the RAG
corpus *root* path (e.g. `surveys/<id>/rag_corpora/bim-coordinator`, no
trailing slash) before ever reading a file inside it. Every shipped example
card, the web UI's `create_agent` default, and the README's own sample
Agent Card grant that corpus via a `<root>/**` scope. `fnmatch(path, scope)`
requires a literal `/` after `<root>` to satisfy a `/**` suffix, so the bare
root path, which has no trailing slash, never matched its own scope.
`check_data_scope` therefore raised `PermissionError_` for every single
RAG-enabled agent ever created via the documented pattern, which
`orchestrator.py`'s per-agent exception handling correctly (per its own
design) logs as "skipped" and continues past, so the failure was silent
by design, not a crash, and easy to miss without checking each agent's
runtime folder individually. The existing unit tests for
`check_data_scope` never caught this because they only ever passed a *file
path inside* the corpus (`.../bim-coordinator/SOURCES.md`), never the bare
corpus root that `agent.py` actually passes.

**Fix:** `permissions.py`'s `check_data_scope` now also treats a scope
ending in `/**` as covering its own base directory (the literal string with
`/**` stripped), not just paths under it. Two new regression tests added to
`tests/test_permissions.py` (`test_check_data_scope_allows_the_corpus_root_itself`,
`test_check_data_scope_rejects_a_different_roots_bare_path`). Full suite:
46 passed. Verified live: re-running the same 17-agent panel after the fix
produced real, non-empty `conversation.jsonl`/`samples/` output for the
RAG-enabled agents that had previously been silently skipped.

## .gitignore's runtime-exclusion list was missing card.json

**Found:** staging the live-run survey's files for commit; every agent's
runtime folder brought in a duplicate `card.json` (storage.init_agent's
"copy of the card actually used for this run") even though the source
config at `agents/<id>.json` was already tracked.

**Root cause:** the .gitignore comment states the intent plainly ("keep the
example survey's configs tracked but not the per-agent runtime folders it
produces"), and lists 7 of the 8 runtime files storage.py writes, but
`card.json` was missing from the list.

**Fix:** added `surveys/*/agents/*/card.json` to .gitignore.

## Every agent in the live 7-level TrustRouter run was zero_accepted

**Found:** while the `bsi-hawc-bwm` survey (qwen2.5:14b, 15 samples per
agent) was running, every agent that finished had `accepted_count: 0` out
of 15 attempts, `finish_reason: "stop"` on every completion (not
truncation, `eval_count` 626-807 tokens, well under any configured
token limit). The validator's `errors` list showed two distinct, repeated
failure modes across every rejected sample:

1. `"Level 'L2': best_to_others missing ratings for ['IC', 'L', 'V']"`:
   for a 6-criterion level (Q, PT, V, IC, L, C), the model's JSON
   consistently included only 3 of the 6 keys, always dropping a
   contiguous run from the middle of the list (V, IC, L), never the
   first or last criterion named in the prompt.
2. `"Level 'L1': best_to_others[best] must be 1, got 9"`: the model
   rated its chosen best criterion as 9 against itself (and the worst
   criterion as 9 in `others_to_worst`), i.e. it applied an "importance
   score" reading (big number = important) to both dictionaries instead
   of the ratio-to-self=1 convention, despite the intro's explicit
   worked example.

**Root cause:** `HierarchicalBWMInstrument.build_messages`
(`instruments/hierarchical_bwm.py`) asks for all 7 levels (up to 24
criteria total) in a single completion, and the final JSON-shape schema
shown to the model truncated each level's example to its first 2 codes
plus `", ..."` (`codes[:2]`), never spelling out the complete key set a
level actually needs. A 14B local model given a long, abstract
per-level instruction ("rate every criterion j") but a concrete schema
example showing only 2 keys and an ellipsis appears to pattern-match on
the concrete example over the abstract instruction, and drops criteria
it has less "attention budget" left for by the time it reaches the
middle of a longer level's list.

**Fix (part 1, schema truncation):** `build_messages` now emits the full,
untruncated key list for every level in the JSON-shape schema
(`full_pair`, replacing `example_pair`'s `codes[:2]` truncation), and the
instruction immediately preceding the schema now states explicitly that
a level with N criteria needs N keys in both `best_to_others` and
`others_to_worst`. Verified live on the re-run `bsi-hawc-bwm` survey:
this eliminated every "missing ratings for [...]" error across all 15
fresh samples for `bim-coordinator-base-ollama`; 100% of its remaining
rejections were the self-rating error below.

**Fix (part 2, self-rating as 9, decided by Dan rather than assumed):**
inspecting a full rejected sample showed the self-rating error was not
an isolated typo: the model was consistently applying one 1-9
"importance score" convention to the whole `best_to_others` vector and
its mirror "unimportance score" to `others_to_worst`, e.g. L2 sample
`best_to_others = {"Q": 5, "PT": 4, "V": 6, "IC": 9, "L": 8, "C": 3}`
with best="IC" (correct convention would need `IC: 1`, not `9`) and
`others_to_worst = {..., "IC": 1, ..., "C": 9}` with worst="C" (needs
`C: 1`, not `9`, and the whole vector inverted). Coercing only the
self-key to 1 in code would have satisfied the validator while leaving
every other entry built on the wrong convention, silently accepting
data that looks schema-clean but is semantically backwards, so this was
raised to Dan as a methodology decision (repair loop vs. per-level
decomposition vs. dropping the model vs. hand-correcting only the
self-key) rather than picked unilaterally: 100% of finished agents on
that run were `zero_accepted`, so any of the code-only options risked
either silent data corruption or a scientifically unjustified exclusion
without an actual capability test. Dan chose the repair loop.
`guardrails.run_with_guardrails`'s retry-on-malformed loop previously
resent the exact same `messages` (and the exact same seed, since seed
is `seed + sample_idx`, constant across attempts) on every retry, which
reliably reproduced the identical wrong answer, as confirmed live: the
three attempts logged for one rejected sample before this fix had
byte-identical `raw_text`. It now appends the model's own malformed
reply plus the exact validator errors as an assistant/user turn pair
and asks for a corrected JSON object fixing only those problems, before
the next attempt, capped at the existing `max_retries_on_malformed`
budget (no new config surface). `ManualProvider.complete` gained an
`attempt` parameter so a repair retry writes/reads
`prompt_NN_r1.md`/`response_NN_r1.txt` instead of colliding with
attempt 0's already-rejected `prompt_NN.md`/`response_NN.txt`. New
regression tests: `tests/test_guardrails_repair.py` (repair turn
content, no repair turn on the final allowed attempt, denylist
rejections stay a fresh resample not a repair turn) and one new case in
`tests/test_manual_provider.py`. Full suite: 169 passed.

## Reject-and-repair still produced `accepted_count: 0` for every agent: the validator hid every error but the first

**Found:** the reject-and-repair fix above was deployed to the veritas server
and the `bsi-hawc-bwm` survey (7-level hierarchical TrustRouter, qwen2.5:14b)
was re-run live. Every one of its four completed agents still finished
`accepted_count: 0` out of 15 samples. Reading `conversation.jsonl` for
`bim-coordinator-base-ollama` sample by sample: attempt 0 was rejected for
`"Level 'L1': best_to_others[best] must be 1, got 9"`; the repair turn fixed
exactly that field; attempt 1 was rejected for `"Level 'L1':
others_to_worst[worst] must be 1, got 9"` (the *other* self-rating field in
the *same* level, never mentioned in attempt 0's single-error message);
attempt 2 (the last allowed attempt for that sample) surfaced a brand-new
`"Level 'L2': best_to_others[best] must be 1, got 9"` and the sample was
exhausted. Every one of the 15 samples showed the same shape: one new error
discovered per attempt, never more than one at a time, regardless of how
many levels actually had the mistake.

**Root cause:** `HierarchicalBWMInstrument.parse` (`instruments/hierarchical_bwm.py`)
accumulates every level's problems into one shared `errors` list across the
whole multi-level response, but two checks per level (`best_to_others[best]
must be 1`, `others_to_worst[worst] must be 1`) were gated on `if not
errors:` meaning "the *entire response's* errors list is still empty," not
"this level's own checks haven't failed yet." The very first error found
anywhere (L1's `best_to_others`) made `errors` non-empty for the rest of the
parse call, so every later level's self-rating checks, and even that same
level's own second self-rating check, were silently skipped rather than
evaluated and reported. Against a 14B local model that applies one
systematic misconvention (self-comparison rated 9, an "importance score"
reading, instead of the correct ratio-to-self of 1) identically across every
level, this meant at most one of the model's N identical mistakes was ever
named to it, so the repair loop could only ever whack one mole per retry.
With 7 levels and a `max_retries_on_malformed` budget of 2 (3 attempts per
sample), the response never converged within budget: fixing the reported
error just uncovered the next one, one level at a time, and every sample
exhausted its retries with several unreported errors still present.

**Fix:** each level now accumulates into its own local `level_errors` list,
only merged into the shared `errors` list at the end of that level's
iteration; the two self-rating gates now check `if not level_errors:`
(this level's own problems so far), not the shared list. A single parse
call now reports every level's self-rating mistake at once, so one repair
turn (already prompted to "fix only these specific problems," plural) can
in principle fix all of them together instead of needing one repair round
per level. New regression test:
`tests/test_hierarchical_bwm_instrument.py::test_parse_reports_a_self_rating_error_in_every_level_that_has_one`,
which plants the same self-rating mistake in two different levels and
asserts both are reported from one `parse()` call (fails against the
pre-fix code, since the second level's identical mistake was silently
dropped). Full suite: 170 passed. Not yet re-verified against a fresh live
run against qwen2.5:14b (a real re-run of `bsi-hawc-bwm` is the next step
to confirm this actually converges the whole panel to `accepted_count > 0`,
not just that the parser now reports correctly in isolation).
