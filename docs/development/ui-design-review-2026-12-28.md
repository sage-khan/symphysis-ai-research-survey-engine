# Control panel design review, 2026-12-28

The web control panel (`web/frontend`, React and Vite) was opened at 1440 px and 390 px wide with the backend switched
off, and every page (Surveys, Agent Library with both tabs, Settings) was screenshotted and read. Rules were taken from
the dashboard references of the awesome-design-md collection (linear.app, vercel, raycast, sentry), not their look.
The project has no `DESIGN.md` yet.

## Fixed in this pass

1. **Backend down meant "Loading..." forever.** Surveys showed "0 surveys" next to an endless "Loading...", the Agent
   Library said "0 reusable agents", and Settings showed defaults as if they were saved. `api.js` now turns a failed
   connection into "Cannot reach the Symphysis backend at <address> (...). Is it running?", and every page that loads
   on open (Surveys, Agent Library, Knowledge bases, the four Settings sections) shows that message instead.
2. **Phones.** The 220 px sidebar stayed fixed, so pages were 485 to 767 px wide on a 390 px screen. Below 768 px the
   sidebar is now a bar on top with the three entries in a row, the version line is hidden, the page padding drops to
   16 px and wide tables scroll inside their panel.

## Status after the rebuild of the same day

The pages were rebuilt after the new `DESIGN.md`. Points 1 to 7 below are settled: prose in IBM Plex Sans at 15 px, sentence
case, faint text colour removed, version line removed, `DESIGN.md` written, `SurveyDetailPage.jsx` split up. Checked with
screenshots of every page at 1360 and 390 px: no sideways scrolling and no console errors.

## Found, left for a decision (as written before the rebuild)

1. **Everything is monospace at 12 to 13.5 px**, help paragraphs included (the Ollama and API-key explanations run to
   five lines). Mono suits IDs, model names and numbers; running text reads better in a proportional face at 14 to
   15 px. A change of type for prose only would keep the instrument feel.
2. **All-caps labels everywhere** (navigation, buttons, tabs, table heads). The references keep capitals for tiny
   captions and use sentence case for navigation and actions; caps slow reading of longer labels such as "Test
   connection".
3. **`--text-faint` (#605f5a) is 3.1 to 1 on the page background** and 2.8 to 1 on panels, under the 4.5 to 1 needed
   for text. It is only used for the idle status dot today; keep it off text.
4. **Disabled buttons** ("Test connection" before a URL is typed, the dimmed Save) read as faint text on dark; a short
   hint of why they are disabled would help.
5. **Sidebar footer "v0.1.0 · control panel"** repeats the version that `pyproject.toml` holds; it will drift unless
   it is read from the build.
6. **A `DESIGN.md`** at the repo root (tokens of `index.css`: background ladder, amber accent, signal colours, the two
   fonts, radius 3 px) would keep later pages consistent.
7. Two lint warnings remain in `SurveyDetailPage.jsx` (missing hook dependencies on lines 686 and 960); not changed,
   since adding the dependencies changes when those effects run.
