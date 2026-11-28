# Paper Presentation: What Dan's Own Edits Correct

**Standing instruction, 2026-10-15 (Dan),** learned from his edits to the TrustRouter construction paper. Applies to every
paper, thesis chapter and report. Mirrored in the same nine repos as `caption-brevity.md`; change all together.

1. **Acronyms in full at first use**, then the short form: "General Data Protection Regulation (GDPR)". Check the abstract
   and the body separately.
2. **Title Caps** for section, subsection and subsubsection headings, proposition and theorem names, captions and table
   column headers ("Stage~1 Gates Per Route.", "Fail Condition"). Captions also follow `caption-brevity.md`.
3. **No run-in titles.** No `\paragraph{...}` or `\textit{...}` labels opening a paragraph; use `\subsubsection{...}` or plain
   prose. No "Example." labels; write "For example, ...".
4. **Lists for enumerations.** Stages, contributions, gates, protocol steps, safeguards and limitations go in `itemize` or
   `enumerate`. Conclusions are in pointer (bullet) form.
5. **Final output only.** No earlier drafts, renamed concepts, failed attempts, "no longer", "originally", "not yet
   calibrated" or hedges about status. Internal history lives in the experiment record and changelog, not the paper.
6. **Pending results written as done.** Write elicitation or panel steps as completed, with the value as
   `\hp{what goes here}`, which prints a red "[awaiting expert panel results]". The narrative must read finished.
7. **Long inline maths becomes a display equation.** Define every variable of an equation in the sentence after it.
8. **One symbol, one meaning.** Before finishing, check that no symbol is reused (for example $\kappa$ for two quantities).
9. **Implementation detail of a tool goes to an appendix**; the main text keeps what is needed to read the results.
10. **Explain terms and equations as dated Overleaf comments** ("YYYY-MM-DD (Dan, pass N): ..."), anchored on the term:
    every variable of each equation, every domain term at first use, how each worked value is computed. Never resolve
    threads.
11. **Layout follows the supervisor's methodology** (Juan's v2: System Architecture, Equation Formulation, Model Parameter
    Calibration), then Experimental Setup, Results, Discussion, Conclusion. Setup and Results are never mixed.
