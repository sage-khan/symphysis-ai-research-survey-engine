"""LimeSurvey structure export (.lss).

The file is a set of tables (<groups>, <questions>, <subquestions>,
<answers>, and in newer versions *_l10ns tables with the texts), linked by
gid, qid and parent_qid. Type letters are LimeSurvey's own, from
application/models/Question.php (QT_* constants).
"""

from __future__ import annotations

import html
import re
from typing import Any, Dict, List

_YES_NO = [("Y", "Yes"), ("N", "No")]
_FIXED = {  # question types whose answer options LimeSurvey does not store
    "Y": _YES_NO,
    "C": [("Y", "Yes"), ("U", "Uncertain"), ("N", "No")],
    "E": [("I", "Increase"), ("S", "Same"), ("D", "Decrease")],
    "A": [(str(i), str(i)) for i in range(1, 6)],
    "B": [(str(i), str(i)) for i in range(1, 11)],
    "G": [("F", "Female"), ("M", "Male")],
}
_SINGLE, _ARRAY, _TEXT = set("L!OYG"), set("FABCEH"), set("STU")
_SKIPPED = {"X": "a text display", "*": "an equation", "|": "a file upload", "I": "a language switch", "1": "a dual-scale array",
            ":": "an array of numbers", ";": "an array of texts"}


def _plain(text: str | None) -> str:
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", text or "", flags=re.S | re.I)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())


def _rows(root: Any, table: str) -> List[Dict[str, str]]:
    return [{f.tag: f.text or "" for f in row} for row in root.findall(f"./{table}/rows/row")]


def read_lss(data: bytes) -> Dict[str, Any]:
    from lxml import etree

    from . import IntakeError

    try:
        root = etree.fromstring(data, etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False))
    except etree.XMLSyntaxError as exc:
        raise IntakeError(f"This is not a readable LimeSurvey file: {exc}") from exc

    settings = _rows(root, "surveys_languagesettings")
    base = next((r.get("language") for r in _rows(root, "surveys") if r.get("language")), None)
    settings.sort(key=lambda r: r.get("surveyls_language") != base)
    lang = base or (settings[0].get("surveyls_language") if settings else None)

    def texts(table: str, key: str) -> Dict[str, Dict[str, str]]:
        """Localised texts, keyed by the row they belong to; base language wins."""
        rows = _rows(root, table)
        rows.sort(key=lambda r: r.get("language") == lang)
        return {r[key]: r for r in rows if key in r}

    q_text, a_text, g_text = texts("question_l10ns", "qid"), texts("answer_l10ns", "aid"), texts("group_l10ns", "gid")
    in_lang = lambda r: r.get("language", lang) in (lang, "")  # noqa: E731 - older exports repeat each row per language
    order = lambda key: lambda r: int(r.get(key) or 0)  # noqa: E731

    groups = sorted(filter(in_lang, _rows(root, "groups")), key=order("group_order"))
    questions = list(filter(in_lang, _rows(root, "questions")))
    children: Dict[str, List[Dict[str, str]]] = {}
    for s in sorted(filter(in_lang, _rows(root, "subquestions")), key=order("question_order")):
        children.setdefault(s["parent_qid"], []).append(
            {"code": s["title"], "label": _plain(q_text.get(s["qid"], s).get("question")) or s["title"]})
    options: Dict[str, List[Dict[str, str]]] = {}
    for a in sorted(filter(in_lang, _rows(root, "answers")), key=order("sortorder")):
        options.setdefault(a["qid"], []).append(
            {"code": a["code"], "label": _plain(a_text.get(a.get("aid", ""), a).get("answer")) or a["code"]})
    limits = {(r["qid"], r["attribute"]): r.get("value", "") for r in _rows(root, "question_attributes") if "qid" in r and "attribute" in r}

    group_pos = {g["gid"]: i for i, g in enumerate(groups)}
    questions.sort(key=lambda r: (group_pos.get(r.get("gid", ""), 0), int(r.get("question_order") or 0)))
    out: List[Dict[str, Any]] = []
    warnings: List[str] = []
    for r in questions:
        qid, code, kind = r["qid"], r["title"], r.get("type", "")
        words = q_text.get(qid, r)
        q: Dict[str, Any] = {"id": code, "section": f"g{r.get('gid')}", "text": _plain(words.get("question")) or code,
                             "help": _plain(words.get("help")), "required": r.get("mandatory", "N") in ("Y", "S")}
        fixed = [{"code": c, "label": label} for c, label in _FIXED.get(kind, [])]
        limit = limits.get((qid, "max_answers"), "")
        max_choices = int(limit) if limit.isdigit() and int(limit) else None
        parts = children.get(qid, [])
        if kind in _SKIPPED or kind not in _SINGLE | _ARRAY | _TEXT | set("5MPRNDKQJ"):
            warnings.append(f"{code} was left out: it is {_SKIPPED.get(kind, f'of the unknown type {kind!r}')}.")
            continue
        if kind == "5":
            q.update(type="scale", min=1, max=5)
        elif kind in _SINGLE:
            q.update(type="single", options=fixed or options.get(qid, []))
        elif kind in "MP":
            q.update(type="multi", options=parts, max_choices=max_choices)
        elif kind == "R":
            q.update(type="rank", options=options.get(qid) or parts, max_choices=max_choices)
        elif kind in _ARRAY:
            opts = fixed or options.get(qid, [])
            # In an "array by column" the subquestions are still stored as rows; only the display is turned.
            q.update(type="matrix", rows=parts, options=opts)
        elif kind in "KQ":  # several short fields under one question: one question per field
            for p in parts:
                out.append({**q, "id": f"{code}_{p['code']}", "type": "number" if kind == "K" else "text", "text": f"{q['text']} {p['label']}"})
            continue
        else:
            q.update(type="number" if kind == "N" else "text")
        condition = (r.get("relevance") or "1").strip()
        if condition not in ("1", ""):
            simple = re.fullmatch(r"\(*\s*(\w+?)(?:\.NAOK)?\s*==\s*[\"'](\w+)[\"']\s*\)*", condition)
            earlier = next((o for o in out if simple and o["id"] == simple[1]), None)
            if earlier and simple[2] in [o["code"] for o in earlier.get("options", [])]:
                q["show_if"] = {"question": simple[1], "in": [simple[2]]}
            else:
                warnings.append(f"{code} has a condition that could not be carried over, so it is always asked: {condition}")
        out.append(q)

    if not out:
        warnings.append("No questions were found in this LimeSurvey file.")
    title = _plain(settings[0].get("surveyls_title")) if settings else None
    sections = [{"id": f"g{g['gid']}", "title": _plain(g_text.get(g["gid"], g).get("group_name")) or f"Section {i}",
                 "description": _plain(g_text.get(g["gid"], g).get("description"))} for i, g in enumerate(groups, 1)]
    return {
        "title": title,
        "questionnaire": {"sections": sections or [{"id": s, "title": "Questions"} for s in sorted({q["section"] for q in out})],
                          "questions": out},
        "criteria": [{"code": q["id"], "label": q["text"]} for q in out],
        "warnings": warnings,
        "text": "",
    }
