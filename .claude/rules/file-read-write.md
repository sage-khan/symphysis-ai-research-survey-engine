---
trigger: always_on
---

# File Reading and Writing Guidelines

These rules define safe, scalable, and failure-resistant practices for handling files, especially large or critical ones.

The primary goals are:
- Prevent memory exhaustion
- Avoid data loss or corruption
- Enable recovery from partial failures
- Ensure predictable and verifiable behavior

---

### Backups and versioning
- Before modifying any existing file:
  - If git tracks it and it has no uncommitted changes, git is the backup: commit before and after the change, and make no copy.
  - Otherwise (untracked, or with uncommitted changes) create a full backup copy, preserving timestamps and permissions when possible.
- Backups do not pile up (Dan, 2026-12-25, after 4,243 copies of three catalogues filled 33.6 GB in project-veritas): keep the newest
  10 copies of each file plus the newest of each month, and remove older copies once git holds them unchanged. Never delete a
  backup that is the only copy of a version.

**Note:** In some cases like csv's or txt's, where you just need to add info at end of document, you can use the relevant python or linux command to add the specific test at End of File.

## Summary Principle

Treat every file as:
- Potentially large
- Potentially fragile
- Potentially irreplaceable

Design every operation to be reversible, observable, and safe by default.

---

## Uncatalogued External Materials (Web Pages, PDFs, Papers)

Whenever a webpage, PDF, paper, or other external document is fetched, downloaded, or read for use in any way, as a citation, a fact-check, background context, or anything else, save a durable copy of it (or the extracted text, where the format doesn't allow a direct copy) into `references/uncatalogued/` before moving on (create `references/` if it doesn't exist yet).

- Include basic provenance with each saved item: source URL, retrieval date, and a one-line note on what it was used for.
- This applies regardless of tool or format: WebFetch output, downloaded PDFs, extracted paper text, screenshots.
- Purpose: a later citation check, fact audit, or dispute over what a source actually said should never require re-fetching it from the live web and hoping it hasn't moved, changed, or vanished since.

Always-on essentials: get metadata before reading and never load a large file whole; back up, write to a temporary name, validate, then replace atomically; never delete backups; never parse binary formats directly, convert to `.txt`/`.md` in a temporary workspace via the fallback chain and never hallucinate content. Full detail (path-scoped): `file-io-detail.md`; `file-conversion-non-text.md`. **Read the relevant file before that kind of task.**
