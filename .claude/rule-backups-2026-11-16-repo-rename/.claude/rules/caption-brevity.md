# Captions: Short and Smart, the Text Explains

**Standing instruction, 2026-10-13 (Dan):** every figure and table caption is short and smart. The
paragraphs, sections and subsections around it explain what is there; the caption only labels it.
Mirrored in `project-veritas`, `project-cogtwins`, `a2a-mcp-pqc`, `ontology-extraction-llm-pdf`, `inverse-GNN-attack-defence`, `trustrouter`,
`vkg-agentic-wind-qa`, `fca-guided-ontology-gen-llms`, `agenticai-polyglot-dataops-security`,
`symphysis-ai-research-survey-engine` and `subskill-subrules` (`.claude/rules/caption-brevity.md`
in each). Change all together. Detailed craft: skill `figures-and-tables-for-papers`.

## The rule

1. **Name the object, not the argument.** A caption says what the figure or table is, in one short
   phrase or one short sentence. Typical length: 3 to 12 words.
2. **The text carries the explanation.** Reading order, colour or line-style legends, how a result
   was obtained, and what the reader should conclude go in the paragraph that cites the item, never
   in the caption. If a legend is needed to read the figure, put it in the figure (labels, key),
   not in the caption.
3. **No findings, no hedges, no method detail in a caption.** "Accuracy (%) by Question Type" is
   right; "Accuracy pooled over models and farms, where VKG gains most on rankings" is not.
4. **Units and scope only when the object is ambiguous without them** ("Accuracy (%), 48 questions
   per model"). Keep it to one clause.
5. **Same pattern across one paper.** Tables: "Noun phrase, qualifier." Figures: "Noun phrase."
   Title Case (Dan, 2026-10-15: "Routes and Storage Substrates."), a final full stop, no em dashes.
   Table column headers are in Title Case too ("Fail Condition", "Typical Record").
6. **Before cutting a caption**, check that the fact it held is in the prose; if it is only in the
   caption, move it into the prose first.

## Examples

| Too long | Short and smart |
|---|---|
| Building the virtual knowledge graph (top row) and answering a question over it (bottom row). Light blue: deterministic steps; mid blue: local LLM; orange: ontology guard; green: user-facing input and output. | Pipeline for Building and Querying the Virtual Knowledge Graph. |
| Mapping quality: mean guarded F1 over farms and prompt contexts. A failed mapping scores 0. | Mapping Quality (F1). |
| One Kelmarsh question under three querying conditions (qwen3:14b). | One Question, Three Querying Conditions. |
| Target polyglot platform. Solid: tested in this paper. Dashed: planned. | Target Polyglot Platform. |

## Applies to

Papers, thesis chapters, technical reports, slides and any document with captioned figures or
tables, in every repo above. Diagram node labels follow `diagrams.md` (concepts, not prose).
