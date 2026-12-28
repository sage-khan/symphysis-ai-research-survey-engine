"""Questions out of plain or Markdown text (also what PDF and DOCX become).

What counts as a question: a numbered line ("3. ...", "Q3) ..."), a line
ending in "?", or either as a heading. What follows it decides the type:

    - option / a) option / ( ) option / [ ] option      single, or multi for [ ] and "select all"
    | row | Agree | Disagree |  table                   matrix
    (1-5), "scale of 1 to 7", 1 = Low ... 5 = High      scale
    "rank ..." with options                             rank
    "how many", "percentage"                            number
    nothing                                             text

An explicit tag at the end of a question, "[scale 1-7]" or "[multi]", wins
over all of this.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

import yaml

_FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*$")
_NUMBERED = re.compile(r"^(?:\*\*)?(?:Q(?:uestion)?\s*)?(\d{1,3}(?:\.\d{1,2})?)\s*[.):]\s+(.+)$", re.I)
_OPTION = re.compile(r"^(?:[-*•◦▪o]\s+)?(?:(\[[ xX]?\]|[☐□❏])|(\(\s?\)|[○◯◌])|[-*•◦▪]|(?:\(?([a-zA-Z])[.)]))\s+(.+)$")
_CRITERION = re.compile(r"^[-*•]\s*([A-Z][A-Z0-9_]{0,11})\s*:\s*(.+)$")
_TAG = re.compile(r"\[\s*(single|multi|scale|rank|number|text)(?:\s+(-?\d+)\s*(?:-|to)\s*(-?\d+))?\s*\]\s*$", re.I)
_RANGE = re.compile(r"(?:\(|\bscale\s+(?:of|from)\s+|\bfrom\s+)(\d{1,3})\s*(?:-|–|to)\s*(\d{1,3})\b", re.I)
_ENDPOINT = re.compile(r"\b(\d{1,3})\s*(?:=|:|\()\s*([A-Za-z][^,;|()=\d]{1,60})")
_MULTI = re.compile(r"(?:select|choose|tick|check|mark)\s+(?:all|any|up to|one or more)|all that apply|more than one", re.I)
_LIMIT = re.compile(r"(?:up to|at most|maximum of|top)\s+(\d+|two|three|four|five)\b", re.I)
_WORDS = {"two": 2, "three": 3, "four": 4, "five": 5}


def _clean(text: str) -> str:
    return " ".join(re.sub(r"(\*\*|__|`)", "", text).split())


def _cells(line: str) -> Optional[List[str]]:
    s = line.strip()
    return [_clean(c) for c in s.strip("|").split("|")] if s.startswith("|") and s.count("|") > 2 else None


def _scale(q: Dict[str, Any], text: str) -> bool:
    m = _RANGE.search(text)
    ends = sorted((int(n), _clean(label).strip(" .")) for n, label in _ENDPOINT.findall(text))
    if not m and len(ends) < 2:
        return False
    lo, hi = (int(m[1]), int(m[2])) if m else (ends[0][0], ends[-1][0])
    if not lo < hi <= 100:
        return False
    names = dict(ends)
    q.update(type="scale", min=lo, max=hi, min_label=names.get(lo, ""), max_label=names.get(hi, ""))
    return True


def _finish(q: Dict[str, Any]) -> Dict[str, Any]:
    """Decide the type from the wording and from what followed the question."""
    options, table, boxes = q.pop("_options"), q.pop("_table"), q.pop("_boxes")
    tag = _TAG.search(q["text"])
    words = f"{q['text']} {q['help']}"
    if tag:
        q["text"] = q["text"][: tag.start()].strip()
        q["type"] = tag[1].lower()
        if tag[2]:
            q["min"], q["max"] = int(tag[2]), int(tag[3])
    elif len(table) >= 2 and len(table[0]) >= 3:
        q.update(type="matrix", options=table[0][1:], rows=[r[0] for r in table[1:]])
        return q
    elif len(options) >= 2:
        q["type"] = "rank" if re.search(r"\brank\b", words, re.I) else "multi" if boxes or _MULTI.search(words) else "single"
    elif _scale(q, words):
        pass
    else:
        q["type"] = "number" if re.search(r"\bhow many\b|\bpercentage\b|\bin years\b|\bnumber of\b", words, re.I) else "text"
    if q["type"] in ("single", "multi", "rank"):
        q["options"] = options
        limit = _LIMIT.search(words)
        if limit and q["type"] != "single":
            q["max_choices"] = _WORDS.get(limit[1].lower()) or int(limit[1])
    return q


def read_text(text: str) -> Dict[str, Any]:
    text = text.replace("\r\n", "\n")
    front: Dict[str, Any] = {}
    m = _FRONT.match(text)
    if m:
        try:
            front = yaml.safe_load(m[1]) or {}
        except yaml.YAMLError:
            front = {}
        front = front if isinstance(front, dict) else {}
        text = text[m.end():]

    title: Optional[str] = front.get("title")
    sections: List[Dict[str, str]] = [{"id": "s1", "title": "Questions", "description": ""}]
    questions: List[Dict[str, Any]] = []
    criteria: List[Dict[str, str]] = []
    current: Optional[Dict[str, Any]] = None
    gap = False

    def start(words: str, number: Optional[str]) -> Dict[str, Any]:
        q = {"id": f"q{(number or str(len(questions) + 1)).replace('.', '_')}", "section": sections[-1]["id"], "text": _clean(words),
             "help": "", "required": not re.search(r"\(optional\)", words, re.I), "_options": [], "_table": [], "_boxes": False}
        questions.append(q)
        return q

    for raw in text.split("\n"):
        line = raw.strip()
        if not line:
            gap = True
            continue
        heading = _HEADING.match(line)
        body = _clean(heading[2]) if heading else line
        numbered = _NUMBERED.match(body)
        criterion = _CRITERION.match(line)
        cells = _cells(line)
        option = None if heading or criterion or cells else _OPTION.match(line)
        if criterion and criterion[1] not in [c["code"] for c in criteria]:
            criteria.append({"code": criterion[1], "label": _clean(criterion[2])})
        if cells:
            if current and not all(re.fullmatch(r":?-*:?", c) for c in cells):
                current["_table"].append(cells)
        elif numbered and (not heading or "?" in body or len(numbered[2]) > 60):
            current = start(numbered[2], numbered[1])
        elif (option or criterion) and current:
            words = _clean(option[4] if option else line.lstrip("-*• "))
            current["_options"].append(words)
            current["_boxes"] = current["_boxes"] or bool(option and option[1])
        elif body.endswith("?") and (not option or not current):
            current = start(option[4] if option else body, None)
        elif heading:
            current = None
            if len(heading[1]) == 1 and not title:
                title = body
            else:
                sections.append({"id": f"s{len(sections) + 1}", "title": body, "description": ""})
        elif current:
            # A wrapped line continues the last thing written; a new paragraph is a note to the question.
            if current["_options"] and not gap:
                current["_options"][-1] += f" {_clean(line)}"
            elif not gap and not current["text"].endswith("?"):
                current["text"] += f" {_clean(line)}"
            elif not current["_options"]:
                current["help"] = f"{current['help']} {_clean(line)}".strip()
        elif len(sections) > 1 and not criterion:
            sections[-1]["description"] = f"{sections[-1]['description']} {_clean(line)}".strip()
        gap = False

    questions = [_finish(q) for q in questions]
    seen: Dict[str, int] = {}
    for q in questions:  # numbering that restarts in each section must not collide
        seen[q["id"]] = seen.get(q["id"], 0) + 1
        if seen[q["id"]] > 1:
            q["id"] = f"{q['id']}_{q['section']}" if seen[q["id"]] == 2 else f"{q['id']}_{seen[q['id']]}"
    warnings: List[str] = []
    if not questions and not criteria:
        warnings.append("No questions or criteria were recognised. Number the questions, or end them with a question mark.")
    elif questions:
        warnings.append("Question types were read from the wording. Check each one before you create the survey.")
    return {"title": title, "questionnaire": {"sections": sections, "questions": questions}, "criteria": criteria,
            "warnings": warnings, "text": text, "id": front.get("id"), "instrument": front.get("instrument")}
