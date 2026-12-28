"""Turn a survey document into a questionnaire a person can check.

    read_survey("study.docx", data) -> {"title", "questionnaire", "criteria", "warnings", "text"}

One entry point for the command line and the web upload. `criteria` holds
`CODE: Label` lines, the form Best-Worst and AHP studies are written in;
`questionnaire` holds ordinary questions. A file can yield either or both,
and the person decides which one to keep.
"""

from __future__ import annotations

import io
from pathlib import PurePath
from typing import Any, Dict, List

from .limesurvey import read_lss
from .text import read_text

MAX_BYTES = 20 * 1024 * 1024
EXTENSIONS = (".pdf", ".docx", ".md", ".markdown", ".txt", ".lss", ".xml")


class IntakeError(ValueError):
    """The file cannot be read; the message says what to do."""


def _pdf_text(data: bytes) -> str:
    import pdfplumber

    with pdfplumber.open(io.BytesIO(data)) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def _docx_text(data: bytes) -> str:
    """Paragraphs and tables in document order. List items keep a bullet and
    headings a '#', which is what the text reader looks for; a table row
    becomes a '| a | b |' line."""
    from docx import Document
    from docx.table import Table

    lines: List[str] = []
    for block in Document(io.BytesIO(data)).iter_inner_content():
        if isinstance(block, Table):
            for row in block.rows:
                lines.append("| " + " | ".join(" ".join(c.text.split()) for c in row.cells) + " |")
            lines.append("")
            continue
        text, style = block.text.strip(), (block.style.name or "").lower()
        numbered = block._p.pPr is not None and block._p.pPr.numPr is not None
        if style == "title" or style.startswith("heading"):
            text = f"{'#' if style == 'title' else '##'} {text}" if text else ""
        elif text and (numbered or style.startswith("list")):
            text = f"- {text}"
        lines.append(text)
    return "\n".join(lines)


def read_survey(filename: str, data: bytes) -> Dict[str, Any]:
    ext = PurePath(filename or "").suffix.lower()
    if ext not in EXTENSIONS:
        raise IntakeError(f"'{filename}' is not a supported type. Use {', '.join(EXTENSIONS)}.")
    if len(data) > MAX_BYTES:
        raise IntakeError(f"The file is larger than {MAX_BYTES // 1024 // 1024} MB.")
    if ext in (".lss", ".xml"):
        return read_lss(data)
    try:
        text = _pdf_text(data) if ext == ".pdf" else _docx_text(data) if ext == ".docx" else data.decode("utf-8-sig", errors="replace")
    except ImportError as exc:
        raise IntakeError(f"Reading {ext} needs an extra package: pip install 'symphysis[web]' ({exc}).") from exc
    except Exception as exc:  # pdfplumber and python-docx raise many types on a damaged file
        raise IntakeError(f"The {ext} file could not be opened: {type(exc).__name__}: {exc}") from exc
    if not text.strip():
        raise IntakeError("No text was found. A scanned PDF has to go through OCR first.")
    return read_text(text)


__all__ = ["EXTENSIONS", "IntakeError", "MAX_BYTES", "read_survey"]
