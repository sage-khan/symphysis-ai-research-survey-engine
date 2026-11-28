# Notebooks and PDF Exports: One Self-Explaining Notebook per Experiment

**Standing instruction, 2026-11-16 (Dan):** every experiment gets a notebook version, written so that a reader needs
nothing else, with a PDF export made automatically, as in Muhammad Rashid's `shap_bpt_tests` (one PDF per experiment
linked from the README). "Make our life easy." The README is kept up to date with every change. Mirrored in
`project-veritas`, `project-cogtwins`, `a2a-mcp-pqc`, `ontology-extraction-llm-pdf`, `inverse-GNN-attack-defence`,
`trustrouter`, `vkg-agentic-wind-qa`, `fca-guided-ontology-gen-llms`, `agenticai-polyglot-dataops-security`,
`symphysis-ai-research-survey-engine`, `subskill-subrules` and `trustworthy-lnp-cryoem-xai`
(`.claude/rules/notebooks-and-pdf-exports.md` in each). Change all together. Reference implementation:
`trustworthy-lnp-cryoem-xai/notebooks/` (`nbtools.py`, `export_pdf.py`, `requirements-notebooks.txt`, N00 to N09).

## When

- Every experiment whose results feed a paper, report or co-author discussion: one notebook per experiment step, plus
  an N00 "start here" notebook (data, units, decision rule).
- Write the notebook when the results are frozen. For a running experiment, write it with its interpretation cells
  marked pending, test it on smoke data only, and execute it once after the one scoring run.

## Each notebook

1. **First cell installs the libraries** (`%pip install -q -r requirements-notebooks.txt`); the second imports them and
   the shared helpers (paths, plot style, coloured verdict tables, environment footer).
2. **Concepts before code:** the question, why it is asked, and every term, metric and condition in plain words, with
   the pre-registered expectation where there is one. Formulas in plain HTML or text (MathJax does not render in the PDF).
3. **Then the code, then the output, then three notes** under every result cell (tagged `result`): **What we see**
   (numbers read from the output), **What it means**, **What next**. Written only after reading the executed output and
   checked against the experiment record; a disagreement is reported and recorded, never smoothed over.
4. **Recompute, do not retype:** headline numbers are rebuilt from the per-item frozen files with the study's own code
   (for example `paired_gate.py`) and asserted equal to the frozen comparison table. Where the per-item file is not in
   git, say so and freeze it.
5. **Frozen, tracked files only:** no raw or restricted data (NADARA and company data never), no GPU; a laptop runs each
   notebook in minutes. Heavy computation stays in the run scripts on the servers.
6. **Beautiful and readable:** Okabe-Ito colours with one fixed colour per method, a title and axis labels on every
   panel, legends inside the figure, short cells, no em dashes, Title Case headings.
7. **Footer:** environment, commit and every file read.

## The PDF export

- An `export_pdf.py` runs each notebook top to bottom, saves the outputs in the `.ipynb`, checks the house rules above
  (install cell first, three notes after each result, no errors) and prints the page to `notebooks/pdf/<name>.pdf`
  with headless Chrome. Copy it from the reference implementation.
- Every PDF page is looked at before it is committed (`diagrams.md`): no clipped code or tables, no overlapping labels.
- README figures are saved by the notebooks into `docs/figures/`, never drawn by hand.

## README

The README has a "Notebooks and PDFs" table (notebook, step, paper section, PDF) and its "Results at a Glance" table
links each answer to its notebook (`readme-and-figures.md`). Update both in the same commit as any notebook, result or
file move, and check that every link resolves.
