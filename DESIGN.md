---
name: Symphysis control panel
colors:
  bg: "#0b0b0d"
  bg-raised: "#131316"
  bg-panel: "#17171b"
  border: "#29292f"
  border-bright: "#4a4a55"
  text: "#e8e6e1"
  text-dim: "#aba99f"
  accent: "#ff9d3f"
  data: "#4bb3c4"
  good: "#6fd68a"
  bad: "#ff7b7b"
typography:
  display: { family: Fraunces, weight: 600, sizes: [28, 20, 17] }
  body: { family: IBM Plex Sans, size: 15, line: 1.55 }
  label: { family: IBM Plex Sans, size: 13, weight: 500 }
  mono: { family: IBM Plex Mono, size: 13 }
spacing: [4, 8, 12, 16, 24, 40]
radius: 4
---

# Symphysis Design

## Overview

A working instrument for researchers who set up a panel of AI agents, run it and then have to defend the result. Pages are
quiet and dense, and what an agent said is always one step from the number it produced. Rules were taken from the dashboard
references in the awesome-design-md collection (Linear, Sentry), never their look.

The menu has three entries, Surveys, Agents and Settings. A survey follows the order of the work, Questions, Panel,
Knowledge, Run, Results, and each of these has its own address (`#/surveys/<id>/run`), so reload and Back work.

## Colors

- Three surfaces, page, raised and panel. Do not nest a fourth.
- Amber is for the one main action of a view, the current tab, links and focus. It never fills an area.
- `data` is the only chart colour. Every chart shows one series, so none needs a legend.
- Green and red mean state, always with a word beside them.
- Text is `text` or `text-dim`; both pass 4.5 to 1 on every surface.

## Typography

- Fraunces for titles, Plex Sans for everything people read, Plex Mono for ids, DIDs, model names, prompts and logs.
- Sentence case everywhere. No capitals for labels, buttons or table heads.
- Fonts are served by the app; no page asks a font service for anything.

## Layout

- Sidebar 200 px, content up to 1180 px, running text up to 72 characters.
- Forms are grouped under short headings. What most people never change sits in a closed "More" part.
- A list of things people compare is a table; a list of things people read is a column.

## Elevation and Depth

Depth comes from surface and a 1 px border. The only shadow is under a dialog.

## Shapes

Radius 4 px. Pills only for a state.

## Components

- **Button**: one `btn-primary` per view. Labels are a verb, one or two words.
- **Delete**: the button asks in place ("Delete?" then "Yes, delete"). No browser dialogs.
- **Field**: label above, hint below, both always visible. "?" only for a term that needs a paragraph.
- **Notice**: a thin left line in the state colour and a sentence that says what to do next.
- **Bars and dots**: horizontal, label left, value right in text colour. Percent axes run from 0 to 100, never cropped.
- **Trace**: a native dialog, Escape closes it.

## Do's and Don'ts

- Do say what an agent is doing in words ("checks its answers"), not only that it is busy.
- Do show how many agents could not judge a question next to its result.
- Do say on every result page that the answers come from models.
- Don't show a weight or mean without the number of agents behind it.
- Don't put a DID in a table column; show its state and keep the text for the agent page.
- Don't explain a page in a paragraph when a label can say it.

## Responsive Behavior

Below 768 px the sidebar becomes a bar, forms use one column, and tables scroll inside their panel. Touch targets are at
least 40 px high there.
