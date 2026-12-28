"""An ordinary survey as plain data: sections and typed questions.

The shape is JSON/YAML friendly because it lives inside survey.yaml under
instrument_params["questionnaire"]:

    {"sections":  [{"id": "s1", "title": "...", "description": "..."}],
     "questions": [{"id": "q1", "section": "s1", "type": "single", "text": "...",
                    "help": "", "required": true,
                    "options": [{"code": "A1", "label": "..."}],   # single, multi, matrix, rank
                    "rows":    [{"code": "R1", "label": "..."}],   # matrix
                    "min": 1, "max": 5, "min_label": "", "max_label": "",  # scale, number
                    "max_choices": 3,                               # multi, rank
                    "show_if": {"question": "q0", "in": ["Y"]}}]}

`normalise` is the only way in: every reader, the web form and the
instrument pass through it, so a survey that saves is a survey that runs.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

TYPES = ("single", "multi", "scale", "matrix", "rank", "number", "text")
_CHOICE_TYPES = ("single", "multi", "matrix", "rank")
_MAX_SCALE_POINTS = 101


class QuestionnaireError(ValueError):
    """The questionnaire cannot run as given; `problems` lists every reason."""

    def __init__(self, problems: List[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


def _code(value: Any, fallback: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(value or "").strip()).strip("_") or fallback


def _items(raw: Any, prefix: str) -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    for i, item in enumerate(raw or [], 1):
        if isinstance(item, dict):
            label = str(item.get("label") or item.get("code") or "").strip()
            code = _code(item.get("code"), f"{prefix}{i}")
        else:
            label, code = str(item).strip(), f"{prefix}{i}"
        if label:
            out.append({"code": code, "label": label})
    return out


def with_codes(draft: Dict[str, Any]) -> Dict[str, Any]:
    """A draft someone still has to edit: options and rows get the shape of a
    saved questionnaire, and faults stay for the editor to show."""
    for q in draft.get("questions", []):
        for key, prefix in (("options", "A"), ("rows", "R")):
            if q.get(key):
                q[key] = _items(q[key], prefix)
    return draft


def _duplicates(values: List[str]) -> List[str]:
    return sorted({v for v in values if values.count(v) > 1})


def normalise(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Fill defaults and check everything; raises QuestionnaireError listing
    every problem at once, worded for the person who will fix the file."""
    problems: List[str] = []
    if not isinstance(raw, dict):
        raise QuestionnaireError(["The questionnaire must be an object with a 'questions' list."])
    sections = [
        {"id": _code(s.get("id"), f"s{i}"), "title": str(s.get("title") or f"Section {i}").strip(),
         "description": str(s.get("description") or "").strip()}
        for i, s in enumerate(raw.get("sections") or [{"id": "s1", "title": "Questions"}], 1)
    ]
    section_ids = [s["id"] for s in sections]
    problems += [f"Section id '{d}' is used twice." for d in _duplicates(section_ids)]

    questions: List[Dict[str, Any]] = []
    for i, q in enumerate(raw.get("questions") or [], 1):
        qid = _code(q.get("id"), f"q{i}")
        kind = q.get("type")
        text = str(q.get("text") or "").strip()
        out: Dict[str, Any] = {"id": qid, "section": q.get("section") or section_ids[0], "type": kind, "text": text,
                               "help": str(q.get("help") or "").strip(), "required": bool(q.get("required", True))}
        if not text:
            problems.append(f"{qid}: the question has no text.")
        if kind not in TYPES:
            problems.append(f"{qid}: unknown type {kind!r}; use one of {', '.join(TYPES)}.")
        if out["section"] not in section_ids:
            problems.append(f"{qid}: section '{out['section']}' does not exist.")
        if kind in _CHOICE_TYPES:
            out["options"] = _items(q.get("options"), "A")
            if len(out["options"]) < 2:
                problems.append(f"{qid}: a {kind} question needs at least two options.")
            problems += [f"{qid}: option code '{d}' is used twice." for d in _duplicates([o["code"] for o in out["options"]])]
        if kind == "matrix":
            out["rows"] = _items(q.get("rows"), "R")
            if not out["rows"]:
                problems.append(f"{qid}: a matrix question needs at least one row.")
            problems += [f"{qid}: row code '{d}' is used twice." for d in _duplicates([r["code"] for r in out["rows"]])]
        if kind in ("multi", "rank") and q.get("max_choices"):
            out["max_choices"] = int(q["max_choices"])
        if kind in ("scale", "number"):
            lo, hi = q.get("min"), q.get("max")
            if kind == "scale":
                lo, hi = 1 if lo is None else int(lo), 5 if hi is None else int(hi)
                out["min_label"], out["max_label"] = str(q.get("min_label") or ""), str(q.get("max_label") or "")
                if hi - lo + 1 > _MAX_SCALE_POINTS:
                    problems.append(f"{qid}: a scale can have at most {_MAX_SCALE_POINTS} points; use type 'number'.")
            out["min"], out["max"] = lo, hi
            if lo is not None and hi is not None and lo >= hi:
                problems.append(f"{qid}: the minimum ({lo}) must be below the maximum ({hi}).")
        if q.get("show_if"):
            cond = q["show_if"]
            earlier = next((e for e in questions if e["id"] == cond.get("question")), None)
            if earlier is None:
                problems.append(f"{qid}: shown only after question '{cond.get('question')}', which does not come before it.")
            elif earlier["type"] not in ("single", "multi"):
                problems.append(f"{qid}: a condition can only depend on a single or multi question.")
            else:
                unknown = set(cond.get("in") or []) - {o["code"] for o in earlier["options"]}
                if unknown or not cond.get("in"):
                    problems.append(f"{qid}: the condition names options that '{earlier['id']}' does not have: {sorted(unknown)}.")
            out["show_if"] = {"question": cond.get("question"), "in": list(cond.get("in") or [])}
        questions.append(out)

    if not questions:
        problems.append("The questionnaire has no questions.")
    problems += [f"Question id '{d}' is used twice." for d in _duplicates([q["id"] for q in questions])]
    if problems:
        raise QuestionnaireError(problems)
    used = {q["section"] for q in questions}
    return {"sections": [s for s in sections if s["id"] in used], "questions": questions}


_OWN_PAST = re.compile(r"\b(have|did|had) you\b|\bhow (often|many times) (do|did|have) you\b|\byour (age|gender|salary|years of)\b", re.IGNORECASE)


def asks_about_own_past(q: Dict[str, Any]) -> bool:
    """A question about what the respondent did, met or is. An AI agent has
    no such past, so its answer is an invention in the voice of the role."""
    return bool(_OWN_PAST.search(q["text"]))


def is_visible(q: Dict[str, Any], answers: Dict[str, Any]) -> bool:
    cond = q.get("show_if")
    if not cond:
        return True
    given = (answers.get(cond["question"]) or {}).get("answer")
    return bool(set(given if isinstance(given, list) else [given]) & set(cond["in"]))


def check_answer(q: Dict[str, Any], value: Any) -> List[str]:
    """Problems with one answer value, each saying what to send instead.
    None means "I cannot judge this", which is always allowed: an expert who
    does not know must be able to say so."""
    if value is None:
        return []
    qid, kind = q["id"], q["type"]
    codes = [o["code"] for o in q.get("options", [])]
    if kind == "single":
        return [] if value in codes else [f"{qid}: answer must be one of {codes}, got {value!r}."]
    if kind in ("multi", "rank"):
        if not isinstance(value, list) or any(v not in codes for v in value):
            return [f"{qid}: answer must be a list of codes from {codes}, got {value!r}."]
        problems = [f"{qid}: '{d}' appears twice."
                    for d in _duplicates(value)]
        limit = q.get("max_choices")
        if limit and len(value) > limit:
            problems.append(f"{qid}: choose at most {limit}, got {len(value)}.")
        if kind == "rank" and len(value) != min(limit or len(codes), len(codes)):
            problems.append(f"{qid}: rank {min(limit or len(codes), len(codes))} options, first is highest; got {len(value)}.")
        return problems
    if kind == "matrix":
        rows = [r["code"] for r in q["rows"]]
        if not isinstance(value, dict):
            return [f"{qid}: answer must be an object with one option code per row {rows}."]
        problems = [f"{qid}: row '{r}' is missing." for r in rows if r not in value]
        problems += [f"{qid}: row '{r}' is not part of this question." for r in value if r not in rows]
        return problems + [f"{qid}: row '{r}' must be one of {codes}, got {v!r}."
                           for r, v in value.items() if r in rows and v is not None and v not in codes]
    if kind in ("scale", "number"):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
            return [f"{qid}: answer must be a number, got {value!r}."]
        if kind == "scale" and value != int(value):
            return [f"{qid}: answer must be a whole number, got {value!r}."]
        lo, hi = q.get("min"), q.get("max")
        if (lo is not None and value < lo) or (hi is not None and value > hi):
            return [f"{qid}: answer must be between {lo} and {hi}, got {value}."]
        return []
    return [] if isinstance(value, str) and value.strip() else [f"{qid}: answer must be a non-empty text."]


def answer_schema(q: Dict[str, Any]) -> Dict[str, Any]:
    """JSON schema of one answer value, for providers that can constrain
    their output. Ranges are left to check_answer: not every provider's
    schema dialect accepts minimum/maximum."""
    codes = [o["code"] for o in q.get("options", [])]
    pick = {"type": "string", "enum": codes}
    kind = q["type"]
    if kind == "single":
        value: Dict[str, Any] = pick
    elif kind in ("multi", "rank"):
        value = {"type": "array", "items": pick}
    elif kind == "matrix":
        rows = [r["code"] for r in q["rows"]]
        value = {"type": "object", "properties": {r: pick for r in rows}, "required": rows, "additionalProperties": False}
    elif kind == "scale":
        value = {"type": "integer", "enum": list(range(q["min"], q["max"] + 1))}
    else:
        value = {"type": "number" if kind == "number" else "string"}
    return {"anyOf": [value, {"type": "null"}]}
