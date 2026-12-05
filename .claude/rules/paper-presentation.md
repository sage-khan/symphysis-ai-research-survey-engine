# Paper Presentation: What Dan's Own Edits Correct

**Standing instruction, 2026-10-15 (Dan),** learned from his edits to the TrustRouter construction paper. Applies to every
paper, thesis chapter and report. Mirrored in the same nine repos as `caption-brevity.md`; change all together.

1. **Acronyms in full at first use**, then the short form: "General Data Protection Regulation (GDPR)". Check the abstract
   and the body separately, and include names of ontologies, datasets, models and formats (item 13).
2. **Title Caps** for section, subsection and subsubsection headings, proposition and theorem names, captions and table
   column headers ("Stage~1 Gates Per Route.", "Fail Condition"). Captions also follow `caption-brevity.md`.
3. **No run-in titles.** No `\paragraph{...}` or `\textit{...}` labels opening a paragraph; use `\subsubsection{...}` or plain
   prose. No "Example." labels; write "For example, ...".
4. **Lists for enumerations.** Stages, contributions, gates, protocol steps, safeguards and limitations go in `itemize` or
   `enumerate`. Conclusions are in pointer (bullet) form, unless the target journal's own recent papers write prose
   conclusions; then follow the journal (Dan, 2026-11-18, for the AEI paper: "Keep it as a prose").
5. **Final output only.** No earlier drafts, renamed concepts, failed attempts, "no longer", "originally", "not yet
   calibrated" or hedges about status. Internal history lives in the experiment record and changelog, not the paper.
6. **Pending results written as done.** Write elicitation or panel steps as completed, with the value as
   `\hp{what goes here}`, which prints a red "[awaiting expert panel results]". The narrative must read finished.
7. **Long inline maths becomes a display equation.** Define every variable of an equation in a "where" sentence right after it, even when a notation table
   also lists it.
8. **One symbol, one meaning.** Before finishing, check that no symbol is reused (for example $\kappa$ for two quantities).
9. **Implementation detail of a tool goes to an appendix**; the main text keeps what is needed to read the results.
10. **Explain terms, equations and edits as Overleaf comments written as Dan would write them** (Dan, 2026-11-16: "the
    stupid (DAN,PASS#) etc is stupid. it makes me look bad"), anchored on the term or the changed text: every variable of
    each equation, every domain term at first use, how each worked value is computed, what changed and why. Plain human
    sentences addressed to co-authors ("Added Daniel as third author; the evidence-pack idea was his."). No date or pass
    label (Overleaf shows the time), no "Dan" in the third person, no "at Dan's request", no internal file names or
    pass numbers. Pass numbers belong in the experiment record and changelog only. Never resolve threads.
11. **Layout follows the supervisor's methodology** (Juan's v2) as Dan set it on 2026-10-16: Methodology with System
    Architecture, Equation Formulation, Model Parameter Calibration and Experimental Setup as its subsections; then one
    Results and Discussion section whose last subsection is Analysis; then Conclusion; tool detail and proofs in appendices.
12. **Reference list to Q1 journal standard** (Dan, 2026-10-16, after "IFC" printed as "ifc"). Before any paper goes out:
    - Sentence-case styles (elsarticle-num and most Elsevier, Springer and IEEE styles) lowercase every unbraced title
      word. Brace acronyms and proper nouns in titles: `{IFC}`, `{W3C}`, `{BIM}`, `{IoT}`, `{EU}`, `{Hyperledger Fabric}`,
      `{Bayesian}`, place names, programme names.
    - Every entry complete: all authors (no "others"), journal, volume, issue, pages or article number, year, DOI.
      Conference papers are `@inproceedings` with booktitle, publisher and pages; preprints are `@misc` with
      "arXiv preprint arXiv:NNNN" and the 10.48550 DOI; laws and reports give the official journal or document number.
    - Check each cited entry against Crossref, arXiv or the publisher page (saved to `misc/` first), not from memory:
      names, years, volumes and pages are often wrong in imported BibTeX.
    - Match the target journal's reference style; look at a recent paper of that journal in
      `docs/research/literature/` (Elsevier: initials, sentence-case titles, ISO 4 abbreviated journal names).
    - Run `python3 ~/ProgramFiles/project-veritas/scripts/bib_lint.py <paper>.aux <refs>.bib`; it must report 0, then
      read the compiled reference list in the PDF.
13. **Names, not codes; full forms first; a "where" sentence after every formula** (Dan, 2026-12-05). Conditions,
    attacks, defences and tests carry descriptive names in the text, figures and tables (Schema-Only SQL, not A1); the
    registered identifiers go in one appendix table. Full rule: the "Names, Not Codes" section of `writing-style.md`.
