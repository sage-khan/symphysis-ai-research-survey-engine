---
paths:
  - "**/drafts/**"
  - "**/emails/**"
  - "**/email/**"
  - "**/correspondence/**"
  - "**/*email*"
  - "**/*-update-*"
  - "**/status-report*"
---

# Emails and Updates to Co-Authors (path-scoped part of `writing-style.md`, split 2026-12-05)

Read this file before writing any email, status update or report to a co-author, supervisor or other
reader, even when the email is written in Chrome and no file is touched. Every always-on rule in
`writing-style.md` (no em dashes, the colon rules, Dan's Own Edits of 28 Nov 2026, citation format)
applies as well. Mirrored with `writing-style.md`; change both together in every repo that holds them.

## Updates to Co-Authors: Summary, Plots, Then Details (mandatory, 28 Nov 2026)

Bensalem, 28 Nov 2026, after a long status email: "Can you quickly generate a plot on the improvement cause there is no
way i could read all of that. If you can just from now on send a summary not exceeding 5 lines and then you send the
actual message." Dan made this the standing order for every progress update to a co-author or supervisor, by email or
as a written status report.

1. **Executive summary first, five lines at most.** The result with its key numbers, and what comes next. Same style
   rules as everywhere (no headings, no mid-sentence colons, terms in plain words).
2. **Then plots, two to four**, attached or inline, built by the repo's figure script from frozen result files and looked
   at before sending (`readme-and-figures.md`, `diagrams.md`). One plot per message idea, for example the headline
   comparison, the progress over rounds, and the result on each test set.
3. **Then the details**, written in full in the explained style of "Dan's Own Edits, 28 Nov 2026" above. In an email
   the details always go in an attached PDF instead (next section); step 3 applies to written status reports.

When the reader asks for the short form only, send the summary and the plots, and keep the details for a later
message. In Gmail, remove the "Tab to improve, Esc to dismiss" suggestion node from the body before sending, since it once
swallowed the first words of a paragraph.

## Email Updates: Summary in the Body, Report as a PDF (mandatory, 2 Dec 2026)

Dan, 2 Dec 2026: "Wherever Rashid, Daniel Kwakye and Bensalem is involved (and professors like Juan, Manuel etc), write
only executive summary (and any questions and stuff) in the emails and attach detailed reports as pdfs in email updates."
Later the same day he widened it: "rather make this a rule for all readers anyways. dont limit them to rashid and
daniel and professors." So it applies to every update or results email, whoever reads it (co-authors, supervisors,
collaborators, students, partners, administrators). A short reply that carries no results or detail needs no PDF. For
every email it replaces step 3 above.

1. **The body holds only three things.**
   - The executive summary, five lines at most, with the key numbers and what comes next.
   - The questions or decisions for the readers, each short and answerable, in the proposal, reason and choices form of
     `decision-requests.md`, cut to one or two sentences each.
   - One line per attachment saying what it is, and the full https links (repository, Overleaf, the PDF on GitHub).

   No result paragraphs, method detail or tables in the body.
2. **Every detail goes into an attached PDF report**: the results with their numbers, the plots, the method, what
   changed since the last update, the limitations. Build it from the repo (LaTeX or Markdown to PDF), with figures from
   the figure scripts and frozen files, a date and version in the title block, written in the explained style of "Dan's
   Own Edits, 28 Nov 2026". Name it `<study>-update-<YYYY-MM-DD>.pdf` unless a standing report is being re-sent.
3. **Look at every page of the PDF before attaching it** (`diagrams.md`), commit and push it, and give its full GitHub
   URL in the email as well as attaching it.
4. Plots a reader asked for (as Bensalem did on 28 Nov 2026) may also go as PNG attachments, but they are always in the
   PDF too.
5. Everything else still holds: send from dan@go.ugr.es only, first person as Dan, no headings or bold, no mid-sentence
   colons, every term defined, no machine-local paths (repository links are fine, since they have access), remove the
   Gmail "Tab to improve" node, and file every sent or received email with its attachments in the study repo's `docs/email-trail/` (Dan, 2026-12-05: one folder per message with `email.md`, `attachments/` and `SHA256SUMS`, listed in that folder's `email-trail.md`; this repo's own email-trail rule is the authority for where it lives).
