"""Turn a survey document into a questionnaire a person can check.

    read_survey("study.docx", data) -> {"title", "questionnaire", "criteria", "warnings", "text"}

One entry point for the command line and the web upload. `criteria` holds
`CODE: Label` lines, the form Best-Worst and AHP studies are written in;
`questionnaire` holds ordinary questions. A file can yield either or both,
and the person decides which one to keep.
"""

from __future__ import annotations

import io
import re
import statistics
from pathlib import PurePath
from typing import Any, Dict, List

from ..questionnaire import asks_about_own_past
from .limesurvey import read_lss
from .text import read_text

MAX_BYTES = 20 * 1024 * 1024
EXTENSIONS = (".pdf", ".docx", ".md", ".markdown", ".txt", ".lss", ".xml")


class IntakeError(ValueError):
    """The file cannot be read; the message says what to do."""


def _pdf_text(data: bytes) -> str:
    """Lines with their layout turned back into marks: larger type becomes a
    heading, symbol-font bullets a '-', and ruled tables '| a | b |' rows."""
    import pdfplumber

    pages: List[List[tuple[float, str]]] = []  # (type size, text); size 0 for table rows
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for page in pdf.pages:
            tables = page.find_tables()
            placed: List[tuple[float, float, str]] = []
            for t in tables:
                for n, row in enumerate(t.extract()):
                    placed.append((t.bbox[1] + n / 1000, 0.0, "| " + " | ".join(" ".join((c or "").split()) for c in row) + " |"))
            for line in page.extract_text_lines(return_chars=True):
                if any(t.bbox[1] <= line["top"] <= t.bbox[3] for t in tables):
                    continue
                sizes = [c["size"] for c in line["chars"] if c["text"].strip()]
                placed.append((line["top"], statistics.median(sizes) if sizes else 0.0, line["text"]))
            pages.append([(size, text) for _, size, text in sorted(placed, key=lambda x: x[0])])
    lines = [line for page in pages for line in page]
    # The body size is the one most characters are set in.
    weight: Dict[float, int] = {}
    for size, text in lines:
        weight[round(size, 1)] = weight.get(round(size, 1), 0) + (len(text) if size else 0)
    body = max(weight, key=lambda k: weight[k]) if weight else 0.0
    largest = max((size for size, _ in lines), default=0.0)
    out = []
    for size, text in lines:
        text = _GLYPH_BULLET.sub("- ", text.strip())
        if size > body * 1.12 and not text.startswith("- "):
            text = f"{'#' if size >= largest * 0.98 else '##'} {text}"
        out.append(text)
    return "\n".join(out)


# Symbol and Wingdings glyphs land in a private range that no letter uses.
_GLYPH_BULLET = re.compile(r"^[\ue000-\uf8ff]\s*")


def _docx_text(data: bytes) -> str:
    """Paragraphs and tables in document order. Word does not store the
    numbers and bullets it shows, so they are rebuilt from the list format:
    a numbered item is a question ('3. '), a bullet or a lettered or nested
    item an option ('- '). A table row becomes a '| a | b |' line."""
    from docx import Document
    from docx.oxml.ns import qn
    from docx.table import Table

    doc = Document(io.BytesIO(data))
    formats: Dict[tuple[str, str], str] = {}
    try:
        numbering = doc.part.numbering_part.element
        abstract = {a.get(qn("w:abstractNumId")): a for a in numbering.findall(qn("w:abstractNum"))}
        for num in numbering.findall(qn("w:num")):
            for level in abstract[num.find(qn("w:abstractNumId")).get(qn("w:val"))].findall(qn("w:lvl")):
                fmt = level.find(qn("w:numFmt"))
                formats[num.get(qn("w:numId")), level.get(qn("w:ilvl"))] = fmt.get(qn("w:val")) if fmt is not None else "decimal"
    except (KeyError, NotImplementedError, AttributeError):  # no list definitions in this file
        pass

    lines: List[str] = []
    number = 0
    for block in doc.iter_inner_content():
        if isinstance(block, Table):
            for row in block.rows:
                lines.append("| " + " | ".join(" ".join(c.text.split()) for c in row.cells) + " |")
            lines.append("")
            continue
        text, style = block.text.strip(), (block.style.name or "").lower()
        if not text:
            lines.append("")
            continue
        props = block._p.pPr.numPr if block._p.pPr is not None else None
        if props is None and block.style.element.pPr is not None:
            props = block.style.element.pPr.numPr
        level = str(props.ilvl.val) if props is not None and props.ilvl is not None else "0"
        fmt = formats.get((str(props.numId.val), level)) if props is not None and props.numId is not None else None
        if style == "title" or style.startswith("heading"):
            text = f"{'#' if style in ('title', 'heading 1') else '##'} {text}"
        elif fmt in ("decimal", "decimalZero") and level == "0":
            number += 1
            text = f"{number}. {text}"
        elif fmt not in (None, "none") or style.startswith("list"):
            text = f"- {text}"
        lines.append(text)
    return "\n".join(lines)


def read_survey(filename: str, data: bytes) -> Dict[str, Any]:
    found = _read(filename, data)
    past = [q["id"] for q in found["questionnaire"]["questions"] if asks_about_own_past(q)]
    if past:
        found["warnings"].append(f"{', '.join(past)}: asks about the respondent's own past, which an AI agent does not have. "
                                 "Reword it as a judgement, or keep it for people only.")
    return found


def document_text(filename: str, data: bytes) -> str:
    """The plain text of a .pdf, .docx, .md or .txt file."""
    ext = PurePath(filename or "").suffix.lower()
    try:
        text = _pdf_text(data) if ext == ".pdf" else _docx_text(data) if ext == ".docx" else data.decode("utf-8-sig", errors="replace")
    except ImportError as exc:
        raise IntakeError(f"Reading {ext} needs an extra package: pip install 'symphysis[web]' ({exc}).") from exc
    except Exception as exc:  # pdfplumber and python-docx raise many types on a damaged file
        raise IntakeError(f"The {ext} file could not be opened: {type(exc).__name__}: {exc}") from exc
    if not text.strip():
        raise IntakeError("No text was found. A scanned PDF has to go through OCR first.")
    return text


def _read(filename: str, data: bytes) -> Dict[str, Any]:
    ext = PurePath(filename or "").suffix.lower()
    if ext not in EXTENSIONS:
        raise IntakeError(f"'{filename}' is not a supported type. Use {', '.join(EXTENSIONS)}.")
    if len(data) > MAX_BYTES:
        raise IntakeError(f"The file is larger than {MAX_BYTES // 1024 // 1024} MB.")
    if ext in (".lss", ".xml"):
        return read_lss(data)
    return read_text(document_text(filename, data))


__all__ = ["EXTENSIONS", "IntakeError", "MAX_BYTES", "document_text", "read_survey"]
