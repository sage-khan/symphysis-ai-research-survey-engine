# Durable Decisions

Facts and decisions worth carrying across every future session, settled once
and not worth re-litigating. Not a diary (that's `.claude/sessions.md`); this
is the short list of things a fresh session needs to already know are true.

- **`memory.md`, `sessions.md`, and `tasks.md` all live under `.claude/`, not the repo root (2026-08-19).** Keeps the root clean for a project that may see open-source release, per this repo's own `project-details.md` roadmap.
- **No fabricated results, ever**: every reported sample must be a real completion from the provider named in its Agent Card. See `.claude/rules/project-details.md` for the full rule and why it exists.
- **No em dash (`—`), ever**, in anything written in Dan's voice. See `.claude/rules/writing-style.md`.
- **Documentation convention uses `docs/development/changelog.md` and `docs/development/diagnostics.md`** (a subfolder, unlike some sibling repos e.g. `farocast-sagekhan` (Farocast, formerly creator-flow), which uses a flat `docs/`). Don't cross-apply one repo's doc-path convention to the other.
- **This repo's Agent Card pattern (`src/symphysis/agent_card.py`: `did:key` identity, model/RAG/sampling/permissions spec, full run trace) is being reused as the agent-identity model for `farocast-sagekhan`'s own agents (research, script, media-gen, etc.).** If this file's structure changes, it may be worth telling `farocast-sagekhan` (see its `docs/internal/plan.md` §4) since that plan cites this file directly.
- **UI work follows `DESIGN.md` at the repo root (2026-12-28).** Survey tabs stay in the order of the work: Questions, Panel, Knowledge, Run, Results. One-word labels, sentence case, no browser dialogs.
- **Agents answer before they see evidence (`harness.own_view_first`, 2026-12-28).** Models otherwise build every answer around whatever document they are shown. Turn it off only for studies where the evidence is meant to be the sole basis.
- **Private keys live in `~/.symphysis/keys`, never in a card or in git (2026-12-28).** Losing the folder means the cards can no longer be signed. A card edited by hand must be signed again (`symphysis sign`), or the run refuses it.
- **Raise `PROMPT_VERSION` in `instruments/questionnaire.py` with every prompt change (2026-12-28).** It is stored in each result and decides whether Continue may reuse answers. Prompts of the direct path stay as they are, so earlier studies reproduce.
- **`docs/TODO.md` is the work list; `.claude/tasks.md` keeps only the pipeline-stage queue.**
- **`did:web` lives on GitHub Pages (decided 2026-12-28),** from the `site/` folder of this repository. Never rename the
  repository or the GitHub account without moving the identities. Publish an agent before it runs. `veritas.ugr.es` was ruled
  out: closed from outside the university until it is registered there.
