---
paths:
  - "**/*.pdf"
  - "**/*.docx"
  - "**/*.doc"
  - "**/*.pptx"
  - "**/*.ppt"
  - "**/*.xlsx"
  - "**/*.xls"
  - "**/*.png"
  - "**/*.jpg"
  - "**/*.jpeg"
  - "**/*.tiff"
  - "**/*.tif"
  - "**/*.odt"
  - "**/*.epub"
---

# Non-Text File Conversion and Fallback Chains (detail of `file-read-write.md`)

> **On-demand detail.** This file is path-scoped: Claude Code loads it only when a matching file is read or edited. Read it directly before starting a task of this kind even if no matching file has been opened yet. Split out of the always-on rule set on 2026-10-14 (mirroring project-veritas) to stay under the 150k-char instruction limit; content is unchanged.

## Handling Non-Text and Restricted File Types

These rules define how to safely and deterministically extract readable content from file formats that are not directly accessible, not reliably parsable, or partially encrypted. The goal is to convert all supported formats into `.txt` or `.md` representations inside a temporary workspace before any analysis.

---

## General Principles

- Never attempt to parse proprietary or binary formats directly.
- Always convert to a plain text intermediary format.
- Perform all conversions inside a dedicated temporary directory.
- Treat extracted text as derived data, not as the original source of truth.
- Preserve the original file unchanged.
- Clean up temporary artifacts after successful processing.

---

## Temporary Workspace Rules

- Create a per-operation temporary directory, for example:
  - `/tmp/windsurf/<operation-id>/`
- Store all derived files inside this directory.
- Use deterministic filenames:
  - `<original-name>.txt`
  - `<original-name>.md`
- Delete the temporary directory after processing unless debugging is explicitly required.
- Never write converted output next to the original file.

---

## File Type Specific Handling

### PDF Files (`.pdf`)

Processing order:
1. Attempt text extraction using `pdftotext`.
2. Validate extracted text:
   - Non-empty
   - Reasonable character distribution
3. If text extraction fails or produces mostly unreadable output:
   - Render pages to images.
   - Apply OCR using `tesseract`.
4. Save final output as `.txt` or `.md` in temporary folder like `/tmp/windsurf/<operation-id>/`.

Rules:
- Detect encrypted or password-protected PDFs.
- If encrypted and password is unavailable, log and abort extraction.
- Record page count and extraction method used.

---

### Word Documents (`.docx`)

Processing order:
1. Convert using `pandoc` or equivalent.
2. Prefer conversion to Markdown.
3. Fall back to plain text if Markdown conversion fails.

Rules:
- Preserve heading structure when converting to Markdown.
- Ignore embedded media unless explicitly required.
- Validate encoding and line structure after conversion.
- Save final output as `.txt` or `.md` in temporary folder like `/tmp/windsurf/<operation-id>/`.

---

### PowerPoint Files (`.pptx`)

Processing order:
1. Extract slide text using `pandoc` or a structured extractor.
2. Convert to Markdown with slide separators.
3. If slides contain images with text:
   - Render slide images.
   - Apply OCR selectively.

Rules:
- Preserve slide order.
- Annotate slide boundaries clearly.
- Ignore animations and transitions.

---

### Excel and Spreadsheet Files (`.xlsx`, `.csv`)

Processing order:
1. Convert sheets to CSV or Markdown tables.
2. Process each sheet independently.
3. Concatenate results with clear sheet separators.

Rules:
- Never load entire spreadsheets into memory if large.
- Stream rows when possible.
- Detect and log formulas separately from computed values.

---

### Image Files (`.png`, `.jpg`, `.jpeg`, `.tiff`)

Processing order:
1. Apply OCR using `tesseract`.
2. Post-process text to normalize spacing and line breaks.
3. Save extracted text as `.txt` `.html` or `.md` in temporary folder like `/tmp/windsurf/<operation-id>/`.

Rules:
- Log image resolution and OCR language.
- If OCR confidence is low, annotate output as unreliable.

---

### Unsupported or Unknown File Types

- Do not attempt heuristic parsing.
- Log file type, size, and rejection reason.
- Abort processing unless explicit override is provided.

---

## Validation After Conversion

- Verify output file exists and is non-empty.
- Confirm encoding is UTF-8.
- Log:
  - Original file type
  - Conversion tool used
  - Output size
  - Success or failure state

---

## Security and Safety Constraints

- Never execute macros or embedded scripts.
- Disable external resource loading during conversion.
- Do not follow links embedded in documents.
- Sanitize all filenames used in temporary paths.

---

## Summary Rule

All non-plain-text files must be transformed into a readable `.txt` or `.md` representation in a temporary workspace before analysis. Direct inspection of proprietary or binary formats is forbidden.

---

---

## Mandatory Tool Execution and Fallback Rules

These rules define deterministic behavior when file conversion or text extraction tools fail.

Agents MUST follow the fallback sequence exactly as defined. Skipping steps is forbidden unless explicitly stated.

---

## Failure Detection Criteria

A tool execution is considered failed if ANY of the following occur:
- Non-zero exit code
- Output file is missing
- Output file size is below a minimal threshold (configurable, default 1 KB)
- Output contains predominantly non-printable or replacement characters
- Explicit error messages are detected in stderr

Failures MUST be logged with tool name, command, and error output.

---

## PDF Extraction Fallback Chain

1. **Primary**
   - Run `pdftotext`
2. **Secondary**
   - Render pages to images
   - Run `tesseract` OCR
3. **Tertiary**
   - Use a Python PDF parsing library (e.g. `pdfminer.six`)
4. **Abort**
   - Mark extraction as failed
   - Do not attempt further processing

Each step MUST only proceed if the previous step failed.

---

## Image OCR Fallback Chain

1. **Primary**
   - Run `tesseract`
2. **Secondary**
   - Preprocess images (grayscale, thresholding)
   - Retry `tesseract`
3. **Tertiary**
   - Use an alternative OCR engine or library if available
4. **Abort**
   - Mark OCR as unreliable or failed

---

## DOCX / PPTX Conversion Fallback Chain

1. **Primary**
   - Convert using `pandoc`
2. **Secondary**
   - Use a Python-based parser (`python-docx`, `python-pptx`)
3. **Abort**
   - Mark conversion as failed

---

## Mandatory Execution Requirements

- Agents MUST attempt execution of CLI tools when available.
- If CLI tools are unavailable, agents MUST attempt equivalent Python libraries.
- Agents MUST NOT silently skip a conversion step.
- Each fallback attempt MUST be logged.

---

## Termination Rules

- After exhausting all fallback options, agents MUST:
  - Stop further attempts
  - Preserve logs
  - Mark content as unavailable or unreliable
- Agents MUST NOT hallucinate content.

---

## Summary Principle

Tool failure is expected. Silent failure is forbidden.

Every extraction attempt must either:
- Produce validated text
- Or terminate with an explicit, logged failure state.

---
