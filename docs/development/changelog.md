# Changelog

All notable changes to Symphysis (formerly SAGE, formerly agentic-survey-tool). Bug fixes and their root causes
are tracked separately in `diagnostics.md`.


## 2026-12-28: Published Agent Identities (did:web)

- `symphysis publish-did` writes an agent's public key into `site/agents/<id>/did.json` and names the `did:web` in its signed
  card. `symphysis verify` looks it up online and fails if the key differs; `--offline` skips the lookup.
- `.github/workflows/pages.yml` serves `site/`, and only that folder, on GitHub Pages, once Pages is
  switched on in the repository settings. One test agent is ready in it.
- Refused: a key made from a published seed, a name that belongs to another agent's key, an agent that already has answers.
- Cards without a `did:web` are written exactly as before.


## 2026-12-28: Questionnaires, Expert Runtime, Signed Identities, New Web Interface

Findings, live runs and sources in `docs/planning/upgrade-review-2026-12-28.md`.

- **Questionnaires.** New instrument `questionnaire`: single, multi, scale, matrix, rank, number and text questions with
  sections and conditions. Report, filled questionnaire and `responses.csv`. Options reversed in every second repeat.
- **Survey documents.** `symphysis import` and the web upload read PDF, Word, Markdown, text and LimeSurvey `.lss`. Optional
  reading by a model, which can only mark text found in the document. Replaces `web/backend/parsing/`; the answer of
  `POST /api/surveys/parse` changed shape.
- **Expert runtime** (`runtime_backend: "expert"`, default for new agents in the web UI): own view first, evidence, answer,
  correction, separate review. Tool calling for Ollama, OpenAI-compatible providers and Anthropic.
- **Limits enforced:** time, tokens, cost, websites, agreement threshold. Default `max_tokens` raised to 4096.
- **Speed and recovery:** one queue per provider (`concurrency` in `config/defaults.yaml`), `run --resume`, stop button,
  search index built once per knowledge folder.
- **Identity:** random keys in a key store, signed cards, signed answers, `symphysis verify`, `sign`, `rotate-key`. Older
  seed-based cards still load. A signed card that was edited by hand is refused until it is signed again.
- **Web interface rebuilt** after `DESIGN.md`: Questions, Panel, Knowledge, Run and Results per survey, question editor,
  live activity, stop and continue, results per question, identity view, addresses that survive a reload, fonts served by
  the app, confirmation in place of browser dialogs.
- **Prompts** written for each question type and task, with a version in every questionnaire result. Older cards keep their
  prompt.


## 2026-12-12: CI/CD Deploy Sign-In and Node 24 Actions

- Deploy job signs in to Tailscale by the first configured route: OIDC trust credential (repository variables
  `TS_OIDC_CLIENT_ID`, `TS_OIDC_AUDIENCE`, no secret), OAuth client (secrets `TS_OAUTH_CLIENT_ID`, `TS_OAUTH_SECRET`),
  then the old `TAILSCALE_AUTHKEY` with a warning that it expires. Tags from `TS_TAGS` (default `tag:ci`).
- Actions on Node 24: `actions/checkout@v5`, `actions/setup-python@v6`, `actions/upload-artifact@v6`,
  `actions/download-artifact@v7` (ci-cd and publish workflows).
- Backend container started with `--restart unless-stopped`. Root causes in `diagnostics.md`.


## 2026-12-02 (unreleased): Changes for the TrustRouter Agent Panel of December 2026

- Ollama provider: engine fingerprint per call (server version, model digest, size, quantisation, parameter size) under
  `raw["_engine"]`; card `model.options` (for example `num_ctx`) and `model.think` passed through; request options logged.
- Guardrails: one typed outcome per sample (`success`, `model_failure`, `harness_error`) in `GuardedRun.sample_outcomes`;
  a provider error or an empty answer with `done_reason=length` is a harness error and is not retried with the same
  budget; repair turns unchanged.
- BWM instrument: answer object found after removing `<think>` blocks and code fences, robust to braces in prose
  (`extract_answer_object`); optional `require_bwm_consistency` (best-to-worst rating equal in both vectors and largest
  in each); criterion descriptions now reach the flat prompt.
- Logger: a rerun removes stale `sample_*` files; `result.json` adds `sample_outcomes`, per-sample consistency ratio
  and weights, token counts, reasoning length and the fingerprint.
- New instrument `bwm_delphi` (Delphi feedback round) and card field `qa_precheck` (default true).
- Scripts `build_trustrouter_agent_panel_dec2026.py` and `run_trustrouter_agent_panel_dec2026.py`; survey folders under
  `surveys/tr-agent-panel-dec2026/`.

## 2026-09-30 (release v0.1.1)

- Version 0.1.0 to 0.1.1 (`pyproject.toml`, `src/symphysis/__init__.py`, `web/backend/main.py`).
  Bundles the previously uncommitted work of 2026-09-03 to 2026-09-06 (pipeline stages
  `setup_review`/`response_review` as child spawns, Gemini seed and reasoning-effort fixes,
  reporting and orchestrator changes, the result-provenance and watermarking plan, the TrustRouter
  full-panel survey configs and relay-chain scripts) with the §9 plan below. Full test suite:
  342 passed.
- §9 of the governance-layer plan: the lm-evaluation-harness / HELM statement is now backed by
  their READMEs and repository trees (single-request task types; no tool-use or agent adapter;
  HELM in maintenance mode since 2026-06-01); the Claude thinking cap is described as a default
  of 2000, not a fixed value.

## 2026-09-30 (plan only: reasoning traces and experiment test bench)

- Added §9 "Reasoning traces and experiment test bench" to
  `docs/architecture/governance-layer-and-runtime-backends-plan.md` (no code). It records what each
  provider actually exposes of model reasoning (Ollama `think`/`thinking`, Claude thinking blocks,
  OpenAI and Gemini summaries only, vLLM `reasoning`), how to trace non-reasoning models (stated
  rationale, ReAct steps, tool and retrieval steps, log-probabilities), the faithfulness caveat from
  four papers, one JSONL event record per step named after the OpenTelemetry GenAI semantic
  conventions, the gap between Symphysis today and a general condition x model x dataset x seed
  test bench, and a six-step roadmap (reasoning/usage capture and run manifest, generic task
  instrument, matrix runner with statistics lifted from CogTwins `svc-vkg/experiment/`, conditions
  as tool plugins, OTel export, faithfulness probes).
- Code gaps confirmed while writing it: `ollama_provider.py` never sets `think`; the
  OpenAI-compatible provider captures no reasoning; no provider records token usage; no
  OpenTelemetry export exists.
- Pointer added to `docs/planning/enhancement-opportunities-symphysis-ai-research-survey-engine-aug2026.md`.

## 2026-09-06 (plan only: result provenance and LLM watermarking)

- Added `docs/architecture/provenance-and-watermarking-plan.md`: a plan (no code yet) for two
  related goals Dan asked for: LLM output watermarking, so a claimed AI-panel response cannot be
  faked, and a verification mechanism so anyone can check that a survey's results genuinely came
  from this tool and were not altered afterward. Split into two layers with very different
  feasibility: Layer 1 (generation-time attestation signing, reusing the existing
  `identity/credentials.py` Verifiable Credential machinery unchanged) is buildable now and
  extends `integrity.py`'s existing tamper-evidence guarantee down to the moment of generation,
  not just the moment a run finishes; Layer 2 (real statistical text watermarking, e.g. a
  green-list/red-list token-biasing scheme) is a genuine, provider-dependent research and
  engineering investment (for local models it requires bypassing Ollama for direct logit-level
  control; for hosted providers it depends entirely on whether that provider itself exposes a
  public watermark/detector API), explicitly not started until a scoping research spike reports
  back. States its own threat model plainly, including what neither layer can defend against
  (an operator who controls the entire pipeline and its signing keys at generation time).
- README's "Status / what's deferred" and "Documentation" sections updated to point at the new
  plan doc; also corrected a stale README line describing the governance-layer plan as "not yet
  implemented" when Phases 0-4 and 6 have in fact landed and Phase 5 is deliberately deferred
  (see that plan doc's own Status line).

## 2026-09-06 (pipeline stages: setup-review and response-review as real child spawns)

- Added `spawning/pipeline.py`: config-driven pipeline stages that run alongside a survey's
  panel, distinct from the agents that answer the instrument. `survey.yaml`'s new optional
  `pipeline:` key names which stages are enabled and which Agent Card drives each; an absent key
  (every survey.yaml written before this feature existed) is an exact behavior match to today.
  First two stages: `setup_review` (judgment-level review of the survey's own configuration,
  layered on top of `survey_checks.py::fix_survey()`'s existing deterministic checks, before the
  panel runs) and `response_review` (second-pass critique of the panel's own already-accepted
  responses, after it runs). Both propose findings as text; neither edits a survey's files or an
  accepted sample, matching this repo's "AI has no authority to decide intent" rule.
- Each stage is a genuine, capability-attenuated child spawn
  (`spawning/spawn.py::mint_child`/`declare_child`) of a deterministic per-survey
  `pipeline-orchestrator` identity, not a special-cased root spawn: this is the first real
  exerciser of the child-spawn primitives the governance-layer plan (Phase 1) built and tested
  but never called outside its own test file, and produces a genuine two-level lineage tree
  visible in the existing Lineage UI tab.
- New meta-instruments `instruments/setup_review.py` and `instruments/response_review.py`
  (satisfying the same `Instrument` protocol as `bwm`/`ahp`/`hierarchical_bwm`, so they reuse
  `Agent.run()`'s guardrails/storage/trace machinery for free rather than needing a parallel
  execution path); a new report section (`reporting.py::render_pipeline_findings_section`).
  `orchestrator.py::run_survey()` runs `setup_review` before the panel loop and
  `response_review` after it; a stage's own failure (bad card, uncredentialed provider, no
  schema-valid response) is reported, never fatal to the survey it was meant to review.
- Design note, not a code change: OpenManus's own generic `PlanningFlow`/`FlowFactory`
  (`vendor/openmanus/app/flow/planning.py`) was deliberately NOT used for this: the governance
  plan's own binding principle ("domain logic never leaves Symphysis's own code") already ruled
  that out, and Phase 3's own implementation note documents why a bespoke flow
  (`SurveyPanelFlow`) was built instead of the generic one for the same reason. This work is
  Phase 3 task 19 ("agent proposal/reuse inside the flow"), generalized from one instrument's
  levels to survey-meta stages, built as native Symphysis Python rather than inside OpenManus's
  subprocess.

## 2026-08-03 (architecture diagram refresh: preflight lane, SearXNG/Crawl4AI, palette fix)

- `current-system-architecture.drawio` regenerated (via a small Python generator script,
  following the drawio-diagram-handling skill's guidance to build large/edited diagrams
  programmatically rather than hand-editing XML): a new "Preflight (once per survey run, before
  any agent is spawned)" lane added at the top, its own green fill/stroke/text triplet
  distinguishing it as a genuinely new, shipped feature rather than reusing the neutral box
  style; the Grounding lane's "Web Search (Tavily, if granted)" box relabeled to "(self-hosted
  SearXNG + Crawl4AI, if granted)"; every arrow's color restored to the app's real brand amber
  (`--amber`, `#ff9d3f`) after the draw.io desktop app had silently regressed it to plain black
  on a prior open-and-resave. Colors throughout now come from `web/frontend/src/index.css`'s
  actual brand tokens (`--bg-panel`, `--border-bright`, `--text`, `--amber`, `--green`) rather
  than a generic Catppuccin-style palette that never matched the product's real dark theme,
  applying the same "deliberate, matched fill/stroke/text triplet per semantic role" principle
  documented in `ec-council/2-netops-demystified/slides/scripts/make_diagrams.py`, adapted to
  colors that actually belong to this project rather than copying that script's light-mode
  values wholesale. Found and fixed a real double-HTML-escaping bug while building the generator
  (`&lt;br&gt;` line breaks were rendering as literal visible text, not real line breaks, until
  escaped exactly once, not twice, per the drawio skill's own documented escaping rule);
  caught only by actually exporting to PNG and looking at it, not by reasoning about the XML.
- `target-pipeline-vision.drawio`: the same draw.io-desktop-resave had regressed its lane-to-lane
  arrow color from `#89b4fa` to black too, with no other real content change (confirmed via a
  byte-for-byte diff against the last committed version); reverted to the clean committed state
  rather than a full rebuild, since the four-layer pipeline vision's implementation-status labels
  (green/amber/dashed-red) didn't change today.
- `architecture-overview.md` updated: current-system-architecture is now seven stages, not six
  (Preflight added), and its description now mentions the SearXNG/Crawl4AI web-search backend.
- New `.gitignore` entry for `.$*.drawio.bkp` (the draw.io desktop app's own lock/backup files
  for an open diagram, not source content).
- Both diagrams' PNG exports verified by actually rendering (`drawio --export --format png`) and
  visually inspecting the result, not just validating the XML.


## 2026-08-03 (documentation pass: README, getting-started, CI/CD secrets accuracy)

- README: added item 14 to "What it does" (the preflight check), added `preflight.py` and
  `survey_checks.py` to the core-package file table, updated the repository-structure tree
  (`infrastructure/searxng/`, `pyproject.toml`, `scripts/verify_clean_install.py`,
  docker-compose's new services), and fixed two pre-existing inaccuracies found while doing this
  pass: the manual-deploy example used the container name `agentic-survey-backend` where the
  actual CI/CD workflow uses `sage-backend`, and the CI/CD secrets list named a
  `SYMPHYSIS_SERVER_HOST` secret the workflow never actually reads. Also documents (from this
  session's own CI/CD debugging) that `SYMPHYSIS_SSH_HOST` must be the server's real
  internet-routable address, not a Tailscale-only IP, since a GitHub-hosted runner isn't on the
  tailnet.
- `docs/getting-started.md`: Walkthrough 1 now shows the `symphysis` CLI (`new`/`add-agent`/
  `fix-survey`) as the fast path, ahead of the pre-existing hand-authored-JSON walkthrough (kept,
  since it still teaches the actual on-disk format); fixed a stale `"runtime": "agentic-survey-tool"`
  in its example Agent Card JSON to `"symphysis"`, and a stale "there is no scaffolding CLI yet"
  claim. Walkthrough 2 now mentions the preflight check running before Ollama is actually called.
  Every CLI command shown was re-run end to end to confirm it produces exactly what the doc claims.


## 2026-08-03 (LLM/provider preflight check: CLI and web UI)

- New `symphysis/preflight.py`: checks whether a survey's actual providers are reachable right
  now (Ollama: `GET /api/tags`, ok only if at least one model is pulled; hosted providers:
  the relevant API key env var is set; `manual`: always ok, no automated endpoint to check).
  Single source of truth reused by both the CLI and the web backend, so "is this provider ready"
  is answered identically everywhere rather than duplicated.
- `symphysis run` now checks every distinct provider its agents use as the FIRST thing it does,
  before spawning any agent, printed as `Checking LLM provider availability...` followed by a
  `[ok]`/`[FAIL]` line per provider. Aborts (non-zero exit) before running anything if any
  provider fails, so a dead Ollama or an unset API key surfaces immediately rather than after
  however long RAG indexing/QA prechecks/sampling would otherwise take. `--ignore-preflight-failures`
  runs anyway (agents on a failing provider are still individually skipped, as always).
- New `GET /api/surveys/{id}/preflight`, and a status panel on the survey page (above the
  Agents/Knowledge/Results/Analytics tabs, next to the Run button) showing the same check:
  green "every provider reachable" or a red breakdown of which provider is failing and why, with
  a manual Recheck button. Verified visually in a real browser (both the all-ok and a real
  failing-Ollama state, using the actual Ollama instance on this development machine, which has
  no models pulled).
- `routers/settings.py`'s existing `/llm/test` "test connection" endpoint deliberately keeps its
  own, looser semantics (reachable-but-zero-models still counts as reachable, since that's a
  normal state when testing a candidate endpoint before saving it) rather than being unified with
  the stricter preflight check, which requires at least one pulled model since a survey genuinely
  cannot run against zero.
- New `tests/test_preflight.py` (10 cases), `tests/test_web_preflight.py` (4 cases), plus new CLI
  cases in `tests/test_cli.py` covering the abort/`--ignore-preflight-failures`/first-output
  behavior.


## 2026-08-03 (rename the Python package from agentic_survey to symphysis)

- `src/agentic_survey/` renamed to `src/symphysis/` (`git mv`, preserving history), and every
  `from agentic_survey import ...` / `import agentic_survey` / `resources.files("agentic_survey")`
  reference across `src/`, `web/backend/`, `tests/`, `scripts/`, `pyproject.toml`,
  `infrastructure/docker/Dockerfile`, `config/defaults.yaml`, `infrastructure/searxng/settings.yml`,
  `README.md`, `docs/getting-started.md`, and `.env.example` updated to match.
- The prior split (PyPI distribution name `symphysis`, importable module name `agentic_survey`)
  was justified in the packaging plan as "backward compatible with every existing survey folder's
  assumption," but no survey.yaml or Agent Card JSON anywhere actually references the Python
  import name; that justification didn't hold up on inspection, and no other technical reason for
  the split was found. One name, `symphysis`, is now used everywhere: the product, the PyPI
  distribution, the Python import, and the `symphysis` CLI command.
- `pyproject.toml`'s `[project.scripts]` entry, `[tool.setuptools.packages.find]` include pattern,
  and `[tool.setuptools.package-data]` keys all updated to `symphysis`. Verified with a full
  rebuild (`python -m build`) and the same clean-venv, outside-the-repo smoke test as every prior
  packaging change (`scripts/verify_clean_install.py`, plus a manual `import symphysis` and
  `symphysis new/add-agent/fix-survey` run from a fresh install). Full test suite: 196 passed.
- Historical `docs/development/changelog.md` entries before this one, which describe the codebase
  as it genuinely was at the time (using the `agentic_survey` name), are left as written rather
  than retroactively rewritten.


## 2026-08-03 (replace Tavily web_search with self-hosted SearXNG + Crawl4AI)

- `tools/web_search.py` rewritten from a Tavily-backed single API call to a two-stage,
  fully open-source pipeline: SearXNG (`GET /search?format=json`) for discovery, Crawl4AI
  (`POST /crawl`) for extracting each candidate URL's full markdown content, per the
  open-source-by-default rule and since no `TAVILY_API_KEY` was ever configured in any real
  deployment of this app, leaving the tool permanently dead. `search()`/`search_as_dicts()` keep
  their exact same `{title, url, content}` shape, so `agent.py`'s `_web_search_chunks` and every
  instrument prompt needed no change. Still raises `WebSearchError` (not a silent empty list) if
  SearXNG itself is unreachable or misconfigured; a single URL's extraction failing falls back to
  SearXNG's own snippet rather than dropping that result, since a transient single-page failure
  isn't the same failure as the whole service being down.
- New `docker-compose.yml` services (`searxng`, `crawl4ai`, both internal-only, no published
  port), new `infrastructure/searxng/settings.yml` (JSON format and the bot-detection rate
  limiter are both off by default upstream; enabled/disabled respectively for this internal-only
  use case), new `SEARXNG_BASE_URL`/`CRAWL4AI_BASE_URL` env vars (`.env.example`,
  `app_config.web_search_config()`, `config/defaults.yaml`'s new `web_search` section).
- Web UI: the "Web search" Settings section no longer asks for a Tavily API key (there's nothing
  to configure any more); it's now an informational panel pointing at the new env vars and
  compose services. `routers/settings.py`'s `tavily` entry in `API_KEY_ENV_VARS` stays, inert, so
  an already-persisted `TAVILY_API_KEY` in an existing deployment's `llm_settings.json` doesn't
  become an unrecognized key on load.
- New `tests/test_web_search.py` (10 cases covering discovery, extraction, both fallback paths,
  structured vs. plain-string markdown responses, and both failure modes).


## 2026-08-03 (PyPI trusted-publisher release workflow)

- New `.github/workflows/publish.yml`: builds the sdist/wheel, verifies the built wheel installs
  and runs standalone in a clean venv (`scripts/verify_clean_install.py`, plus a `symphysis --help`
  smoke check), then publishes to PyPI via the trusted-publisher OIDC flow (`id-token: write` +
  the `pypi` environment), triggered on `release: types: [published]`, kept separate from
  `ci-cd.yml`'s per-push checks since publishing is a distinct, rarer, higher-stakes event. Not
  yet usable end to end: PyPI's trusted-publisher entry for this repo/workflow/environment still
  needs a one-time setup on pypi.org before the first release is cut.


## 2026-08-03 (real `symphysis` CLI: new, add-agent, fix-survey, report)

- Replaced `cli.py`'s 50-line argparse script (one subcommand, `run`) with a Typer app: `new`
  (scaffold `survey.yaml` + `agents/` for bwm/ahp/hierarchical_bwm), `add-agent` (copy a card from
  the Agent Library via `--from-library`, or create one fresh from role/provider/model flags),
  `run` (unchanged behavior), `report` (regenerate the report/charts by replaying each agent's
  already-accepted `samples/*.json` from disk and re-solving, without calling any provider,
  useful after hand-correcting a malformed sample), and `fix-survey` (static validation via new
  `survey_checks.py`: schema, hierarchical_bwm level-graph integrity, dangling RAG corpus paths,
  unknown role packs, missing prompt templates).
- New `orchestrator.regenerate_report()`, sharing a factored-out `_solve_and_write_report()` with
  `run_survey()` so both the live-run path and the disk-replay path solve/render identically.
- A freshly created agent card (via `add-agent` without `--from-library`) gets its own copy of a
  new bundled default system-prompt template (`_bundled_prompts/expert_panel_system.txt`) written
  as an *absolute* path inside the survey folder, so a generated survey works regardless of the
  process's CWD, unlike the example cards' repo-root-relative convention.
- Verified against a genuinely clean pip install (build the wheel, install into a fresh venv, run
  every subcommand from an arbitrary directory with no repo checkout at all), in addition to new
  `tests/test_cli.py` (CliRunner, 12 cases), `tests/test_regenerate_report.py` (3 cases), and
  `tests/test_survey_checks.py` (6 cases).


## 2026-08-03 (package `agentic_survey` for PyPI as `symphysis`)

- New `pyproject.toml` (PEP 621): core dependencies are only what `agentic_survey` needs
  unconditionally at import time (`pyyaml`, `requests`, `cryptography`, `numpy`, `scipy`, `pymc`,
  `matplotlib`, `typer`); hosted-provider SDKs, the embedding-based RAG backend, and the FastAPI
  web stack move to optional extras (`providers`/`rag`/`web`/`all`), matching how those imports
  are already guarded in code. `[project.scripts]`: `symphysis = agentic_survey.cli:main`.
- New `scripts/verify_clean_install.py`: runs a full BWM survey end to end via a manual-provider
  agent, using only the installed package, from outside this repo entirely. Runs in CI as a new
  `Package` job (`.github/workflows/ci-cd.yml`) on every push, so a packaging regression (missing
  package-data, a dependency only satisfied by this repo's own dev environment) is caught
  immediately rather than only once by hand before a release.
- README's "Packaging" section rewritten from a future-enhancements wishlist to describe what's
  actually implemented now.


## 2026-08-03 (fix: CI/CD lint failures, and the real non-contributing-agent bug)

- Fixed 13 ruff lint errors (ambiguous variable name `l` in `reporting.py`, unused imports across
  several `web/backend/` modules, an f-string without placeholders in `bwm_classical.py`) that had
  been failing the `Validate` job on every push, silently blocking `Test` and `Deploy` from ever
  running.
- Found and fixed the actual root cause of every agent finishing `accepted_count: 0` on a live
  `bsi-hawc-bwm` re-run, even after the reject-and-repair fix (see the entry above this one in
  `diagnostics.md`) had already been deployed: `HierarchicalBWMInstrument.parse` gated its
  self-rating checks on the *shared* errors list across all 7 levels, not the current level's own
  problems, so once any level had an error every later level's identical mistake was silently
  never even checked. See `diagnostics.md` for the full root-cause writeup and the new
  regression test.


## 2026-08-03 (Python packaging + CLI plan)

- New `docs/packaging-plan.md`: a step-by-step plan for making `agentic_survey` a real
  installable PyPI package (`pyproject.toml`, dependency/extras split, versioning) and giving
  `symphysis` a proper CLI entry point beyond its current single `run` subcommand (`new`,
  `add-agent`, `report`), plus a publish-on-tag CI job using PyPI's trusted-publisher OIDC flow.
  A plan to review, not yet implemented. README's "Packaging" section now points to it.


## 2026-08-03 ("?" help tooltips for non-technical users)

- New `HelpTooltip.jsx`: a small clickable "?" icon that pops a plain-language explanation next
  to it, for exactly the fields a non-technical user would otherwise have to guess at.
- Applied to `AgentForm.jsx`'s most jargon-heavy inputs (temperature, max tokens, seed, sampling
  repeats, RAG-augmented, web search, guardrail denylist patterns) and to the results table's
  most jargon-heavy output (the Bayesian weight table's "Mean" and "95% CI" columns).
  Deliberately scoped to the fields most likely to confuse a non-technical reader rather than
  every input across the whole app; the rest of the UI's fields already carry a plain-language
  `mono-dim` description line beneath them (see `role_pack`, `rulefile`, `system_prompt_override`
  for examples of that existing pattern), so a tooltip there would be redundant.


## 2026-08-03 (fix: an in-flight agent was misreported as "skipped")

- `analytics.py`'s `compute_analytics()` now distinguishes an agent that genuinely errored out
  before producing a result (`skipped`) from one that simply hasn't finished yet because the
  survey is still running (new `in_progress` status), via a new `is_running` parameter the
  `/analytics` endpoint now passes from the current run-status. Both looked identical on disk
  before this fix (no `result.json`), which misreported normal in-flight progress as failure
  throughout this session's slower runs. The live progress panel and Analytics tab render
  `in_progress` distinctly (amber) from the red "Skipped" state.


## 2026-08-03 (launch-readiness: LICENSE, CITATION.cff, CONTRIBUTING.md)

- `LICENSE`: the real, unmodified Apache License 2.0 text (copied from a genuine
  GitHub-picker-generated Apache-2.0 LICENSE already in use on another of the author's own
  repos, byte-identical except the filled-in copyright line, rather than reconstructed from
  memory, per the standing instruction to use GitHub's own generator text rather than
  hand-write it).
- `CITATION.cff`: a Citation File Format entry so GitHub renders a "Cite this repository"
  button and gives anyone citing Symphysis in a paper (starting with the TrustRouter/BSI paper
  itself) the exact author, title, and version to use.
- `CONTRIBUTING.md`: how to run the test suite and linter (the exact commands CI runs), the
  documentation-update-in-the-same-change rule, and where to file issues.
- README: links to all three from the top of the file.
- Repository is not yet public; GitHub repo metadata (description, topics, social preview
  image) still needs setting manually via GitHub's own UI, since this session has no working
  GitHub API/CLI credentials to set it programmatically.


## 2026-08-03 (docker/ -> infrastructure/docker/, infrastructure/kubernetes/ reserved)

- `docker/Dockerfile` moved to `infrastructure/docker/Dockerfile`; `infrastructure/kubernetes/`
  added (currently a placeholder, no manifests yet) for a future Kubernetes deployment. Matches
  the convention `project-cogtwins` already uses (`infrastructure/fabric-poc/...`).
  `docker-compose.yml`'s `build.dockerfile` and the README's repository-structure tree and
  "Future enhancements" section updated to match; `docker compose config -q` verified clean.


## 2026-08-03 (getting-started walkthroughs; fixed a domain-hardcoded default prompt)

- New `docs/getting-started.md`: two runnable, verified walkthroughs (a zero-setup
  manual-provider survey with no external accounts needed, the same survey against a real
  local Ollama model), plus the equivalent web UI flow including linking a knowledge base to
  an agent. Both CLI walkthroughs were actually run end to end while writing this, not just
  described.
- Fixed a real bug found while writing the walkthrough with a deliberately non-construction
  example survey: `config/prompts/expert_panel_system.txt`, the shared default every agent
  falls back to unless it names its own template, told every agent in every survey it was
  doing "a construction-industry blockchain suitability framework (the Blockchain Suitability
  Index, BSI)" regardless of the actual survey. Genericized; see diagnostics.md.


## 2026-08-03 (BSI as the first real, tested use case for reusable knowledge bases)

- Created six real, populated knowledge bases via the new API (Blockchain Trust & Attack
  Resistance, Data Quality & Polyglot Persistence, BIM & Digital Building Logbooks, GDPR & Data
  Governance, Structural Health Monitoring & Digital Twins, Construction Project Management &
  MCDM), each seeded with the same real, cited content already written for
  `bsi-hawc-bwm`'s per-role RAG corpora, so this feature has a genuine populated example rather
  than an empty shell the first time anyone opens the Knowledge Bases tab. The survey's own
  corpora are untouched; these are separate, reusable copies under `agents_library/knowledge_bases/`
  future agents (in this or any other survey) can link to directly instead of re-uploading.


## 2026-08-03 (live progress panel while a survey is running)

- SurveyDetailPage now shows a progress panel while a run is in flight: a percentage bar
  ("N of M agents attempted") plus a colored chip per agent (waiting / contributed / zero
  accepted / skipped), polled every 2 seconds alongside the existing run-status poll. Derived
  from the same `/analytics` classification the Analytics tab already computes from what's
  actually on disk (an agent counts as "attempted" once it has moved out of `not_run`); no new
  backend endpoint needed. Previously the only run-in-progress feedback was the sidebar's
  spinner/"Running..." label, with no visibility into which agents had finished or how many
  were left, which mattered in practice on this session's own long qwen2.5:32b runs.


## 2026-08-03 (Swagger/OpenAPI documentation description)

- `web/backend/main.py`'s FastAPI app now has a real `description` (previously blank),
  shown on the auto-generated `/docs` (Swagger UI) and `/redoc` pages, which were already live
  and functional (FastAPI generates them automatically) but undocumented in this README.
  README: new "API documentation" section pointing to `/docs`, `/redoc`, and `/openapi.json`.


## 2026-08-03 (reusable knowledge bases; L1 self-comparison rule restated per level; latent RAG permission gap fixed)

- New `agents_library/knowledge_bases/<kb_id>/`: named, reusable domain-knowledge collections,
  upload once (`.md`/`.txt` as-is, `.pdf`/`.docx` converted to `.md` on upload, matching the
  existing per-survey `knowledge_repo` upload pattern), reuse across any agent by pointing its
  `rag.corpus_path` at the same directory instead of re-uploading the same files into a one-off
  per-agent corpus every time. New `web/backend/routers/knowledge_bases.py`
  (list/create/delete a knowledge base, list/upload/delete its files) and a new "Knowledge
  Bases" tab on the Agent Library page (`KnowledgeBasesTab.jsx`) for managing them without
  touching a JSON file by hand.
- `AgentForm.jsx`'s RAG section now offers a dropdown of existing knowledge bases (selecting
  one sets `corpus_path` to that knowledge base) alongside the existing free-text path field,
  addressing that RAG configuration previously offered only an enabled/disabled checkbox plus a
  path an operator had to already know and had no way to populate through this app.
- Fixed a latent gap in the same form: saving a RAG-enabled agent never added a matching entry
  to `permissions.data_scopes`, so any agent actually created through this form (rather than by
  hand-editing a JSON card, which is how every real agent card in this repo so far was
  authored) would fail at run time with a permission error the moment it tried to read its own
  configured corpus. `handleSave` now derives and appends the needed `<corpus_path>/**` scope
  automatically if the agent's own scopes don't already cover it.
- `instruments/hierarchical_bwm.py`'s per-level task template now restates the
  self-comparison-is-1 rule inline for every level, not just a pointer back to the shared intro
  (see diagnostics.md: even qwen2.5:32b still rated Best-to-itself as 9 specifically on L1 with
  only the intro-level statement).


## 2026-08-03 (survey rulefile rewritten for the real hierarchy; real input documents; reputable-source-only rule)

- `surveys/bsi-hawc-bwm/rulefile.md` was still describing the old flat
  six-dimension survey (wrong glossary scope, a reference to the removed
  weighting/human_responses_path stanza). Rewritten to describe the real
  seven-level hierarchy, list the actual reference material every agent
  in this survey now has access to, and explain the two-stage
  gate-then-score architecture.
- Added two more real documents to this survey's shared knowledge_repo:
  `bsi_expert_questionnaire_v5_real_survey_instrument.md` (the actual BSI
  Expert Questionnaire, v5 May 2026, as administered to the real 15-expert
  human panel via LimeSurvey 185662, copied verbatim, not paraphrased) and
  `trustrouter_research_hypothesis.md` (an extract of the TrustRouter
  construction paper's own stated research gap and contribution, framing
  what this survey's weight elicitation is actual evidence for or
  against). The rulefile now tells every agent explicitly what these
  documents are and where to find them.
- `config/global_rulefile.md`: new rule 1.4, citing only real, verifiable,
  reputable sources (peer-reviewed papers, labelled preprints, standards
  bodies, academic/institutional reports); never a blog, marketing page,
  forum thread, or wiki, even if the claim happens to be true.


## 2026-08-03 (agent-table column order, sidebar tagline swap)

- The Agents tab (per-survey), the Agent Library page, and both Analytics
  tables (per-sample "who said what" and "Non-contributing agents") now
  list display name before the raw agent id, matching how a human reads
  the table (a friendly name first, the machine identifier second).
  `web/backend/analytics.py`'s per-agent entry now includes `display_name`
  so the Analytics tables can show it too, not just the Agents tab (which
  already got it from `/api/surveys/<id>/agents`).
- Sidebar: removed "v0.1.0 . control panel" from the top (moved to the
  bottom, where the tagline used to be) and removed the "Config-driven
  agent panels for expert-elicitation surveys" tagline entirely.


## 2026-08-03 (bsi-hawc-bwm survey converted to the real full hierarchy; real knowledge grounding; Agent Library populated)

- `surveys/bsi-hawc-bwm/survey.yaml` now uses `instrument: hierarchical_bwm`
  with the complete real seven-level TrustRouter structure (L1 through
  L3e), the exact criterion descriptions from `trustrouter.py`, and the
  real composite formula string, replacing the old flat six-dimension
  `bwm` survey that only elicited DVS's internal weights while looking, to
  anyone reading its title or results, like a complete TrustRouter
  elicitation. Every existing agent card's own descriptive `instrument`
  field was updated to match (this field is display-only; `survey.yaml`
  alone decides which instrument actually runs, but a stale value there
  was misleading). The unused `weighting`/`human_responses_path` stanza,
  which pointed at a file literally named `experts.SYNTHETIC.json`, was
  removed along with that file: `hierarchical_bwm` surveys don't (yet)
  wire in the HAWC-BWM human-panel combination flat `bwm` surveys use, so
  keeping synthetic data referenced from a survey meant to produce real
  results was misleading, not merely unused.
- Deleted the separate `trustrouter-agent-panel-live-20260803` survey (the
  actual completed 17-agent live run from earlier this session): it ran
  the same incomplete flat six-dimension calculation and its report
  presented that as a finished "live multi-agent panel" result. Backed up
  to the veritas server's `~/backups/` before deletion, not merely
  discarded.
- New `surveys/bsi-hawc-bwm/knowledge_repo/trustrouter_concept_paper_primer.md`:
  every agent in this survey (RAG-enabled or not, this directory is
  retrieved automatically for the whole panel) now receives a primer
  derived directly from `trustrouter.py` and `TRUSTROUTER_EQUATION.md`
  explaining the two-stage gate-then-score architecture, why the L1
  comparison (DVS/F/E/A) is a different kind of "importance" than every
  other level because those four combine multiplicatively rather than as
  a weighted sum, and where the previously-missing F/E/A branches and
  their own sub-criteria fit. Earlier runs of this survey had no such
  primer and, per the user's own reading of prior results, produced
  reasoning that treated the six DVS dimensions as the entire calculation.
- Populated six of this survey's seven RAG corpora (`blockchain-engineer`,
  `data-engineer`, `bim-coordinator`, `compliance-officer`,
  `structural-engineer`, `project-manager`), which previously held only an
  empty template `SOURCES.md` and no retrievable content despite
  `rag.enabled: true` on the matching agent cards, meaning those agents
  were not actually grounded in anything. Content is copied and cited from
  `LITERATURE_REVIEW_CATALOG.csv` in the project's own literature bank
  (never fabricated), one real, cited source set per role directly
  relevant to that role's slice of the TrustRouter hierarchy (blockchain
  attack-resistance and the oracle problem for `blockchain-engineer`, ISO
  25012 data quality and polyglot persistence for `data-engineer`,
  Digital Building Logbooks and BUILDCHAIN for `bim-coordinator`, GDPR and
  the blockchain-immutability tension for `compliance-officer`, structural
  health monitoring and digital twins for `structural-engineer`,
  construction project management and MCDM method comparison for
  `project-manager`). Web search was considered per the standing
  instruction to ground agents via web search or the literature bank, but
  `TAVILY_API_KEY` is not configured on the veritas server, so the
  `web_search` tool remains disabled on these agents for this run; that
  gap is noted here rather than left silent.
- `agents_library/` (previously empty, the reason the web UI's Agent
  Library panel had nothing in it) now has 11 reusable Agent Cards: the
  six TrustRouter-relevant roles' base (non-RAG) variants, each tagged
  with the closest matching standard role knowledge pack
  (`blockchain_trust_specialist`, `data_engineer`, or
  `construction_engineer` for the four construction-adjacent roles), plus
  the five-model independent-reviewer roster (Claude Opus/Sonnet/Haiku,
  and manual-paste-in Gemini/GPT). The RAG variants were not copied into
  the library: their `corpus_path`/`data_scopes` are specific to
  `bsi-hawc-bwm`'s own corpus directories and would silently point at the
  wrong (or a missing) corpus if assigned into a different survey without
  editing first.
## 2026-08-03 (hierarchical BWM: the real TrustRouter formula structure)

- The flat, six-dimension BWM survey previously used for TrustRouter/BSI
  weight elicitation covered only one branch (DVS's own sub-dimensions) of
  the real framework. The actual TrustRouter composite is
  `TrustRouter = DVS x F x (1 + E) x A` across four top-level factors, three
  of which (DVS, A, E) are themselves broken down by their own separate
  BWM comparison, and one of DVS's own six dimensions (Q) is broken down
  by a third level again (see `trustrouter.py` in the BSI survey-app for
  the authoritative structure). Treating the six-dimension survey as "the"
  TrustRouter calculation was incomplete.
- New `src/agentic_survey/instruments/hierarchical_bwm.py`: a survey
  defines multiple named BWM comparison levels, each over its own subset
  of criteria, with a `parent_level`/`parent_criterion` on any level that
  elaborates another level's criterion. An agent completes every level in
  one structured JSON response (one call, same as `bwm`/`ahp`; no change
  needed to `Agent`, `guardrails.py`, or `storage.py`).
- New `src/agentic_survey/solvers/hierarchical_bwm.py`: solves each level
  independently (classical + Bayesian BWM, same solvers `bwm` already
  uses), then computes each leaf criterion's global weight by multiplying
  local weights up its ancestor chain. The root level's own weight is
  deliberately excluded from that multiplication: verified directly
  against TrustRouter's real, published numbers
  (`TRUSTROUTER_EQUATION.md`), L1's DVS/F/E/A weights express relative
  importance among factors combined multiplicatively at the very top, not
  shares of one linear sum, so multiplying a deeper leaf's weight by L1's
  own weight would conflate two different kinds of importance. This was
  confirmed by reproducing the exact published global leaf weights
  (IQ 0.0615, CQ 0.0629, T_source 0.0654, and so on) from the same local
  level weights, not by assumption.
- `orchestrator.py`'s `INSTRUMENTS` registry now has three entries
  (`bwm`, `ahp`, `hierarchical_bwm`); new `render_hierarchical_bwm_report`/
  `render_hierarchical_bwm_charts` in `reporting.py` show the composite
  formula, every level's own solved weights, the populated equations
  (`DVS = 0.185*Q + ...`, in the same form as the real reference
  document), and the global leaf weights table.
- 12 new tests, including one that reproduces the real TrustRouter
  numbers exactly from the real level structure, and a full end-to-end
  orchestrator test running all seven real TrustRouter levels through a
  manual-provider agent; 159/159 pass repo-wide.
- Also: removed the "01/02/03" numbering glyphs from the sidebar
  navigation, fixed the Analytics "who said what" table's reasoning
  column (was CSS-truncated to one line with an ellipsis, relying on a
  hover tooltip for the rest; now wraps and scrolls in place), added a
  manual refresh button plus 8-second auto-poll to the Analytics tab
  (it reflects a panel that a run in another tab or a still-in-progress
  run can change at any moment), an explicit `Cache-Control: no-store` on
  every API response, and fixed the backend's FastAPI app title, which
  still said "SAGE API" from before this project's second rename.

## 2026-08-03 (concept-driven survey creation)

- New `web/backend/survey_proposer.py` and `POST /api/surveys/propose-concept`:
  given a plain-language study description, an LLM call proposes a title,
  a one-sentence description, an instrument choice (`bwm` or `ahp`) with
  its reasoning, and a criteria list, an LLM call that writes nothing to
  disk. Mirrors `agent_proposer.py`'s propose-then-approve shape, applied
  to the survey itself rather than its agent panel.
- The New Survey form gains a third mode, "Describe your study", alongside
  the existing document-upload and manual-entry modes: a concept textarea
  plus provider/model pickers, a "Propose" button that populates the same
  editable title/description/instrument/criteria fields the other two
  modes already use, so the review-before-creating step is identical
  regardless of how the draft was produced.
- 10 new tests (parser validation, a faked-provider unit test, and an
  HTTP-level FastAPI TestClient test covering both a successful proposal
  and a 502 on an unparseable response); 147/147 pass repo-wide.

## 2026-08-03 (richer, self-contained survey reports)

- Every survey report now gets two generated sections appended after the
  solved-weights table: a Methodology section (which instrument ran, how
  many agents contributed, what genuineness checks ran on every agent's
  QA precheck and cited sources, a pointer to the SHA-256 integrity
  manifest) with that survey's chart images embedded inline via relative
  paths, and a Per-agent detail section listing every contributing
  agent's role, model, DID, QA precheck pass or fail, cited sources, its
  full answer, and its complete reasoning text, not only the aggregated
  numbers.
- `orchestrator.py` now captures each accepted sample's reasoning,
  sources_used, and the owning agent's QA precheck result (loaded once
  per agent, `None` for manual-provider agents which skip the automated
  precheck) alongside the existing per-sample metadata, threaded through
  to the new report sections. Shared across both `bwm` and `ahp`
  instruments rather than duplicated per instrument.
- Because the chart images are embedded with paths relative to
  `report/report.md`, the existing `.zip` download is now a genuinely
  self-contained bundle: extract it and `report.md` renders correctly,
  images included, in any offline Markdown viewer, no copy of this
  application required.
- 7 new tests, plus the existing end-to-end AHP orchestrator test
  extended to assert the new sections actually appear in a real run's
  output; 137/137 pass repo-wide.

## 2026-08-03 (AHP instrument and multi-method solver registry)

- New `src/agentic_survey/instruments/ahp.py`: the Analytic Hierarchy
  Process instrument (Saaty, 1980). Prompts an agent for an upper-
  triangular pairwise comparison matrix on Saaty's 1-9 scale over the
  survey's criteria, the same `sources_used` citation instruction and
  closed-vocabulary verification BWM already has, and validates every
  comparison is a positive number covering every required pair before
  accepting a response.
- New `src/agentic_survey/solvers/ahp.py`: classical AHP, priority weights
  via the principal eigenvector of the comparison matrix, consistency
  ratio via Saaty's random index table, flagged for review above the
  standard 0.10 threshold; `aggregate_individual_priorities` combines
  multiple agents' independently solved weight vectors via geometric mean
  (Forman and Peniwati, 1998), the same "each agent is one complete,
  independent data point" treatment BWM already gives every agent.
- `orchestrator.py`'s `INSTRUMENTS` registry now has two entries
  (`bwm`, `ahp`); the classical-plus-Bayesian BWM solving path and the
  new AHP solving path are each their own function, so adding a further
  method (Delphi, TOPSIS, and the rest of the candidates in README's
  Future Enhancements) means one new `Instrument`, one new
  `_solve_<name>` function, and one registry entry, with nothing else in
  the orchestrator, `Agent`, or `storage.py` needing to change.
- New `render_ahp_report`/`render_ahp_charts` in `reporting.py`: an AHP
  survey's report shows the aggregated priority weights, each agent's own
  consistency ratio, and a bar chart, kept separate from the BWM/HAWC-BWM
  report renderer rather than overloading its Bayesian-specific shape.
- The New Survey form's instrument picker now offers AHP alongside BWM.
- 18 new tests (`test_ahp_instrument.py`, `test_ahp_solver.py`,
  `test_orchestrator_ahp.py`, the last a full end-to-end run through two
  manual-provider agents, aggregation, report, and integrity manifest);
  131/131 pass repo-wide. The solver itself is verified against a
  hand-constructed perfectly-consistent matrix with known weights
  (recovers them exactly) and a deliberately cyclic, wildly inconsistent
  matrix (correctly flagged, CR > 0.10).

## 2026-08-03 (integrity manifest, three-tier rulefiles, architecture diagrams)

- New `src/agentic_survey/integrity.py`: a SHA-256 hash of every file a
  survey run produced, computed once right after the run finishes, plus a
  single root hash summarizing all of them, plus a plain `SHA256SUMS` file
  in the exact format `sha256sum -c` already understands. A reviewer can
  verify a survey folder was not altered since the manifest was generated
  using nothing but coreutils, no copy of this application required.
  `GET /api/surveys/{id}/integrity` returns the stored manifest;
  `GET /api/surveys/{id}/verify-integrity` recomputes every hash right now
  and reports an honest pass/fail with exactly what changed, was added, or
  was removed. Surfaced in the Results tab; included automatically in the
  existing `.zip` download since it lives inside the survey folder like
  every other output file. 13 new tests.
- Rulefiles are now a three-tier hierarchy, broadest to narrowest: the
  global rulefile (every agent, every survey), a new survey-level
  rulefile (`surveys/<id>/rulefile.md`, every agent in one survey,
  editable from that survey's Knowledge tab), and the existing per-agent
  rulefile. All three are appended to an agent's system prompt in that
  order. The global rulefile was rewritten from five bullet points into a
  structured, publication-citable document (genuineness and
  anti-fabrication, scope discipline, configuration integrity, reasoning
  transparency, independence and non-collusion). The `bsi-hawc-bwm`
  survey's own rulefile now documents what each of its six TrustRouter/BSI
  dimensions actually means and why they should not be treated as
  interchangeable with generic data-quality criteria. 2 new tests.
- New `docs/architecture/` with three draw.io diagrams (source plus
  rendered PNG, per this repo's diagram convention):
  `current-system-architecture` (the real six-stage pipeline as
  implemented today), `agent-card-anatomy` (the Agent Card's nine field
  categories), and `target-pipeline-vision` (the longer-term
  researcher-workflow vision, every stage color-coded implemented,
  partially implemented, or planned, so the diagram cannot be misread as
  a claim that unimplemented stages already exist).

## 2026-08-03 (CI/CD pipeline, QA genuineness checks, global and per-agent rules)

- New `.github/workflows/ci-cd.yml`: validate (ruff lint, docker-compose
  syntax check), test (full pytest suite), and deploy (SSH into the
  veritas server, recreate the backend container, restart the frontend,
  health-check both) on every push to `main`, modeled on
  project-cogtwins's own CI/CD workflow. Needs `SYMPHYSIS_SSH_HOST`,
  `SYMPHYSIS_SSH_USER`, `SYMPHYSIS_SSH_KEY`, `SYMPHYSIS_SSH_PORT`,
  `SYMPHYSIS_PROJECT_PATH`, `SYMPHYSIS_CORS_EXTRA_ORIGINS`, and
  `SYMPHYSIS_SERVER_HOST` configured as GitHub repository secrets before
  the deploy job can run; validate and test run regardless.
- New `src/agentic_survey/qa_checks.py`: deterministic verification, not a
  further model call. `build_precheck_ground_truth`/
  `verify_precheck_response` compare an agent's restated configuration
  against its real one field by field; `extract_source_tags`/
  `verify_sources_used` compare a response's claimed `sources_used` against
  what reference material was actually present in that prompt.
- `Agent.introduce()` replaced with `Agent.run_qa_precheck()`: still the
  first turn of every non-manual agent's run, but now tells the agent its
  real agent ID, role, model, and which knowledge sources it has
  (dedicated RAG, shared knowledge repo, role pack, web search), and asks
  it to restate that configuration as JSON rather than free prose. The
  restatement is checked field by field against ground truth; any
  mismatch (a hallucinated capability, or a comprehension failure) is
  logged plainly as `qa_precheck.json` and a `qa_precheck` conversation
  entry, not hidden. This directly answers the requirement that agent
  identity/role/model/knowledge-base claims must not be taken on faith.
- `BWMInstrument`'s response schema gains a `sources_used` field: the
  prompt lists the exact reference-material tags actually present (or
  states none were given), and the agent must cite only from that closed
  vocabulary or `general_knowledge`. `storage.write_guarded_run` checks
  every accepted sample's claim against what was truly available and logs
  a `fabricated_source_citation` conversation entry for any citation that
  was never actually provided, surfaced in the Trace viewer.
- New global and per-agent rulefiles: `config/global_rulefile.md` (ships a
  default: never fabricate a source, cite by exact tag, answer only from
  what you were actually given, restate configuration accurately, explain
  real reasoning) applies to every agent in every survey; a new
  `AgentCard.rulefile` field lets one agent add its own rules on top. Both
  are appended to that agent's system prompt. Editable from Settings
  (global) and the Agent form (per-agent), or by editing
  `config/global_rulefile.md` directly.
- README: added a Future enhancements section (candidate MCDM/consensus
  instruments: AHP, ANP, TOPSIS, ELECTRE, classical and real-time and
  fuzzy Delphi, rapid expert consultation, Nominal Group Technique,
  Q-methodology, generalized sensitivity analysis, pilot-testing support,
  inter-rater reliability checks; plus a Linux CLI and a PyPI package as
  packaging goals), a CI/CD note under Deploying, and caught up several
  files that earlier feature work had left undocumented in the "what each
  file does" tables and the "What it does" list (`app_config.py`,
  `role_packs/`, `tools/web_search.py`, `qa_checks.py`, the Agent Library
  and knowledge-repo and natural-language-proposer routers/pages).
- 8 new tests (`tests/test_qa_precheck.py`) covering the QA precheck's
  pass/fail/unparseable-response paths, rulefile injection into the system
  prompt, and the fabricated-source-citation check; 103/103 tests pass
  repo-wide.
- Repo-wide prose cleanup: every ` -- ` and em dash used as a sentence
  connective, across code comments, docstrings, markdown docs, and UI
  text, rewritten with a comma, colon, period, or semicolon per
  `.claude/rules/writing-style.md`'s zero-tolerance rule, including
  several instances the file-type-scoped sweep missed on the first pass
  (`config/defaults.yaml`, `.env.example`, and this repo's own
  `.claude/rules/` files). Three structural exceptions confirmed and left
  alone: `markdown_parser.py`'s and `document_parser.py`'s delimiter
  regexes (detecting a real end-user data-format convention, not
  connective prose) and the npm CLI argument-passthrough syntax in the
  frontend dev-server launch command.

## 2026-08-03 (standard role knowledge packs)

- New `src/agentic_survey/role_packs/` package: eight curated,
  professional-domain knowledge primers (`packs/*.md`) covering AI/ML
  Scientist, Data Engineer, LLMOps Engineer, Knowledge Graph Engineer,
  Construction/Civil Engineer, Wind Energy/SCADA Engineer, Blockchain &
  Distributed Trust Specialist, and Cybersecurity/GRC Specialist, named
  standards, common failure modes, and evaluation heuristics each of
  those professions actually uses, not survey-specific claims. This is
  the standard-role grounding the user asked for so an agent created as
  "Data Engineer" speaks from that standpoint immediately rather than
  from a blank `role_description` alone.
- `AgentCard` gains an optional `role_pack` field (an id, e.g.
  `"data_engineer"`, not a fuzzy match against the freeform `role` text,
  deliberately explicit so a reviewer can see exactly which pack, if
  any, was attached and never has to guess whether a role string was
  matched correctly).
- `Agent` now includes the pack's full body as the first context source
  on every run, ahead of the agent's own RAG corpus, the survey's shared
  knowledge repo, and web search: a fixed professional baseline, not
  something retrieved by relevance, mirroring how a human panelist in
  that role already knows this material walking in rather than looking
  it up per question. Logged via `write_tool_call` like every other
  context source, so a reviewer can see exactly what was injected.
- New `GET /api/role-packs` endpoint (discovers packs from disk, so
  adding a `.md` file is enough to expose a new pack, no code change);
  `AgentIn.role_pack` threaded through both `agents.py` and `library.py`'s
  create/update routes.
- New "Standard role knowledge pack" dropdown on the Agent form (survey
  and library scope both), showing the selected pack's one-line summary.
- `tests/test_role_packs.py` (4 new tests); 82/82 tests pass repo-wide.
- Live-verified: created a real "Data Engineer" agent with
  `role_pack: "data_engineer"`, ran it against mistral:7b, and confirmed
  the pack's actual body text appears in the outgoing `prompt.md`
  labelled `[role knowledge: data_engineer]`. Verified in the browser via
  Playwright (zero console errors) that the picker lists all eight packs
  and shows the right summary on selection. Test survey deleted after.

## 2026-08-03 (agent tools: real web search + shared survey-level knowledge repo)

- New `src/agentic_survey/tools/web_search.py`: real web search via the
  Tavily API (built specifically for LLM-agent tool use). Requires
  `TAVILY_API_KEY`; raises `WebSearchError` (never fabricates a result) if
  it's not set or the request fails.
- `Agent` (`agent.py`) now combines three context sources before every
  prompt, not just RAG: (1) the agent's own dedicated RAG corpus if
  `rag.enabled`, unchanged; (2) the survey's shared knowledge repository
  (`surveys/<id>/knowledge_repo/`), picked up automatically for every
  agent in that survey, no per-agent flag, matching how shared reference
  material works for a human panel; (3) a real web search if `"web_search"`
  is in the agent's `tools` list. A web search failure degrades to no
  results (logged via `storage.write_tool_call`, same mechanism RAG
  retrieval already used) rather than failing the agent: an optional
  grounding tool being briefly unavailable shouldn't block an otherwise
  answerable survey.
- New `web/backend/routers/knowledge.py`:
  `GET/POST /api/surveys/{id}/knowledge` (list/upload) and
  `DELETE .../knowledge/{filename}`. `.md`/`.txt` stored as-is; `.pdf`/
  `.docx` converted to plain text at upload time via the same full-text
  extraction the survey-criteria document parser uses internally (its
  *public* `parse_pdf`/`parse_docx` only keep lines matching a narrow
  "CODE: Label" heuristic, which would silently discard almost all of a
  real prose document; caught this before it shipped, not after).
- New **Knowledge** tab on the survey detail page (upload/list/delete), a
  **Web search** section on Settings (Tavily key, alongside the existing
  hosted-LLM-provider keys but visually separate since Tavily is a search
  API, not a selectable agent provider), and a `web_search` tools checkbox
  on the Agent form (previously `tools: []` had no UI control at all).
- `tests/test_web_search.py` (5), `tests/test_agent_tools.py` (6): 11 new
  tests covering the Tavily client, the shared-knowledge auto-pickup, the
  web_search tool only firing when granted, and graceful degradation on
  failure (with the failure itself logged). 78/78 tests pass repo-wide.
- **Live-verified with a real Ollama call, not just mocked tests**: created
  a throwaway survey, uploaded a knowledge file containing a fictional,
  invented-for-this-test marker phrase that exists nowhere else, ran a
  real agent against it, and confirmed that exact phrase appears in the
  real outgoing `prompt.md` sent to mistral:7b, labelled
  `[shared knowledge: kb_marker.md]`, proof the retrieval is real, not
  simulated. Test survey deleted afterward.

## 2026-08-03 (anti-hallucination: real, live model lists for every provider)

- New `web/backend/model_catalog.py`: `list_models(provider)` fetches the
  actual, live model list directly from that provider: Ollama's own
  `/api/tags`, or each hosted provider's own list-models API (OpenAI,
  OpenRouter, Groq, and Gemini via its OpenAI-compat endpoint all expose
  `GET {base}/models`; Anthropic has its own `GET /v1/models` with an
  `x-api-key` header). Never a hardcoded list, never trusting an LLM's
  guess. Degrades to `{"models": [], "error": "..."}` rather than raising
  when a provider is unreachable or has no API key configured, so callers
  (a UI dropdown, a validation check) can show *why* instead of crashing.
  `model_is_available(provider, model)` gives the benefit of the doubt
  (returns `True`) when the catalog itself couldn't be fetched, since
  absence of evidence isn't evidence of a hallucination.
- `GET /api/models/{provider}` replaces the Ollama-only
  `GET /api/ollama-models`; every model picker in the UI (the Agent
  form, the natural-language proposer's model picker) now re-fetches the
  real list every time the selected provider changes, for every provider,
  not just Ollama. Falls back to a free-text field with a visible warning
  when the list can't be fetched (no key configured, unreachable).
- `agent_proposer._annotate_model_availability` (added last session for
  Ollama-only) now checks every provider's "new" proposal against
  `model_catalog.model_is_available`, skipping `provider: manual` entries
  (no API list exists for those by definition). This is the fix Dan asked
  for directly after seeing the Ollama-only version catch a hallucinated
  model name: the same failure mode applies to every hosted provider,
  not just Ollama.
- `tests/test_model_catalog.py`: 9 new tests (one per provider's request
  shape, missing-key handling, manual/unknown-provider handling,
  unreachable-host degradation, benefit-of-the-doubt behaviour).
  `tests/test_agent_proposer.py`'s two Ollama-only availability tests
  rewritten against the generalized implementation. 67/67 tests pass.
- Live-verified: `GET /api/models/{provider}` for all 8 providers on the
  real deployment (Ollama returns its 9 real pulled models; every
  hosted provider correctly reports its missing API key rather than
  crashing); a real browser screenshot shows the Agent form's model field
  switching from a real Ollama dropdown to a free-text field with the
  "ANTHROPIC_API_KEY is not set" warning the moment the provider is
  changed to Anthropic.

## 2026-08-03 (rename executed, again: survey-agent-generation-engine -> Symphysis)

- GitHub repo renamed a third time, same day: `sage-khan/survey-agent-generation-engine`
  -> `sage-khan/symphysis-ai-research-survey-engine` (final name; GitHub
  redirects all three prior URLs: `agentic-survey-tool`, `sage`,
  `survey-agent-generation-engine`).
- veritas server checkout moved to
  `/home/veritas/projects/symphysis-ai-research-survey-engine`; backend
  container recreated with the updated mount, Vite frontend restarted from
  the new path. Same container name (`sage-backend`), ports, env vars.
- UI/branding updated throughout: sidebar now reads "Symphysis / AI
  Research Survey Engine" (was "SAGE / Survey Agent Generation Engine"),
  browser tab title, FastAPI app title ("Symphysis API"), README title,
  `.claude/rules/project-details.md` header, and the `agentic_survey`
  package docstring. New Agent Cards now record
  `environment.runtime: "symphysis"` (was `"sage"`); existing cards keep
  whatever value they were created with, as an accurate historical record.
  Verified: 57/57 tests pass, health checks green, browser screenshot
  confirms the new branding with zero console errors.

## 2026-08-03 (natural-language agent orchestrator)

- New `web/backend/agent_proposer.py` + `routers/proposer.py`:
  `POST /api/surveys/{id}/propose-agents` takes a plain-language requirement
  and calls an LLM (any configured provider) to propose a panel: each
  entry either `{"source": "library", "agent_id": ...}` (reuse an existing
  Agent Library entry) or `{"source": "new", ...}` (a fully-specified new
  agent). Nothing is written to disk by this call; it only returns the
  proposal for review. `POST /api/surveys/{id}/approve-agents` takes the
  (possibly user-edited) proposal list back and materializes it: "new"
  entries are created in the Agent Library first (so they're reusable
  going forward, not one-off) and then assigned into the survey; "library"
  entries are assigned directly. Each entry is handled independently and
  reports its own status: one bad entry doesn't block the rest.
- **Real finding from live testing, fixed same session**: the orchestrator
  LLM (qwen2.5:14b, phi4:14b, and others tried) reliably hallucinates
  plausible-sounding but non-existent Ollama model names for new agents
  (observed: "code-davinci", "legal-expert", "llama-2-7b-chat", none
  ever pulled on the test host). `parse_proposals`'s schema validation
  didn't catch this (it's a syntactically valid model name, just not an
  available one). Added `_annotate_model_availability`: every "new"
  ollama-provider proposal is checked against the live `/api/tags` model
  list and flagged `model_available: false` if not found, so the review
  UI can warn a human before approval rather than the agent silently
  failing only once the survey is actually run. Degrades safely if the
  Ollama host can't be reached (doesn't false-flag everything). This is
  advisory, not a hard block: approving an unfixed flagged entry is
  still possible (matches the general design: a human reviews and decides,
  nothing is auto-corrected on their behalf); confirmed live that both
  paths work (fixing the model before approving, and knowingly approving
  with the warning still showing).
- New "Describe what you need" panel on the survey Agents tab: requirement
  textarea, orchestrator provider/model picker, an editable review table
  (remove rows, edit display name/role/model, see the availability
  warning), and Approve.
- `tests/test_agent_proposer.py`: 10 new pure-function tests covering JSON
  extraction, all the validation-rejection paths (missing fields, unknown
  library id, duplicate/colliding new ids, invalid source), and the
  hallucinated-model-flagging behaviour (mocked, deterministic). 57/57
  tests pass repo-wide.
- Live-verified beyond the tests: a real qwen2.5:14b call proposing a real
  new agent for an actual live survey, a real phi4:14b call reproducing
  the hallucinated-model warning end-to-end in the browser, and a full
  propose -> edit -> approve -> materialized-in-library-and-survey pass
  with matching DIDs. All test agents created during verification were
  deleted afterward; the real survey/library end up unchanged.

## 2026-08-03 (Agent Library: reusable agents across surveys)

- New `agents_library/` (sibling to `surveys/`): Agent Cards that aren't
  tied to any one survey. `web/backend/routers/library.py` provides full
  CRUD (`GET/POST /api/library/agents`, `GET/PUT/DELETE
  /api/library/agents/{id}`) plus `POST /api/library/agents/{id}/assign/{survey_id}`,
  which copies (materializes) the library card into that survey's own
  `agents/` directory, keeping the same `agent_id` and `did:key` identity, so the
  existing orchestrator/storage/run pipeline (which only ever reads
  `surveys/<id>/agents/*.json`) needed no changes at all. Reuses
  `agents.py`'s `AgentIn` Pydantic schema and helpers rather than
  duplicating it; library and survey-scoped agents are the exact same
  Agent Card shape, just rooted in a different directory.
- New **Agent Library** page (sidebar nav, between Surveys and Settings):
  lists every reusable agent (ID, display name, role/expertise,
  provider/model, RAG, tools, DID) with create/edit/delete, reusing
  `AgentForm` in a new `scope="library"` mode.
- Survey detail page's Agents tab gained a **"+ Add from library"** picker
  alongside "+ Add agent": pick any library agent and assign it into the
  current survey with one click.
- `tests/test_web_library.py`: the first FastAPI `TestClient`-based test in
  this repo (httpx is already a transitive dependency), covering create,
  list, duplicate-create rejection, assign, duplicate-assign rejection,
  404s for a missing agent/survey, delete, and that deleting the library
  original leaves an already-assigned survey copy untouched. 47/47 tests
  pass.
- Live-verified beyond the test: created a real library agent via the API,
  assigned it into the live `trustrouter-agent-panel-live-20260803`
  survey, confirmed the identical DID appeared in that survey's agent
  list, confirmed the duplicate-assign 409, and confirmed the picker
  renders correctly on the actual running page (screenshot).

## 2026-08-03 (rename executed: sage -> survey-agent-generation-engine)

- GitHub repo renamed again, same day: `sage-khan/sage` ->
  `sage-khan/survey-agent-generation-engine` (the full descriptive name,
  not the short acronym, as the project's canonical identity; "SAGE"
  stays the UI's display name/acronym). GitHub redirects both the original
  `agentic-survey-tool` URL and the intermediate `sage` URL.
- veritas server: checkout moved `/home/veritas/projects/sage` ->
  `/home/veritas/projects/survey-agent-generation-engine`; backend
  container recreated with the updated volume mount; Vite frontend
  restarted from the new path. Same container name (`sage-backend`), same
  ports/env vars. Verified: 46/46 tests pass, health checks green, browser
  screenshot shows SAGE branding with zero console errors.
- Fixed the two remaining literal `sage` path references from the previous
  rename pass (README's repository-structure tree root and Docker volume
  mount example; `project-details.md`'s Repository line).

## 2026-08-03 (de-hardcoded config: one source of truth, adjustable in UI or by editing a file)

- New `config/defaults.yaml` (versioned baseline) + `agentic_survey/app_config.py`
  (`get_config()`/`save_overrides()`): the single source of truth for
  provider base URLs, default model/sampling/RAG hyperparameters for new
  agents, and the guardrail denylist starting point. Previously these were
  hardcoded literals duplicated across `agent_card.py`'s dataclass
  defaults, `web/backend/routers/agents.py`'s Pydantic defaults, and
  `AgentForm.jsx`'s `blankForm()`: three copies that could (and did, for
  the denylist) drift out of sync.
- `GroqProvider`/`GeminiProvider`/`XaiProvider`/`OpenAIProvider`/
  `OpenRouterProvider` now read their base URL from config (overridable
  without a code change, e.g. to point at a proxy or a different API
  version), falling back to the previous hardcoded URL only if
  `app_config` itself can't be imported.
- New `GET/PUT /api/settings/config` and a "Config: defaults for new
  agents" section on the Settings page: every value above is editable from
  the UI (persisted to gitignored `web/backend/data/config_overrides.json`,
  deep-merged onto `defaults.yaml` at read time; that file is never
  written to at runtime) or by editing `config/defaults.yaml` directly.
  Verified live: changing the default temperature via the API and then
  creating a new agent with no `model.temperature` supplied picked up the
  new value immediately, no backend restart.
- CORS's two local-dev default origins also now come from
  `config/defaults.yaml`'s `cors.default_origins` rather than a literal in
  `main.py` (the deployment-time `CORS_EXTRA_ORIGINS` env var is unchanged;
  that's legitimately a per-deployment concern, not a versioned default).

## 2026-08-03 (rebrand executed: repo + folder renamed, veritas-server deployment moved)

- GitHub repo renamed `sage-khan/agentic-survey-tool` -> `sage-khan/sage`
  (`gh repo rename`; GitHub redirects the old URL). Local remote updated to
  match.
- veritas server: local checkout moved
  `/home/veritas/projects/agentic-survey-tool` -> `/home/veritas/projects/sage`;
  Docker backend container recreated as `sage-backend` (was
  `agentic-survey-backend`) with its volume mount updated to the new path;
  Vite frontend restarted from the new path. Same ports (8100 backend, 5180
  frontend), same `OLLAMA_BASE_URL`/`CORS_EXTRA_ORIGINS` env vars. Verified:
  46/46 tests pass from the new location, health checks green, full browser
  screenshot pass shows SAGE branding with zero console errors.
- Nothing else about the deployment changed. See this same date's earlier
  entries for the feature/UX work the rename followed.

## 2026-08-03 (self-introduction turn, editable per-agent prompts, generic multi-provider settings, survey rename/created-at)

- **Self-introduction turn** (`agent.py`'s new `Agent.introduce()`, called at
  the start of `Agent.run()` for every non-manual provider): before
  attempting the actual survey task, each agent is asked to state its own
  agent ID, display name, base model, the current date/time, the project
  it's working on, and its role, and to confirm it will attempt the task as
  an expert in that role. Logged as the literal first entry in
  `conversation.jsonl` (`storage.write_introduction`), so a reviewer can
  check the model's actual understanding of the assignment before reading
  any Best/Worst reasoning. Skipped for `provider: manual` agents (a human
  is already pasting every response by hand).
- **Reasoning tab overhaul**: `thoughts.md` now opens with a plain-language
  explanation of what a "Sample" is (an independent repeat of the *same*
  question, not a sequence of different questions) and how many total
  attempts vs. accepted samples there were, and surfaces a reasoning model's
  raw Ollama `message.thinking` field (chain-of-thought) alongside its
  submitted `reasoning` summary when the provider returns one
  (`guardrails.GuardedRun.accepted_raw` now tracks the exact raw completion
  behind each accepted sample so the two can be paired up;
  `storage._extract_thinking`).
- **Conversation Log tab rewritten**: an explanatory banner at the top, and
  each event kind (introduction / model completion / rejected / tool call)
  rendered readably instead of a raw JSON dump. A reasoning model's
  "thinking" is in a collapsible `<details>`, a rejected attempt shows its
  guardrail error(s) in red plus the raw text, etc.
- **Downloads added** to the Trace viewer: "Download agent card .json" and
  "Download full log .jsonl" buttons.
- **Editable per-agent system prompt**: `AgentCard.system_prompt_override`
  (new optional field) takes precedence over `system_prompt_template` when
  set; editable directly as free text in the web UI's agent form, no
  `{role}`/`{role_description}` substitution applied (avoids a crash if the
  user's own text happens to contain a stray `{`/`}`).
- **`display_name` and `expertise` fields** added to the Agent Card schema
  and the create/edit form and Agents-tab table, alongside the existing
  `role`/`role_description` (a short structured profession/expertise line,
  distinct from the longer narrative `role_description`).
- **Settings genericized**: the hardcoded "Veritas server (Tailscale)"
  preset is gone; "Local" is the only built-in Ollama preset now, and any
  remote endpoint can be saved under a label of the user's choosing
  (`PUT /api/settings/llm`'s new `save_preset_label`,
  `DELETE /api/settings/llm/presets/{label}`). Added a
  **Hosted-provider API keys** section (`GET/PUT /api/settings/api-keys`)
  covering Anthropic, OpenAI, OpenRouter, Groq, Gemini, and xAI (Grok).
  Keys are stored locally (gitignored `llm_settings.json`), applied to the
  process environment, and never echoed back once saved (only whether a key
  is set is shown). New provider classes `GroqProvider`, `GeminiProvider`
  (via Google's OpenAI-compatibility endpoint), `XaiProvider` in
  `providers/openai_compatible.py`, registered in `providers/__init__.py`.
- **Survey `created_at` and rename**: `create_survey` now stamps a real UTC
  timestamp; the Surveys list shows a Created column. A new
  `PATCH /api/surveys/{id}` endpoint (and a Rename button on the survey
  detail page) lets the display title be changed after creation. The
  survey `id` itself (the directory name every agent card's
  `permissions.data_scopes`/`rag.corpus_path` bakes in) stays immutable by
  design; see the endpoint's docstring for why. Also added an optional
  survey `description` (shown to agents in their introduction) and
  clarified the New Survey form's Code vs. Label columns, which were
  previously unlabelled jargon.

## 2026-08-03 (Analytics tab; server-deployment procedure documented in README)

- Added `GET /api/surveys/{id}/analytics` (`web/backend/analytics.py`,
  pure/FastAPI-free, unit-tested in `tests/test_web_analytics.py`) and a new
  Analytics tab on the survey detail page: a panel-participation summary
  (`contributed`/`zero_accepted`/`pending_manual`/`skipped`/`not_run`, each
  classified from what's actually on disk), a Best/Worst pick-frequency
  count per criterion, and a full "who said what" table (one row per
  accepted sample: agent, role, model, RAG, Best, Worst, reasoning) plus a
  non-contributing-agents table with the specific reason for each. Answers
  "which agent said what" and "who didn't respond, and why" directly,
  rather than requiring a click into every agent's Trace individually or
  inferring non-response from an agent's absence in the Results tab.
- README: added "Deploying on a shared server" (the exact Docker
  `--network host` backend + `nvm`-Node frontend + `CORS_EXTRA_ORIGINS`
  procedure used to run this app on the veritas server, where there's no
  system pip/venv and no passwordless sudo), and "Where everything lives"
  (UI URLs, project-folder layout, `.zip` download, trace files, report
  files); previously this was only ever explained ad hoc, not documented.

## 2026-08-03 (live 17-agent run against the real uploaded survey; RAG-permission bug fix)

- Deployed the web UI on the veritas server itself (not just accessed
  remotely from a local sandbox): FastAPI backend in a `python:3.11-slim`
  Docker container on `--network host` (so it reaches the host's Ollama at
  `localhost:11434` and is reachable over Tailscale on port 8100), React
  frontend via the server's `nvm`-installed Node on port 5180.
- `web/backend/main.py`: CORS origins are now `CORS_EXTRA_ORIGINS`
  (comma-separated env var) appended to the existing localhost defaults,
  so the UI can be reached at the server's Tailscale IP without hardcoding
  it into source.
- Uploaded the real LimeSurvey export (`limesurvey_survey_185662.lss`, the
  actual TrustRoute human-panel survey, not a synthetic stand-in) through
  `/api/surveys/parse`, confirmed the parser's documented best-effort
  behaviour (it surfaces every question row as a raw candidate for human
  curation, exactly as designed, not a bug), then created a new survey
  (`trustrouter-agent-panel-live-20260803`) with the six real DVS
  dimensions (Q, PT, V, IC, L, C) and their real definition text, both
  read directly out of the uploaded `.lss` XML rather than retyped from
  memory.
- Created all 17 agents from the `bsi-hawc-bwm` example roster's design
  (6 domain-persona roles x base/RAG on 6 distinct Ollama model families,
  plus the 5-agent independent-reviewer tier) through the real
  `POST /api/surveys/{id}/agents` endpoint, not by copying JSON files, so
  every agent's DID was freshly and correctly derived for this survey.
- Ran the panel for real against the server's Ollama and (where
  credentialed) Anthropic. Found and fixed a real bug in the process: see
  `diagnostics.md`, "Every RAG-enabled agent was silently skipped."

## 2026-08-02 (README rewrite + documentation-maintenance rule)

- Rewrote `README.md`: added a "How it works" pipeline diagram (Agent Card
  -> Agent -> provider -> instrument -> guardrails -> storage -> solvers ->
  reporting), an annotated full "Repository structure" tree (previously
  only directories were listed, not the runtime-written files inside each
  agent's folder), and three "main files" reference tables (one each for
  `src/agentic_survey/`, `web/backend/`, `web/frontend/src/`) giving a
  one-line purpose for every source file in the repo. Reorganized Quick
  start + Web UI setup + Remote-LLM mode under one "Setup" section.
- Added `.claude/rules/documentation-maintenance.md`: a standing rule that
  any change to a file/endpoint/workflow described in `README.md` updates
  the relevant README section in the same change, and that any change
  worth a commit gets a `changelog.md` entry (with a `diagnostics.md`
  entry too, if it was a bug fix). Written after noticing this README had
  drifted: it described "Quick start" and "Web UI" as separate,
  loosely-connected sections with no full file-level reference, even
  though the repo had grown to 30+ source files across three languages.

## 2026-08-02 (LLM-endpoint settings)

- Added a runtime-configurable LLM endpoint: `GET/PUT /api/settings/llm` and
  a `GET /api/settings/llm/test` connectivity check, backed by
  `web/backend/routers/settings.py` and a new Settings page in the web UI.
  Previously switching between a local Ollama instance and the veritas
  server meant editing `.env`/`OLLAMA_BASE_URL` and restarting the backend
  process; now it's a preset button (Local / Veritas server (Tailscale) /
  Custom) plus Test connection and Save, persisted to
  `web/backend/data/llm_settings.json` (gitignored, machine-specific) and
  restored on the next backend start.
- `agentic_survey.providers.reset_provider()`: the provider registry cached
  the `ollama` provider instance (and its `base_url`) for the life of the
  process, so a long-lived web backend could never actually pick up a
  changed `OLLAMA_BASE_URL` after the first run. The settings endpoint now
  clears the cache after writing the new value so the very next survey run
  uses it.
- Verified end to end against the real veritas server over Tailscale (not
  mocked): saved the veritas-server preset, ran a live single-agent
  `mistral:7b` survey through it from this endpoint, confirmed the run
  completed, and confirmed the resulting chart rendered correctly in the
  browser. See `diagnostics.md` for a real chart-rendering bug this same
  run surfaced.

## 2026-08-02 (web UI)

- Web UI MVP: FastAPI backend (`web/backend/`) + React/Vite frontend
  (`web/frontend/`), kept as a separate layer on top of `agentic_survey`
  since this UI is intended to grow into its own product. Survey
  create/list/delete, document-upload parsing into candidate criteria
  (structured Markdown, LimeSurvey `.lss`, best-effort PDF/DOCX), Agent
  Card create/edit/delete through a form, background survey runs with
  status polling, results view (weight tables, charts, rendered report),
  per-agent trace viewer (filled survey, reasoning, exact prompt, parsed
  conversation log), `.zip` download.
- Verified end to end in a real headless-Chromium browser (Playwright),
  not just via curl: the full create-survey -> add-agent -> run ->
  paste-manual-response -> re-run -> view-results loop, including the
  exact "re-run after pasting, same long-lived server process" scenario
  that surfaced the sample-index bug described in `diagnostics.md`.
- Fixed during that verification: the manual provider's sample-index
  tracking (a module-level counter assumed the process restarts between
  runs, which is true for the CLI but not for the web backend) and the
  run-status classification (a survey where every agent is legitimately
  awaiting a manual paste was reported as `error` instead of a distinct
  `pending_manual` status). See `diagnostics.md` for both.
- Confirmed real, remote LLM calls flow correctly through the whole stack
  by exercising the existing `bsi-hawc-bwm` example survey's live 17-agent
  roster through the new `/api/surveys/{id}/agents` endpoint.

## 2026-08-02

- Full trace and consolidated output per agent: every provider's exact
  outgoing prompt is now logged (`prompt.md`), RAG retrieval is logged as a
  discrete tool-call event in `conversation.jsonl`, and each agent gets a
  single human-readable `filled_survey.md` (role/model/DID/RAG header,
  Best/Worst summary table, full comparison tables and reasoning per
  sample) instead of needing `samples/*.json` and `conversation.jsonl` open
  side by side.
- Confirmed remote-LLM mode: the app can run entirely on a local machine
  while calling the veritas server's Ollama instance over Tailscale
  (`OLLAMA_BASE_URL=http://<tailscale-ip>:11434`); the Bayesian solve stays
  local and fast regardless of where the LLM calls go.
- Copied and curated VERITAS's project-wide `.claude/rules/` into this repo
  (gitops, file-read-write, software-directory-structure-guide,
  writing-style, aboutme), dropping the paper/literature-specific rules
  that don't apply to a software tool repo, and wrote this project's own
  `project-details.md`.

## 2026-08-02 (earlier)

- Agent Card redesign: agents are now spawned from a single portable JSON
  file (DID, role, model, RAG, sampling, permissions, guardrails,
  environment) instead of split YAML config + a runtime-generated DID.
  Real `did:key` identity (Ed25519, W3C Verifiable Credentials), ported from
  project-cogtwins's verified `identity.py` pattern.
- Added a `manual` provider for models with no API (Gemini/GPT web chat):
  writes the exact prompt to paste, waits for the pasted reply, resumes
  across process restarts without re-asking answered samples.
- Permissions (`data_scopes`, `allowed_providers`) enforced, not just
  documented.
- Migrated the example `bsi-hawc-bwm` survey's roster to 17 agents: 6
  domain-persona roles (BIM coordinator, compliance officer, structural
  engineer, project manager, blockchain engineer, data engineer) each bound
  to one of 6 diverse Ollama model families (Qwen, Gemma, Llama, Mistral,
  DeepSeek, Phi), plus a 5-agent "independent reviewer" cross-check tier
  (Claude Opus/Sonnet/Haiku, manual Gemini/GPT).
- Live end-to-end validation on the veritas server (real LLM calls, not
  mocked) surfaced and fixed three real bugs; see `diagnostics.md`.

## 2026-08-01

- Initial release: config-driven agents (YAML at this point), provider
  abstraction (Ollama/Anthropic/OpenAI/OpenRouter), BWM instrument,
  guardrails (schema validation, retry, repeated sampling), classical and
  Bayesian BWM solvers ported from `bsi-survey-app` and verified against the
  original authors' reference implementations, Docker deployment, initial
  `bsi-hawc-bwm` example survey.
