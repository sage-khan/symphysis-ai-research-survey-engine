# Symphysis Upgrade Review, 2026-12-28

What was wrong, what was done about it, how it did on real models, and what the sources say. The work items are in
`docs/TODO.md`; the changes are listed in `docs/development/changelog.md`.

## Findings in the Software and What Was Done

| Finding | Effect | Now |
|---|---|---|
| Only Best-Worst, AHP and choice-grid studies could run | An ordinary questionnaire could not be answered at all | `questionnaire` instrument with seven question types and conditions |
| Document upload read every LimeSurvey question as a criterion and dropped its options; PDF and Word were guessed line by line | Uploads had to be retyped | Readers in `intake/`, with real LimeSurvey types, Word numbering and tables, PDF layout, and a warning list |
| Private keys came from a seed printed in every card | Anyone could sign as any agent | Random keys outside the card, signed cards, signed answers, `verify`, key rotation |
| Cost limit, website list and agreement threshold were stored but never enforced | A limit that looked active did nothing | Enforced before every call, search and result |
| An agent was one prompt and one reply | No evidence search by the model, no correction with the exact fault, no second look | `expert` runtime |
| Agents ran one after another; a stopped run started over | Slow on hosted providers, work lost | One queue per provider, stop and continue |
| Editing an agent in the web form reset fields the form did not show | A study's settings changed silently | Fields that were not sent are kept |
| Model-written Markdown went into the page as raw HTML | A reply could run script in the page | Sanitised with DOMPurify |
| PDF or Word files uploaded as knowledge always failed | A missing import | Fixed and tested |
| Surveys with a dot in their id were listed but could not be opened | Older studies unreachable in the web UI | Fixed and tested |
| An agent cut off by a stop was reported as rejected by guardrails | Wrong reason in the participation list | Reported as stopped |

## Live Runs

Set-up: one six-question survey written for the test and read from a PDF, one invented note as shared knowledge ("11 of
40 loggers were off", so 27.5 %), two agents (instrumentation engineer on granite4.1:8b, quantity surveyor on qwen3:8b),
three repeats each, Ollama on the lab server. This is one small survey, enough to find faults and too small to rank
prompts or models.

All 36 repeats over six runs ended with a valid questionnaire (runs 5 and 6 were made for the speed comparison). The interesting question asks what percentage of *site
records* contain an error that matters, which the note does not measure.

| Run | Change | Engineer's estimates | Surveyor's estimates | Wall time |
|---|---|---|---|---|
| 1 | First version | 25, 20, 25 | 25, 25, 35 | 3 min 8 s |
| 2 | Prompt says evidence may not fit the question | 7, 25, 25 | 35, 35, 35 | 3 min 25 s |
| 3 | Evidence placed before the questions, rule for numbers | 25, 25, 25 | 25, 35, 30 | 3 min 10 s |
| 4 | Own view first, then evidence | 28, 7, 15 | 15, 25, 35 | 3 min 42 s |
| 5 | As run 4, both agents at once | 15, 7, 15 | 25, 27, 25 | 6 min 56 s |
| 6 | Direct mode, no first view and no review | 25, 25, 30 | 35, 15, 35 | 1 min 17 s |

- **Fault: anchoring.** The models stretched the 27.5 % of loggers to all site records. Wording did not cure it (runs 2
  and 3). Cause: any number in the context becomes the starting point.
- **Fix: order.** In run 4 the agent commits to its own answer before it sees evidence and then says what the evidence
  changes. Over runs 4 and 5, nine of twelve repeats kept their own number and three moved towards the note (7 to 28, 22 to
  27, 15 to 25). The engineer's estimates came out clearly lower than in runs 1 to 3; the surveyor's hardly differ. The log holds both answers, so a reader sees
  what the evidence did. Cost against run 3: 23 % more tokens for the engineer and 54 % for the surveyor, and about a fifth more time.
- **Still weak.** Repeats still quote the 27.5 % as support for a number it does not support. The reviewer finds false
  claims about sources but lets such reasons pass. Larger models should be tried before more prompt work.
- **Agreement moves either way.** From run 3 to runs 4 and 5 the engineer's agreement over repeats went from 0.67 to 0.53
  and 0.40, the surveyor's from 0.80 to 0.60 and 0.87. Three repeats are too few to read more into it.

## Speed

Same panel, same server, 2 agents with 3 repeats each:

| Way of working | Wall time | Calls | Tokens |
|---|---|---|---|
| Expert, one agent after the other (run 4) | 222 s | 61 | 150,751 |
| Expert, both agents at once (run 5) | 416 s | 60 | 151,604 |
| Direct, one agent after the other (run 6) | 77 s | 12 | 33,862 |

- **Two agents at once made a local server slower.** It keeps one model in memory, so two agents with different models
  force a reload at almost every call: after 20 calls, 238 of the engineer's 264 seconds had gone into loading. The
  default therefore stays at one agent per Ollama server, with agents of the same model next to each other. Raise
  `concurrency.ollama` only on a server that holds all models of the panel at once.
- **Parallel work pays off across providers**, and for hosted providers (4 agents at once by default). That is covered by
  tests, not by a timed run, since no hosted key was used.
- **Direct mode takes about a third of the time** and a quarter of the tokens. It suits long questionnaires and pilots,
  without the first view and the review.

## What the Sources Say, and What Was Taken From Them

- **Option order.** [Rupprecht et al. (2025)](https://arxiv.org/abs/2507.07188) ran 167,000 interviews with nine models and
  changed the answer options and the wording; the models leaned towards the option shown last. Taken: options reversed in
  every second repeat and mapped back.
- **Panels of models.** [Lorenz and Fritz, Scalable Delphi](https://arxiv.org/abs/2602.08889) judge a model panel by accuracy
  on questions with a known answer, by calibration and by sensitivity to evidence. Taken: both answers, before and after
  evidence, are kept. Not yet: Delphi rounds for questionnaires, and test questions with known answers inside a survey.
- **Agent cards as an attack surface.** [Guirao Aguilera et al. (2026)](https://arxiv.org/abs/2611.18887) list ten ways to
  manipulate agent cards. Taken: signed cards, refused when changed.
- **Harness design.** Anthropic reports that agents asked to judge their own work praise it, and that a separate judge helps
  ([harness design for long-running apps](https://www.anthropic.com/research/harness-design-long-running-apps)). Taken:
  the reviewer is a separate conversation that never sees the author's reasoning turns.
- **Card signing.** Section 8.4 of the [A2A specification](https://a2a-protocol.org/latest/specification/): JWS over
  canonical JSON.
- **Tool calling, structured output, usage.** Ollama and OpenRouter documentation; LimeSurvey type codes from its own source.
- **EDSL and Inspect AI** (looked at for their structure; no copy saved): question types as data in EDSL, and solver, scorer and full
  log kept apart in Inspect. Symphysis keeps the same separation with instruments, runtimes and audit logs.

Copies of the papers and pages are in `project-veritas/misc/symphysis-upgrade-2026-12-28/`. Not read: preprints.org
202609.0306 (the site refused the download). The methodology page of Pew's September 2026 report on synthetic samples was
saved and only skimmed.

## Not Tested

- No call to OpenRouter, OpenAI, Anthropic or another hosted provider; those paths run against recorded replies only.
- No scanned PDF (there is no OCR), and no LimeSurvey export of a large real survey.
- Web search with a live SearXNG server.
