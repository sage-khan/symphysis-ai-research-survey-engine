---
trigger: always_on
---

# Diagram Handling Rules . draw.io / diagrams.net Files  
`diagramming-draw.io-md`

These rules define safe, deterministic, and failure-resistant handling of diagram files created with **draw.io / diagrams.net**, especially large or complex diagrams. The goals are correctness, reversibility, structural integrity, and predictable rendering.

**File location in this repo:** every `.drawio` source and its current PNG/SVG export live
together in `docs/architecture/` (see `architecture-overview.md` in that same directory for
what each diagram covers).

---

## Diagrams Show Concepts, Not Prose (mandatory scope limit)

A `.drawio` diagram used in a Symphysis architecture document, paper, or report is a **concept,
flowchart, or architecture diagram**: boxes, short labels, and arrows that show structure and
relationships. It is not a place to write sentences. Two specific text elements are forbidden on
the canvas itself:

1. **No embedded title.** Do not draw the figure's title, headline, or "what this figure shows"
   statement as a text node on the canvas (e.g. a large heading like "A governed data platform
   emerges where four literatures meet" sitting above the boxes). The title lives in the LaTeX
   `\caption{}`, not on the diagram. A diagram with a title baked in cannot be recaptioned,
   resized into a different section, or reused without re-editing the source image.
2. **No narrative, finding, or gap sentences.** Do not draw a full sentence stating a result,
   a limitation, or a research gap as a banner/callout inside the diagram (e.g. "No surveyed
   system treats these four literatures as one integrated, governed stack — that connective
   governance is this survey's research agenda"). That is argument, and argument belongs in the
   paper's prose paragraphs, not inside a figure. A diagram node label may name a concept
   ("Digital Trust & Provenance — the governance spine") but must not make a claim about the
   literature or the field.

**Why:** caught in P12 (`Towards-Trust-First-Agentic-Data-Operations-survey.tex`, fig5/digital-trust-pipeline) on
2026-07-26 — a diagram had grown a drawn title and a drawn gap-statement banner, duplicating
what the caption and body text already said, and reading as filler rather than a genuine concept
diagram. Reviewers judge a figure on whether the diagram itself teaches the structure at a
glance; a diagram that instead argues a thesis in its own text boxes reads as padding.

**How to apply:** when building or reviewing a `.drawio` diagram, the only text that belongs on
the canvas is: box/node labels naming a concept, component, or step; arrow labels naming a
relationship or transition; and, where genuinely useful, a short subsection/section-number tag
(e.g. "§2"). If a text element you're about to add states a fact about what the survey found, or
introduces/summarizes the figure, delete it from the canvas and put it in the caption or the
narrative paragraph around the figure instead — see this repo's `figures-and-tables-for-papers`
skill for the matching caption-brevity rule.

---

draw.io-specific mechanics are path-scoped (load on `.drawio` files and `figures/` folders): `diagram-drawio.md`. **Read the relevant file before that kind of task.**
