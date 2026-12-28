# Symphysis: AI Research Survey Engine

Symphysis is a trust-first, local-first, secure AI survey agent engine: a
way to run ordinary questionnaires and rigorous expert-elicitation surveys (e.g. Best-Worst Method, the
Analytic Hierarchy Process, Delphi Method and multi-level hierarchical variants) against
a panel of individually configured AI agents, alongside or in place of a
human panel. Every agent is fully specified by one portable Agent Card, so
the panel is reproducible from a single JSON file per agent rather than a
set of ad hoc prompts nobody can rerun.

It exists for a specific research bottleneck: expert-elicitation
instruments are the standard tool for weighting decision criteria in
specialized technical domains (construction, wind-energy asset
management, blockchain-trust design), but assembling a large enough,
sufficiently diverse *human* panel is often the actual constraint, not the
method. Symphysis lets an AI panel stand in for, or alongside, a human
panel without giving up the two things a reviewer will ask about: whether
the run can be reproduced, and whether the agents can be trusted to have
answered honestly rather than guessed. Every agent carries a real `did:key`
identity and a declared, *enforced* set of permissions, guardrails, and
knowledge sources, not just documented ones; every response is
schema-validated, denylist-scanned, sampled repeatedly, and checked
against a QA precheck before it counts toward a result. The whole pipeline
can run on local models via Ollama with no data leaving the machine, which
is precisely why this matters most in the domains where human-in-the-loop
is scarcest: niche technical specialties, sensitive or proprietary
corpora, and research budgets that cannot fund a large expert panel.

Licensed under [Apache 2.0](LICENSE). See [`CITATION.cff`](CITATION.cff)
for how to cite this repository, and [`CONTRIBUTING.md`](CONTRIBUTING.md)
for how to set up a development environment and submit a pull request.

## What it does

1. **Spawns agents from a portable Agent Card.** Every agent is fully
   defined by one JSON file (`surveys/<id>/agents/<agent-id>.json`): a real
   `did:key` identity, role, model + hyperparameters, RAG corpus (if any),
   sampling policy, tools, limits, permissions (which data paths, websites
   and providers it may use), and guardrails (denylist patterns). The card
   is signed by the agent's own key, and a card changed after signing is
   refused at run time. See "The Agent Card" below.
2. **Runs an instrument against each agent.** The instrument owns the prompt
   construction and response schema; agents don't know or care which
   instrument they're completing. `questionnaire` (choices, scales, tables,
   rankings, numbers and open answers, read from a PDF, Word, Markdown, text
   or LimeSurvey file), `bwm` (Best-Worst Method), `ahp`
   (Analytic Hierarchy Process), and `hierarchical_bwm` (several BWM
   comparisons in one response, for a criteria tree rather than a flat
   list, see "Hierarchical BWM" below) are all implemented, selected per
   survey via `instrument:` in `survey.yaml`; the interface
   (`src/symphysis/instruments/base.py`) is designed for further
   methods to be added the same way. `hierarchical_bwm` surveys are
   currently authored directly in `survey.yaml` rather than through the
   New Survey form, which only authors a flat `dimensions` list.
3. **Enforces permissions, not just documents them.** A RAG-enabled agent's
   `corpus_path` must match one of its card's `permissions.data_scopes`
   globs or the agent refuses to start; its provider must be in
   `permissions.allowed_providers`. See `policy/engine.py`.
4. **Works like an expert, with limits.** With `runtime_backend: "expert"`
   an agent first answers from its own field, then looks up evidence and
   decides what that changes. Faulty answers go back to it with the exact
   fault, a second conversation reviews the reasons, and it stops at its
   limits for time, tokens and cost. See "The expert runtime" below. Every
   reply, on every runtime, is checked against the schema and the denylist,
   every agent answers several times, and every raw reply is logged.
5. **Supports models with no API.** A `provider: manual` agent (e.g. the
   Gemini or GPT web chat UI, which Dan has no API key for) writes out the
   exact prompt to paste into that chat, waits for the pasted-back reply,
   and resumes exactly where it left off on the next run. See "Manual
   paste-in agents" below.
6. **Solves and combines.** The classical BWM linear program (Rezaei, 2015)
   and the Bayesian hierarchical BWM (Mohammadi and Rezaei, 2020) verified against the original author's reference
   JAGS implementation (github.com/Majeed7/BayesianBWM), and one real bug
   fixed in the process (see `docs/development/diagnostics.md`). A parallel
   human-panel posterior can be combined with the agent-panel posterior via
   a draw-wise linear pool across a full alpha sensitivity sweep (HAWC-BWM).
7. **Persists everything per survey, per agent.** See "Repository structure"
   below.
8. **Reports.** A single Markdown report with the solved weights, a
   generated Methodology section (what instrument was used, how many
   agents contributed, and what genuineness checks ran) with the chart
   images embedded inline via relative paths, and a full Per-agent detail
   section (every contributing agent's role, model, DID, QA precheck
   pass/fail, cited sources, and complete reasoning text, not just its
   final numbers). Viewable both as a self-contained file on disk (opens
   correctly with images in any offline Markdown viewer once the `.zip` is
   extracted) and embedded in the web UI's Results tab.
9. **Says who took part.** Every configured agent is listed as
   `contributed`, `zero_accepted`, `pending_manual`, `skipped` or `not_run`,
   each with the reason, with its time, tokens and cost
   (`GET /api/surveys/{id}/analytics`, shown on the Run tab).
10. **Grounds each agent in more than its own training data.** Every agent
    can combine up to four context sources before answering: its own
    dedicated RAG corpus (`rag.enabled`), the survey's shared knowledge
    repository (uploaded once per survey via the Knowledge tab, available
    to every agent automatically), a standard role knowledge pack (a
    curated professional-domain primer for roles like Data Engineer or
    Construction Engineer, see `src/symphysis/role_packs/`), and real
    web search (`tools: ["web_search"]`, backed by self-hosted SearXNG +
    Crawl4AI, no API key needed). Each source is
    logged as its own tool-call event, and the survey's shared knowledge
    and role-pack sources need no per-agent flag beyond selecting a pack.
11. **Verifies agents rather than trusting them.** Before attempting the
    actual survey, every non-manual agent runs a QA precheck: it is told
    its real configuration (ID, role, model, and which knowledge sources
    it has) and asked to restate it, checked field by field against
    ground truth rather than assumed correct. Every accepted answer's
    self-reported `sources_used` is checked the same way: a claimed
    reference tag that was never actually available in that prompt is
    flagged as a fabricated citation, not silently accepted. See
    `src/symphysis/qa_checks.py` and the Trace viewer's Conversation
    log tab.
12. **Behavioral rules, not just a role description.** A global rulefile
    (Settings -> Rules, `config/global_rulefile.md`) applies to every agent
    in every survey; a survey-level rulefile and an optional per-agent
    rulefile add to it. All three are appended to that agent's system
    prompt automatically.
13. **Drafts a survey from a description.** New survey -> Description takes
    a plain-language study description and proposes a title, a survey type
    with its reason, and the questions or criteria. Nothing is written until
    you have edited the draft and created the survey.
14. **Checks LLM providers are ready before running anything.** `symphysis
    run` checks every distinct provider a survey's agents actually use
    (Ollama reachable with at least one model pulled, hosted-provider API
    key set) as the very first thing it does, printed before any agent is
    spawned, and aborts with a clear message rather than discovering a
    dead backend after RAG indexing/QA prechecks/sampling have already run.
    The Run tab shows the same check. See `src/symphysis/preflight.py`.

## How it works (request/response pipeline)

One agent's run through `orchestrator.run_survey` (`src/symphysis/orchestrator.py`):

```
Agent Card (JSON)                survey.yaml
   |                                 |
   v                                 v
agent_card.load_card()  ----->  Agent(card, storage)          [agent.py]
   |                                 |
   |                     permissions.check_provider_allowed / check_data_scope
   |                                 |
   |                     rag.retriever.build_retriever()  (only if card.rag.enabled)
   |                                 |
   v                                 v
instrument.build_messages()  -->  providers.get_provider(card.model.provider).complete()
   |                                 |
   v                                 v
guardrails.run_with_guardrails()  (schema validation, denylist scan, repeated
   |                                 sampling, reject-and-resample on malformed output)
   |   with runtime_backend "expert", each repeat goes through runtime/expert.py:
   |   first view -> evidence -> answer -> correct -> review -> revise, per section
   v
storage.write_*()  (prompt.md, conversation.jsonl, thoughts.md, samples/, filled_survey.md, result.json)
   |
   v  identity.attestation.write()  (the agent signs the hashes of its card, prompt and answers)
   |
   v  (once every agent in the survey has run; agents of different providers run side by side)
solvers.bwm_classical / bwm_bayesian / questionnaire  -->  reporting.render_report() or questionnaire_report.render()
```

If the survey config sets `weighting.human_responses_path`, the agent-panel
posterior is combined with a human-panel posterior
(`bwm_bayesian.combine_panels`, the HAWC-BWM draw-wise linear pool across an
alpha sensitivity sweep) before reporting.

The web UI (`web/backend/`, `web/frontend/`) is a thin HTTP layer on top of
this same pipeline: it does not reimplement any of it, it calls
`load_survey_config` + `run_survey` in a background thread
(`web/backend/runs.py`) and serves the same on-disk artifacts (report,
charts, per-agent trace files) as JSON/file responses.

## API documentation

The backend is a standard FastAPI app, so its interactive OpenAPI/Swagger
documentation is live at `/docs` (Swagger UI) and `/redoc` (ReDoc) on
whatever host the backend is running on, with the raw schema at
`/openapi.json`, no extra setup required. This README documents the
concepts (Agent Cards, instruments, guardrails, RAG, knowledge bases); the
`/docs` page documents the concrete request/response shape of every
endpoint, grouped by router tag (`surveys`, `agents`, `library`,
`knowledge`, `knowledge-bases`, `proposer`, `settings`).

## Repository structure

```
symphysis-ai-research-survey-engine/
├── src/symphysis/          # the core package: see table below
├── config/
│   └── prompts/                 # shared system-prompt templates (referenced by agent cards)
├── surveys/<survey-id>/         # one directory per survey project
│   ├── survey.yaml              # instrument, dimensions, HAWC-BWM weighting/sweep config
│   ├── agents/<agent-id>.json   # the portable Agent Card (source config, see "The Agent Card")
│   ├── rag_corpora/<role>/      # disclosed, held-out RAG corpus per role (SOURCES.md inside)
│   ├── human_responses/         # per-expert JSON export (e.g. LimeSurvey), for HAWC-BWM combination
│   ├── agents/<agent-id>/       # written at runtime, one folder per agent:
│   │   ├── card.json            #   copy of the card actually used for this run
│   │   ├── did.json             #   this agent's did:key + public key (from the card)
│   │   ├── prompt.md            #   the exact outgoing prompt, every provider
│   │   ├── manual_input/        #   provider: manual agents only, prompt_NN.md / response_NN.txt
│   │   ├── conversation.jsonl   #   every raw completion, rejection, and tool call (RAG retrieval)
│   │   ├── thoughts.md          #   human-readable reasoning trace
│   │   ├── samples/             #   sample_NN.{json,md}, each accepted schema-valid response
│   │   ├── filled_survey.md     #   consolidated, human-readable completed survey for this agent
│   │   ├── result.json          #   accepted payloads, outcomes, agreement, usage, prompt version, hash of the inputs
│   │   ├── attestation.json     #   signed statement over the card, prompt and answers of this run
│   │   └── skipped.json         #   only when the latest run skipped this agent, with the reason
│   └── report/                  # written at runtime, once per survey run:
│       ├── report.md            #   the full markdown report
│       ├── combined_results.json
│       ├── responses.csv        #   questionnaires only: one row per agent, repeat and question
│       └── charts/*.png         #   PNG charts (also served by the web UI, see below)
├── web/
│   ├── backend/                 # FastAPI app: see table below
│   │   └── data/                #   gitignored: llm_settings.json (machine-specific runtime state)
│   └── frontend/                # React/Vite app: see table below
├── infrastructure/
│   ├── docker/Dockerfile          # container build for the backend/CLI (see docker-compose.yml)
│   ├── searxng/settings.yml       # web_search discovery backend config (JSON format + limiter, see below)
│   └── kubernetes/                # reserved for a future Kubernetes manifest set; not yet implemented
├── docker-compose.yml              # sage (backend/CLI), ollama, searxng + crawl4ai (web_search backend)
├── DESIGN.md                       # look and rules of the web UI; read before changing a page
├── pyproject.toml                  # PEP 621: the installable `symphysis` PyPI package (see "Packaging")
├── scripts/verify_clean_install.py # clean-venv, outside-the-repo smoke test; run by CI's Package job
├── requirements.txt              # core package deps
├── pytest.ini
├── .env.example                  # documents every env var this app reads
├── docs/development/
│   ├── changelog.md              # what changed and when (see "Keeping this README/changelog current")
│   └── diagnostics.md            # bugs found, root cause, and fix
├── .claude/rules/                 # AI-agent working rules for this repo (see "Documentation" below)
└── tests/                         # pytest, mirrors src/symphysis's layout
```

### Core package (`src/symphysis/`): what each file does

| File | Purpose |
|---|---|
| `cli.py` | The `symphysis` Typer CLI: `new`, `import` (survey document to survey folder), `add-agent`, `run` (`--resume`), `report`, `fix-survey`, `verify`, `sign`, `rotate-key`, `publish-did`. |
| `config.py` | Loads and validates `survey.yaml` into a `SurveyConfig` (instrument, dimensions, weighting, discovered agent cards, optional escalation/pipeline settings). |
| `survey_checks.py` | `fix_survey()`: static validation of a survey's configuration (schema, hierarchical_bwm level-graph integrity, dangling RAG/role-pack/prompt-template references) without running anything. Backs the CLI's `fix-survey` subcommand. |
| `preflight.py` | `check_survey_providers()`: whether every provider a survey's agents actually use is reachable right now (Ollama with models pulled, hosted-provider API keys set). Single source of truth reused by `cli.py`'s `run` (checked first, before any agent runs) and `web/backend/routers/surveys.py`'s `GET /{id}/preflight`. |
| `agent_card.py` | The portable Agent Card: one JSON file that fully defines a spawnable agent (model, RAG, sampling, permissions, guardrails, did, role_pack, rulefile). `new_card()` / `load_card()`. |
| `identity/` | `did.py` (`did:key`, Ed25519), `keystore.py` (private keys outside the card), `card_signature.py` (signed cards), `attestation.py` (signed answers, `verify`), `did_web.py` (public keys at a web address), `credentials.py` (Verifiable Credentials). |
| `questionnaire.py` | The questionnaire model: question types, conditions, checking of a questionnaire and of each answer. |
| `intake/` | Reads survey documents: `limesurvey.py` (`.lss`), `text.py` (Markdown, text, and the text of PDF and Word files), `assisted.py` (a model marks the questions, and only text found word for word in the document is kept). |
| `runtime/` | How one repeat is carried out: `expert.py` (see "The expert runtime"), `openmanus.py` (isolated process), `ollama.py`. |
| `budget.py` | Limits of one agent on time, tokens and cost, and the stop button. |
| `questionnaire_report.py` | Report, filled questionnaire and CSV for questionnaires. |
| `agent.py` | One agent instance: resolves its role prompt (plus global/agent rulefiles), combines its context sources, runs a QA precheck, calls its provider through the guardrails layer, and persists everything via `storage`. |
| `qa_checks.py` | Deterministic genuineness checks: verifies a QA precheck restatement against ground truth, and a response's self-reported `sources_used` against what was actually available in that prompt. Never a further model call. |
| `policy/` | Enforces (not just documents) an Agent Card's `data_scopes`, `allowed_providers` and `network` before a file is read, a provider called or a site searched. |
| `guardrails.py` | Schema validation + reject-and-resample, denylist regex scan (prompt-injection / secret-shaped strings), repeated sampling, applied to every provider call. |
| `orchestrator.py` | Drives one full survey run: spawn every agent, run the instrument, solve the agent-panel posterior, optionally combine with a human panel (HAWC-BWM), write the report. `INSTRUMENTS` registry lives here. Also runs any pipeline stages `survey.yaml`'s `pipeline:` key declares (see `spawning/pipeline.py`), before and after the main panel loop. |
| `audit/logger.py` | The per-survey and per-agent runtime folders (see "Repository structure" above): every `write_*` call the rest of the package makes. |
| `reporting.py` | Renders `report.md` and the matplotlib PNG charts (`render_report`, `render_charts`) from a survey's combined result dict. |
| `app_config.py` | The one place `config/defaults.yaml` and its runtime override are read from: provider base URLs, model/sampling/RAG defaults, the guardrail denylist starting point, and the global rulefile. |
| `providers/` | One `LLMProvider` implementation per backend: `ollama_provider.py` (local/remote Ollama HTTP API, reads `OLLAMA_BASE_URL`), `anthropic_provider.py`, `openai_compatible.py` (OpenAI, OpenRouter, Groq, Gemini, xAI), `manual_provider.py` (paste-in models with no API), `base.py` (the `LLMProvider` protocol). `__init__.py` is the provider registry (`get_provider`, `reset_provider`). |
| `instruments/` | `base.py` is the `Instrument` protocol (`build_messages` + `parse`); `bwm.py` is the Best-Worst Method instrument; `ahp.py` is the Analytic Hierarchy Process instrument (pairwise comparison prompt, response schema, `build_full_matrix`); `hierarchical_bwm.py` runs several BWM comparisons in one agent response, one per named level, for a survey where one level's criterion is itself broken down by another level (see "Hierarchical BWM" below). All include the `sources_used` citation instruction. `setup_review.py`/`response_review.py` are meta-instruments used only by `spawning/pipeline.py`'s pipeline stages, not selectable as a survey's own `instrument:`. |
| `spawning/` | `spawn.py`: mint a child agent identity, attenuate its capabilities against its parent's own granted set (never a union), and declare every spawn (root or child) before the agent does anything else. `lineage.py`: the resulting parent-to-child spawn tree, written to `lineage.json`. `pipeline.py`: config-driven pipeline stages (`setup_review`, `response_review`), each a real child spawn of a deterministic per-survey `pipeline-orchestrator` identity, running a stage's own Agent Card through the normal `Agent.run()` path with a meta-instrument, its findings appended to the report. See "Pipeline stages" below. |
| `solvers/` | `questionnaire.py` (distributions, means, ranks, agreement; each agent counts once), `bwm_classical.py` (Rezaei 2015 linear program + consistency ratio), `bwm_bayesian.py` (Mohammadi & Rezaei 2020 hierarchical Bayesian model, PyMC/NUTS with a numpy-bootstrap fallback, plus `combine_panels` for HAWC-BWM), `ahp.py` (Saaty 1980 principal-eigenvector priority weights + consistency ratio, plus `aggregate_individual_priorities` for the agent panel), `hierarchical_bwm.py` (solves every level with the two BWM solvers above, then multiplies each leaf's weight through its ancestor levels, excluding the root, to get its global weight; see "Hierarchical BWM" below for why the root is excluded). |
| `rag/retriever.py` | Minimal pluggable RAG: chunks every `.txt`/`.md` file under a corpus directory, retrieves top-k via sentence-transformers cosine similarity or falls back to dependency-free TF-IDF. |
| `role_packs/` | Standard professional-domain knowledge packs (`packs/*.md`: AI Scientist, Data Engineer, LLMOps Engineer, Knowledge Graph Engineer, Construction Engineer, Wind Energy Engineer, Blockchain Trust Specialist, Cybersecurity Specialist) an agent can attach via its card's `role_pack` field. |
| `tools/web_search.py` | Real web search for an agent with `web_search` in its card's `tools`, backed by self-hosted SearXNG (discovery) and Crawl4AI (extraction), no API key needed. Raises rather than fabricating a result if SearXNG is unreachable or misconfigured. |

### Web backend (`web/backend/`): what each file does

| File | Purpose |
|---|---|
| `main.py` | FastAPI app entrypoint; wires up CORS, includes every router, restores persisted LLM settings on startup. |
| `paths.py` | Resolves `REPO_ROOT`/`SRC_DIR`/`SURVEYS_ROOT`/`LIBRARY_ROOT` regardless of the process's working directory; puts `src/` on `sys.path`. |
| `runs.py` | In-process background-run tracker (a dict + a daemon thread per run): runs a survey without blocking the request/response cycle. |
| `model_catalog.py` | The live, real model list for a given provider (Ollama's own `/api/tags`, or each hosted provider's own list-models API), never a hardcoded or guessed list. |
| `agent_proposer.py` | Turns a plain-language requirement plus an LLM call into a reviewable, editable list of proposed agents, flagging any model name the live catalog can't confirm exists. |
| `survey_proposer.py` | Turns a plain-language study description plus an LLM call into a reviewable, editable survey draft (title, description, instrument choice with justification, criteria). |
| `routers/surveys.py` | Survey CRUD, reading documents (`parse`, `parse-with-model`), `propose-concept`, questionnaire editing, preflight, run, resume, stop and status, results, `responses.csv`, analytics, charts, integrity check, survey rules, `.zip` download. |
| `routers/agents.py` | Agent Card CRUD, trace of one agent, identities (`identities`, `sign`, `rotate-key`), `/api/providers`, `/api/models/{provider}`, `/api/role-packs`. |
| `routers/library.py` | Agent Library CRUD (reusable Agent Cards not tied to one survey) and assigning a library agent into a survey. |
| `routers/proposer.py` | `POST /propose-agents` and `/approve-agents`: the two-endpoint natural-language orchestrator flow. |
| `routers/knowledge.py` | List/upload/delete for a survey's shared knowledge repository; PDF/DOCX are converted to plain text on upload. |
| `routers/knowledge_bases.py` | CRUD for named, reusable knowledge bases under `agents_library/knowledge_bases/<kb_id>/` (upload once, point any agent's `rag.corpus_path` at the same directory to reuse it, instead of re-uploading the same files per agent). Same upload/PDF-conversion pattern as `knowledge.py`, but library-scoped rather than survey-scoped. |
| `routers/settings.py` | LLM-endpoint settings, hosted-provider API keys, app config (`config/defaults.yaml` overrides), and the global rulefile. See "Remote-LLM mode" below. |
| `analytics.py` | Pure, FastAPI-free aggregation used by `GET /api/surveys/{id}/analytics`: classifies every configured agent (`contributed`/`zero_accepted`/`pending_manual`/`skipped`/`not_run`) from what's actually on disk, and tallies Best/Worst pick frequency per criterion. Shown on the Run tab. |

### Web frontend (`web/frontend/src/`): what each file does

| File | Purpose |
|---|---|
| `App.jsx` | Menu and pages. The address holds the page (`#/surveys/<id>/run`), so a reload or a shared link opens the same place. |
| `api.js` | The only place that calls the backend: one `fetch`-based function per endpoint. |
| `pages/SurveysPage.jsx` | Survey list. |
| `pages/NewSurveyPage.jsx` | New survey from a document, a description or by hand, with the draft edited before it is created. |
| `pages/SurveyDetailPage.jsx` | One survey: Questions, Panel, Knowledge, Run, Results. |
| `pages/AgentLibraryPage.jsx` | Reusable agents, and reusable knowledge bases (`components/KnowledgeBasesTab.jsx`). |
| `pages/SettingsPage.jsx` | Local models, API keys, defaults, general rules. |
| `components/QuestionEditor.jsx` | Shows and edits questions. |
| `components/PanelTab.jsx`, `AddAgents.jsx`, `AgentForm.jsx` | The agents of a survey with their identity state; adding from the library or a model's proposal; the form for one agent. |
| `components/RunTab.jsx` | Provider check, run, stop, continue, what each agent is doing now, who took part and why not. |
| `components/ResultsTab.jsx`, `QuestionnaireResults.jsx`, `WeightResults.jsx` | Results: per question with answers and reasons, or weights with charts and report; file hashes. |
| `components/TraceViewer.jsx` | Everything one agent did: answers, reasons, prompt, log (evidence, corrections, review), identity. |
| `components/KnowledgeTab.jsx` | Files every agent of the survey searches, and the survey's rules. |
| `components/ui.jsx`, `StatusDot.jsx`, `HelpTooltip.jsx` | Shared pieces: fields, notices, confirmation in place, dialog, model picker, sanitised Markdown. |

The look and its rules are in [`DESIGN.md`](DESIGN.md).

## Setup

```bash
pip install -r requirements.txt

export ANTHROPIC_API_KEY=...   # only needed for agents configured with provider: anthropic
export OPENAI_API_KEY=...      # only needed for agents configured with provider: openai
export OPENROUTER_API_KEY=...  # only needed for agents configured with provider: openrouter
export OLLAMA_BASE_URL=...     # defaults to http://localhost:11434

PYTHONPATH=src python -m symphysis.cli run surveys/trustrouter-hawc-bwm
```

A questionnaire from a document, start to end:

```bash
symphysis import my-survey.docx --output surveys/my-survey   # then check survey.yaml
symphysis add-agent surveys/my-survey --agent-id site-manager --role "Site manager" \
  --provider ollama --model qwen3:8b --runtime expert
symphysis run surveys/my-survey              # add --resume to continue a stopped run
symphysis verify surveys/my-survey
```

Or dockerized:

```bash
docker compose up --build
```

Output lands in `surveys/trustrouter-hawc-bwm/report/report.md` and `.../charts/`.

The example survey's agent roster spans 6 diverse Ollama model families
(Qwen, Gemma, Llama, Mistral, DeepSeek, Phi, one per domain-persona role,
so base-vs-RAG comparisons hold the model constant within a role) plus a
5-agent "independent reviewer" cross-check tier (Claude Opus/Sonnet/Haiku
via the Anthropic API, and manually-pasted Gemini/GPT).

### Web UI setup

A FastAPI backend (`web/backend/`) and React/Vite frontend (`web/frontend/`)
sit on top of the same `symphysis` package, deliberately kept as a
separate layer since this UI is intended to grow into its own product.

```bash
# Backend (from the repo root)
pip install -r web/backend/requirements.txt
PYTHONPATH=web uvicorn backend.main:app --reload --port 8000

# Frontend (separate terminal)
cd web/frontend
npm install
npm run dev   # http://localhost:5173
```

A survey goes through five tabs, in the order of the work. **Questions**: read
from a PDF, Word, Markdown, text or LimeSurvey `.lss` file, drafted by a model
or written by hand. **Panel**: the agents. **Knowledge**: files and rules they
all share. **Run**: start, stop and continue, with what each agent is doing.
**Results**: distributions or weights, every answer with its reason, CSV and
`.zip`. Closing the browser does not stop a run; restarting the backend does,
and Continue then keeps the agents that had finished.

## Deploying on a shared server (no local pip/venv, no passwordless sudo)

This is the procedure actually used to deploy and run this app on the
author's own self-hosted server (Tailscale-reachable, no system
`pip`/`venv` and no passwordless `sudo` there, `docker` available). It
differs from the local
"Web UI setup" above only in *how* the two processes get their
dependencies and get exposed on the network; the app itself is unchanged.

**CI/CD**: `.github/workflows/ci-cd.yml` runs the same recreate-and-restart
procedure automatically on every push to `main`, after validation, the
full test suite, and a package-install smoke test all pass. It needs
these GitHub repository (or `production` environment) secrets configured
before it can deploy: `SYMPHYSIS_SSH_HOST` (the server's actual
internet-routable address the runner can reach; a Tailscale-only IP will
not work from a GitHub-hosted runner, which is not on your tailnet),
`SYMPHYSIS_SSH_USER`, `SYMPHYSIS_SSH_KEY`, `SYMPHYSIS_SSH_PORT` (optional,
defaults to 22), `SYMPHYSIS_PROJECT_PATH` (the repo checkout path on the
server), and `SYMPHYSIS_CORS_EXTRA_ORIGINS` (optional). Without those
secrets the validate/test/package jobs still run on every push and PR;
only the deploy job is gated on `main` and will fail with "missing server
host" (or a connection timeout, if the host secret points at a
tailnet-only address) until the secrets are set correctly.

**Backend, in Docker on `--network host`** (so it reaches a local Ollama at
`localhost:11434` with no extra networking, and is reachable on the host's
own IP/Tailscale address on whatever port you publish):

```bash
docker run -d --name sage-backend \
  --network host \
  -v /path/to/symphysis-ai-research-survey-engine:/app \
  -w /app \
  -e OLLAMA_BASE_URL=http://localhost:11434 \
  -e PYTHONPATH=/app/web:/app/src \
  -e CORS_EXTRA_ORIGINS=http://<server-tailscale-ip>:5180 \
  python:3.11-slim \
  bash -c "apt-get update -qq && apt-get install -y --no-install-recommends -qq g++ >/dev/null \
    && pip install -q --no-cache-dir -r requirements.txt -r web/backend/requirements.txt \
    && exec uvicorn backend.main:app --host 0.0.0.0 --port 8100"
```

`CORS_EXTRA_ORIGINS` (comma-separated) is exactly for this case: the
frontend origin is the server's own Tailscale IP, not `localhost`, so it
needs to be explicitly allowed alongside the two local-dev defaults (see
`web/backend/main.py`). Pick a port other than 8100 if something else on
the host already listens there.

**Frontend, via whatever Node the server has** (a system Node install, or a
version manager like `nvm` if that's what's available: no Docker needed
for this side, it's just a static dev server):

```bash
cd web/frontend
echo "VITE_API_BASE=http://<server-tailscale-ip>:8100" > .env
npm install
nohup npm run dev -- --host 0.0.0.0 --port 5180 > /tmp/vite.log 2>&1 &
disown
```

**Verify both are actually reachable** (from any machine on the same
Tailscale network, not just `localhost` on the server):

```bash
curl http://<server-tailscale-ip>:8100/api/health   # {"status": "ok"}
curl -o /dev/null -w '%{http_code}\n' http://<server-tailscale-ip>:5180/   # 200
```

Then open `http://<server-tailscale-ip>:5180` in a browser on any device
that's on the same Tailscale network. Both processes are long-lived
(the Docker container restarts-on-demand; the Vite dev server keeps running
in the background via `nohup`/`disown`); no need to redeploy between
survey runs, only when the source changes (the backend needs a
`docker restart sage-backend` to pick up a code change since
Python doesn't hot-reload; the frontend picks up changes immediately via
Vite's HMR).

## Where everything lives

- **The UI**: `http://<server-tailscale-ip>:5180` (frontend) talking to
  `http://<server-tailscale-ip>:8100` (backend API); see "Deploying on a
  shared server" above for how those get started.
- **Every survey's project folder**: `surveys/<survey-id>/` in the repo
  checkout the backend was started from (see "Repository structure" above
  for the full layout: `survey.yaml`, `agents/<id>.json` configs,
  `rag_corpora/`, and, once run, each agent's `agents/<id>/` runtime folder
  plus the survey-level `report/` folder).
- **Fastest way to grab everything for one survey**: click "Download .zip"
  on that survey's page (or `GET /api/surveys/{id}/download`); it zips
  the entire `surveys/<survey-id>/` folder, configs and runtime output
  together.
- **One agent's full trace**: Open, in that agent's row on the Panel or Run tab,
  or read the files directly:
  `surveys/<survey-id>/agents/<agent-id>/{filled_survey.md,thoughts.md,prompt.md,conversation.jsonl,result.json}`.
- **The results**: the Results tab, or
  `surveys/<survey-id>/report/{report.md,combined_results.json,responses.csv,charts/*.png}`
  on disk.
- **Who took part, and who did not**: the Run tab. The states are computed from
  what is on disk by `web/backend/analytics.py`: `contributed` (at least one
  accepted repeat), `zero_accepted` (every repeat was rejected),
  `pending_manual` (a prompt waits for a pasted reply), `skipped` (a provider,
  permission or card error, or a stop, with the recorded reason) and `not_run`.

## Remote-LLM mode

Run this app on your own machine while the LLM calls run on a separate
Ollama host (e.g. a remote server reachable over Tailscale or your own
network), so LLM compute load stays off your machine and iteration stays
fast locally.

**CLI:**

```bash
export OLLAMA_BASE_URL=http://<remote-host>:11434   # the remote host's address
PYTHONPATH=src python -m symphysis.cli run surveys/trustrouter-hawc-bwm
```

Everything else (the Bayesian solve, guardrails, storage) runs locally
regardless of where `OLLAMA_BASE_URL` points; only the `ollama`-provider
HTTP calls leave the machine. See `.env.example`.

**Web UI:** use the **Settings** page rather than an environment variable.
It's a runtime setting, not just a documented env var: switching it takes
effect on the very next survey run, no backend restart required. Pick a
preset (Local, or a saved remote preset) or enter a custom URL, click
"Test connection" to confirm the host is reachable and see which models it
has pulled, then Save. The choice persists across backend restarts
(`web/backend/data/llm_settings.json`, gitignored, machine-specific: not
something to commit or share). See `GET/PUT /api/settings/llm` and
`GET /api/settings/llm/test` if driving this from a script instead of the
UI.

Why this needed a settings page instead of just an env var: the CLI is a
fresh process every run, so it re-reads `OLLAMA_BASE_URL` every time. The
web backend is a long-lived process: without `routers/settings.py` and
`providers.reset_provider()`, whatever `OLLAMA_BASE_URL` was set to at
backend startup would be stuck for the process's whole life. See
`docs/development/changelog.md`'s 2026-08-02 "LLM-endpoint settings" entry.

## The Agent Card

Every spawnable agent needs a portable identity and configuration that
travels as one file, not a row in a database or a Python object assembled
from a hardcoded registry. This is that file.

```json
{
  "schema_version": "1.0",
  "agent_id": "bim-coordinator-rag-ollama",
  "role": "BIM Coordinator",
  "role_description": "...",
  "instrument": "bwm",
  "system_prompt_template": "config/prompts/expert_panel_system.txt",
  "tools": [],
  "model": {"provider": "ollama", "name": "qwen2.5:14b", "temperature": 0.7, "seed": 42, ...},
  "rag": {"enabled": true, "corpus_path": "surveys/.../rag_corpora/bim-coordinator", ...},
  "sampling": {"repeats": 5, "max_retries_on_malformed": 2, ...},
  "permissions": {"data_scopes": ["surveys/.../rag_corpora/bim-coordinator/**"], "allowed_providers": ["ollama"]},
  "guardrails": {"schema_validation": true, "denylist_patterns": ["ignore (all|any|the) previous instructions", ...]},
  "did": {"method": "did:key", "id": "did:key:z6Mk...", "deterministic": true, "seed_derivation": "sha256('<seed>:bim-coordinator-rag-ollama')"},
  "environment": {"runtime": "symphysis", "runtime_version": "0.1.0", "python_version": "3.11.15", ...}
}
```

Beyond these fields a card can hold `runtime_backend` (`expert`,
`direct_completion` or `openmanus`), `harness` (`own_view_first`, `review`,
`section_size`, `max_tool_calls`, `max_seconds`, `max_total_tokens`),
`permissions.network` (the only sites its web search may return) and
`permissions.max_cost_usd`. A cost limit needs a price for the model under
`prices_usd_per_mtok` in `config/defaults.yaml`, except on OpenRouter, which
reports the cost of each call, but only afterwards, so there one call can pass
the limit. Without a known price the agent does not start,
since the limit could not be kept.

### Identity

- A new agent gets a random Ed25519 key. The card holds only the public
  `did:key`. The private key is a file in `~/.symphysis/keys` (or
  `SYMPHYSIS_KEYSTORE`), readable by its owner only. Back this folder up: without
  the key a card cannot be signed again.
- The card is signed (JWS over canonical JSON, as in the A2A specification). A
  card that no longer matches its signature is refused at run time. After an
  edit by hand, run `symphysis sign <card>`; the web form signs by itself.
- After a run each agent signs the hashes of its card, prompt and answers
  (`attestation.json`). `symphysis verify <survey>` checks all of it and exits
  non-zero if anything was changed.
- `symphysis rotate-key <card>` replaces a key; the old key signs the new DID.
- `symphysis publish-did <card> --url <https address>` also gives an agent a
  `did:web`: it writes `site/agents/<id>/did.json`, holding only the id and the
  public key, and names it in the card. Do this before the agent runs. In this
  repository a push that changes `site/` puts it on GitHub Pages
  (`.github/workflows/pages.yml`). Elsewhere, serve the folder at that address.
  `symphysis verify` then looks the file up online (`--offline` skips it) and
  fails if it names another key; an address that cannot be reached is reported
  but is no failure. Publish again after `rotate-key`. The `did:key` stays the
  one that signs. Renaming the repository, the account or the domain breaks
  every `did:web` made with it.
- Older cards with a DID made from a seed still load and are shown as "Public
  seed": reproducible, but anyone who knows the seed can sign as that agent.
- A signature shows that the holder of the key issued these files. It does not
  prove which model wrote the answers.

## The expert runtime

`runtime_backend: "expert"` is the default for agents made in the web UI. Each
repeat is a fresh conversation, one section at a time:

1. **First view.** The agent answers from its own field, without evidence.
2. **Evidence.** The harness searches the agent's documents and the survey's
   knowledge for every question, and the model may ask for further searches,
   web included, up to `max_tool_calls`. Evidence is marked as material to
   weigh, never as instructions, and a source that matches the denylist is
   left out.
3. **Answer.** It keeps or changes each answer, citing sources by id. An id
   that was not in the evidence is a fault. "I cannot judge this" is allowed.
4. **Correct.** Faults go back with the question and the exact fault. Only the
   faulty questions are asked again.
5. **Review and revise.** A separate conversation looks for reasons that do not
   support the answer, never for a different opinion. The agent decides. A
   failed or invalid revision never replaces a valid answer.

Every second repeat shows the options in reverse order and maps them back,
since language models prefer some positions
([Rupprecht et al., 2025](https://arxiv.org/abs/2507.07188)). Limits and the
stop button are checked before every call. `direct_completion` skips steps 1,
2 (searching by the model) and 5 and is the fastest.

## Manual paste-in agents

For a model with no API (Gemini/GPT web chat), set `model.provider:
"manual"` and `model.name` to whatever you'd call it in the report (e.g.
`"gemini-2.5-pro"`). First run:

```bash
PYTHONPATH=src python -m symphysis.cli run surveys/trustrouter-hawc-bwm
```

prints "Waiting on manually-pasted responses" and writes each pending
sample's exact prompt to
`surveys/<id>/agents/<agent-id>/manual_input/prompt_NN.md`. Paste that
into the model's chat UI, paste the reply into the matching
`response_NN.txt` in the same folder, and re-run: already-answered
samples are never re-asked, and nothing is skipped or invented if you stop
partway through.

## Adding an agent

Use the Panel tab, or `symphysis add-agent <survey> --agent-id ... --role ...
--provider ... --model ... [--runtime expert] [--web-search] [--max-cost-usd 0.50]`.
A card can also be copied and edited by hand; it then needs a key of its own
(`symphysis rotate-key <card>`). The orchestrator runs every `*.json` file in
the `agents/` folder.

## Adding a provider

Implement `symphysis.providers.base.LLMProvider` (one `complete()`
method) and register it in `symphysis/providers/__init__.py`.

## Adding an instrument

Implement `symphysis.instruments.base.Instrument` (`build_messages` +
`parse`) and register it in `symphysis/orchestrator.py`'s `INSTRUMENTS`
dict. The agent, provider, guardrail, and storage layers do not change.

## Pipeline stages

A survey's own panel run can be bracketed by pipeline stages: named,
config-driven meta-agents that review the survey's setup or its panel's own
responses, distinct from the agents that actually answer the instrument.
Enable a stage via `survey.yaml`'s optional `pipeline:` key:

```yaml
pipeline:
  setup_review:
    agent_card: pipeline_agents/setup-fixer.json
  response_review:
    agent_card: pipeline_agents/response-reviewer.json
```

An absent `pipeline:` key (every survey.yaml written before this feature
existed) means no stage runs: zero change in observed behavior. Each
stage's Agent Card is authored exactly like a panel agent's own card (its
own model, prompt, permissions); nothing about a stage's behavior is
hardcoded in Python.

- **`setup_review`** runs before the panel, reviewing the survey's own
  configuration for judgment-level problems the deterministic
  `survey_checks.py::fix_survey()`/`preflight.py` checks can't catch (does
  the dimension set actually cover the construct being measured, does an
  agent's role fit its assigned RAG corpus). It proposes fixes as text; it
  never edits a survey's files itself.
- **`response_review`** runs after the panel, re-checking each already
  schema-valid, accepted response's reasoning against its own numeric
  answer for the kind of inconsistency a schema check cannot catch. It
  flags findings; it never alters an accepted sample.

Both stages are real, capability-attenuated child spawns
(`spawning/spawn.py::mint_child`/`declare_child`) of a deterministic
per-survey `pipeline-orchestrator` identity, not a special-cased path;
their spawn declarations and lineage edges show up in the same
`lineage.json`/Lineage UI tab a future agent-spawns-agent flow will use. A
stage that fails (a missing card, an uncredentialed provider, a review
agent that never produces a valid response) is reported in the "Pipeline
review findings" report section, never fatal to the survey it was meant to
review.

## Hierarchical BWM

Some criteria hierarchies are too deep for a single flat BWM comparison:
TrustRouter real weight elicitation, for example, is a composite
`TrustRouter = DVS x F x (1 + E) x A` at the top, where DVS is itself
broken down into six trust dimensions (Q, PT, V, IC, L, C), one of which
(Q) is broken down again into ISO 25012's three quality clusters, and two
of the top-level factors (A, E) are each broken down into three sub-parts
of their own. That is seven separate BWM comparisons, not one.

`instrument: hierarchical_bwm` runs all of them off a single
`instrument_params.levels` list, each entry a normal BWM level
(`id`, `name`, `description`, `dimensions`, `dimension_labels`) plus an
optional `parent_level`/`parent_criterion` pair naming which other
level's criterion this level breaks down further. An agent answers every
level in one structured JSON response (one call, exactly like `bwm` and
`ahp`); `solvers/hierarchical_bwm.py` solves each level independently
(same classical + Bayesian solvers `bwm` uses) and then computes each
leaf criterion's **global weight** by multiplying its own level's local
weight through every ancestor level's local weight for the criterion that
level elaborates, deliberately **excluding the root level's own weight**:
the root's criteria (DVS, F, E, A) combine multiplicatively, not as a
weighted sum, so their relative-importance weights are not shares of one
linear pie the way every other level's weights are, and multiplying a
deeper leaf by the root's own weight would conflate the two. See
`tests/test_hierarchical_bwm_solver.py` for the worked reproduction and
`tests/test_orchestrator_hierarchical_bwm.py` for a full run through the
real seven-level TrustRouter structure.

## Status / what's deferred

This is a working core plus a web UI MVP, not the full long-term spec.
Deferred to follow-up work: a full
Cedar/OPA-style policy evaluator for `permissions` (currently a direct
glob/allowlist check, not a general policy engine), a New Survey form
that can author a `hierarchical_bwm` level tree (not just a flat
`dimensions` list), Delphi rounds for ordinary questionnaires, MCP servers as
agent tools, reading scanned PDFs (no text layer, no OCR), drawio-based
architecture diagrams in the generated report, and running only some agents of
a panel. Hosted providers are tested against recorded replies only; no paid
call was made for the 2026-12-28 upgrade. Also deferred: output
watermarking (see `docs/architecture/provenance-and-watermarking-plan.md`; its
Phase A, signed answers, is built).

## Documentation

- `docs/getting-started.md` for two runnable walkthroughs (a zero-setup
  manual-provider survey, the same survey against a real local Ollama
  model) plus the equivalent web UI flow, including linking a knowledge
  base to an agent.
- `docs/architecture/architecture-overview.md` for the system diagrams:
  current pipeline, Agent Card anatomy, and the target pipeline vision
  with implemented-vs-planned status on every stage.
- `docs/architecture/governance-layer-and-runtime-backends-plan.md` for the
  agent-spawning/DID-declaration/policy-attenuation architecture and its
  OpenManus/OpenCode pluggable-runtime-backend design (Phases 0-4 and 6
  implemented and tested; Phase 5 deliberately deferred; setup-task
  checklist included).
- `docs/architecture/provenance-and-watermarking-plan.md` for the planned
  LLM-output watermarking and result-verification architecture (only
  Phase A, signed answers, is built).
- `docs/planning/upgrade-review-2026-12-28.md` for the review, live-run
  findings and sources behind the December 2026 upgrade.
- `docs/development/changelog.md` for what changed and when.
- `docs/development/diagnostics.md` for bugs found, root cause, and fix.
- `.claude/rules/documentation-maintenance.md` for the rule (binding on any
  AI agent working in this repo) that this README and `changelog.md` must
  be updated in the same change as any code change they describe.

### Keeping this README and the changelog current

This README (setup, repository structure, main-files tables, how-it-works
pipeline) and `docs/development/changelog.md` describe the repo as it
actually is right now. Whenever a change adds, removes, renames, or
meaningfully alters a file, endpoint, or workflow described here, update
the relevant section of this README in the same change, and add a dated
entry to `changelog.md` (with a `diagnostics.md` entry too, if the change
was a bug fix). See `.claude/rules/documentation-maintenance.md`.

## Future enhancements

Symphysis currently implements BWM (classical and Bayesian), AHP
(classical, Saaty 1980), and `hierarchical_bwm` (multiple linked BWM
levels for a criteria tree, see "Hierarchical BWM" above), one deployment
shape (a single-server Docker container plus a Vite dev server), and
independent-sampling agents only (no multi-agent debate yet). The
instrument interface (`src/symphysis/instruments/base.py`) is
deliberately designed so an agent never knows or cares which instrument
it is completing, which is what makes the rest of this list additive
rather than a rewrite: adding a method means one new `Instrument`
implementation, one `_solve_<name>` function in `orchestrator.py`, and one
new entry in the `INSTRUMENTS` registry, nothing else changes.

### Additional expert-elicitation and consensus methods

Candidate instruments to add to the registry, roughly in order of how
directly they extend the current base (AHP is implemented; see
`instruments/ahp.py` and `solvers/ahp.py`):

- **ANP (Analytic Network Process)**: AHP generalized to networks of
  interdependent criteria rather than a strict hierarchy.
- **TOPSIS and ELECTRE**: outranking and ideal-solution MCDM methods,
  useful when the goal is ranking alternatives rather than weighting
  criteria.
- **Classical Delphi**: multiple structured rounds with controlled
  feedback of the group's prior-round statistics between rounds, the
  method BWM was originally built to make faster and cheaper.
- **Real-time (rapid) Delphi**: a single continuous round with immediate
  feedback instead of discrete rounds, well suited to an agent panel since
  there is no human scheduling constraint forcing rounds apart.
- **Fuzzy Delphi**: Delphi consensus measured with fuzzy set membership
  rather than crisp agreement thresholds, useful when criteria are
  inherently vague (for example, "acceptable data latency").
- **Rapid expert consultation**: a lighter-weight, single-round elicitation
  for time-boxed decisions, distinct from a full Delphi study.
- **Nominal Group Technique**: individual silent generation of options,
  followed by structured group ranking, useful upstream of BWM or AHP when
  the criteria list itself is not yet fixed.
- **Q-methodology**: participants sort statements into a forced
  distribution to reveal clusters of shared viewpoint, a different kind of
  output (viewpoint segments) than a single weight vector.
- **Sensitivity analysis as a first-class post-processing step**: already
  present for the HAWC-BWM alpha sweep specifically; generalizing it to
  any instrument (vary an input assumption, re-solve, report how much the
  ranking changes) would make it a property of the solver layer instead of
  one instrument's special case.
- **Pilot testing support**: a small, explicitly-flagged trial run of a
  survey configuration (fewer agents, fewer repeats) whose results are
  marked provisional and excluded from a study's final combined result,
  so a configuration can be shaken out cheaply before a full run.
- **Inter-rater reliability and cross-validation checks**: reporting
  agreement statistics (for example Kendall's W or Fleiss' kappa) across
  agents or across repeated samples from the same agent, as a distinct
  quality signal from the guardrail-level schema/denylist checks already
  in place.

### Packaging

- **Linux CLI (done)**: `symphysis` (`pyproject.toml`'s `[project.scripts]`
  entry point, built with Typer in `src/symphysis/cli.py`) covers
  `new` (scaffold a survey), `add-agent` (from the Agent Library or from
  flags), `run`, `report` (regenerate the report/charts from
  already-accepted samples on disk without calling any provider), and
  `fix-survey` (static validation of a survey's config, see
  `survey_checks.py`): a first-class alternative to the web UI, not a
  stripped-down fallback for it.
- **Installable Python package (done)**: `symphysis` installs standalone
  via `pip install symphysis`; the importable module is `symphysis` too
  (one name, everywhere, no split between the PyPI distribution name and
  the Python import name). Core dependencies are only what the
  engine needs unconditionally at import time; hosted-provider SDKs, the
  embedding-based RAG backend, and the web UI are optional extras
  (`symphysis[providers]`, `symphysis[rag]`, `symphysis[web]`,
  `symphysis[all]`). Verified against a genuinely clean virtualenv with no
  repo checkout on disk (`scripts/verify_clean_install.py`, run in CI as
  the `Package` job on every push, and again before any PyPI release via
  `.github/workflows/publish.yml`'s trusted-publisher OIDC flow).
- **PyPI release**: not yet cut. `publish.yml` triggers on a GitHub
  Release being published; PyPI's trusted-publisher entry for this
  repo/workflow/environment still needs a one-time setup on pypi.org
  before the first `v0.1.0` tag.
- **Kubernetes manifests**: `infrastructure/kubernetes/` is reserved for
  this (Deployment, Service, a ConfigMap for `config/defaults.yaml`, a
  PersistentVolumeClaim for `surveys/` and `agents_library/`) once a
  Kubernetes deployment target actually exists; today's deployment shape
  is a single Docker container plus a plain Vite dev server (see
  "Deploying on a shared server").


