"""Questionnaire results as Markdown and CSV, and one agent's filled-in form."""

from __future__ import annotations

import csv
import io
import json
from typing import Any, Dict, List

from .instruments.questionnaire import _show
from .questionnaire import asks_about_own_past, normalise


def _pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def _cell(text: Any) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def _table(head: List[str], rows: List[List[Any]]) -> List[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(_cell(c) for c in r) + " |" for r in rows] + [""]


def _question(q: Dict[str, Any], r: Dict[str, Any]) -> List[str]:
    lines = [f"### {q['id']}. {q['text']}", ""]
    counts = [f"{r['n_agents']} agents answered"]
    counts += [f"{r[k]} {words}" for k, words in (("n_cannot_judge", "could not judge it"), ("n_no_valid_answer", "gave no valid answer"),
                                                   ("n_not_asked", "were not asked, by its condition")) if r[k]]
    lines += [", ".join(counts) + ".", ""]
    if asks_about_own_past(q):
        lines += ["This question asks about the respondent's own past. An AI agent has none, so read these answers as what the model "
                  "expects of such a person, not as experience.", ""]
    s, labels = r["summary"], {o["code"]: o["label"] for o in q.get("options", [])}
    if not s:
        return lines
    if q["type"] in ("single", "multi"):
        lines += _table(["Option", "Agents"], [[labels[c], _pct(v)] for c, v in s["distribution"].items()])
    elif q["type"] == "matrix":
        rows = {x["code"]: x["label"] for x in q["rows"]}
        lines += _table(["", *labels.values()], [[rows[c], *(_pct(v) for v in x["distribution"].values())] for c, x in s["rows"].items()])
    elif q["type"] == "rank":
        lines += _table(["Option", "Mean rank"], [[labels[c], v] for c, v in sorted(s["mean_rank"].items(), key=lambda kv: kv[1])])
        if s["agreement_w"] is not None:
            lines += [f"Agreement between agents (Kendall's W): {s['agreement_w']}.", ""]
    elif q["type"] in ("scale", "number"):
        spread = f", standard deviation between agents {s['sd_between_agents']}" if s["sd_between_agents"] is not None else ""
        lines += [f"Mean {s['mean']}, median {s['median']}{spread}, agents range from {s['lowest_agent']} to {s['highest_agent']}.", ""]
    if s.get("stability") is not None and q["type"] != "text":
        lines += [f"Agents gave their own most frequent answer in {_pct(s['stability'])} of repeats.", ""]
    return lines


def render(result: Dict[str, Any], questionnaire: Dict[str, Any]) -> str:
    data = normalise(questionnaire)
    by_id = {r["id"]: r for r in result["questions"]}
    panel = result["agent_panel"]
    lines = [f"# {result['title']}", "",
             f"Answers from {panel['num_agents']} AI agents, {panel['num_samples']} completed questionnaires. These are model "
             "answers, not answers from people. Each agent counts once, however many times it was asked.", ""]
    for s in data["sections"]:
        lines += [f"## {s['title']}", ""]
        for q in data["questions"]:
            if q["section"] != s["id"]:
                continue
            r = by_id[q["id"]]
            lines += _question(q, r)
            shown = r["answers"]
            if shown:
                lines += ["<details><summary>Answers and reasons</summary>", ""]
                lines += _table(["Agent", "Repeat", "Answer", "Confidence", "Reason"],
                                [[a["agent_id"], a["sample"] + 1, _show(q, a["answer"]), a.get("confidence") or "", a.get("reason", "")] for a in shown])
                lines += ["</details>", ""]
    return "\n".join(lines)


def render_filled(card: Any, questionnaire: Dict[str, Any], payloads: List[Dict[str, Any]]) -> str:
    lines = [f"# Filled questionnaire: {card.display_name or card.agent_id}", "",
             f"- Role: {card.role}", f"- Model: {card.model.provider}/{card.model.name}", f"- DID: `{card.did.id}`", ""]
    for i, p in enumerate(payloads):
        lines += [f"## Repeat {i + 1} (options shown {p.get('option_order', 'as written')})", ""]
        for q in normalise(questionnaire)["questions"]:
            entry = p["answers"].get(q["id"])
            if entry:
                cited = f" Sources: {', '.join(entry['sources'])}." if entry.get("sources") else ""
                lines += [f"**{q['id']}. {q['text']}**", "", f"{_show(q, entry['answer'])} ({entry.get('confidence') or 'no'} confidence)", "",
                          f"{entry.get('reason', '')}{cited}", ""]
            elif q["id"] in (p.get("unanswered") or {}):
                lines += [f"**{q['id']}. {q['text']}**", "", "No valid answer: " + " ".join(p["unanswered"][q["id"]]), ""]
    return "\n".join(lines) if payloads else "\n".join(lines) + "\nNo valid questionnaire was completed; the conversation log says why.\n"


def to_csv(result: Dict[str, Any], questionnaire: Dict[str, Any]) -> str:
    """One row per agent, repeat and question (matrix: per row of it)."""
    questions = {q["id"]: q for q in normalise(questionnaire)["questions"]}
    models = {m["agent_id"]: m for m in result["agent_panel"]["per_agent_meta"]}
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["agent_id", "role", "model", "repeat", "question", "row", "type", "answer_code", "answer_text", "confidence", "reason", "sources"])
    # A spreadsheet would run a text that starts like a formula.
    safe = lambda t: f"'{t}" if isinstance(t, str) and t[:1] in "=+-@\t\r" and t else t  # noqa: E731
    for r in result["questions"]:
        q = questions[r["id"]]
        for a in r["answers"]:
            m = models.get(a["agent_id"], {})
            cells = a["answer"].items() if isinstance(a["answer"], dict) else [("", a["answer"])]
            for row, value in cells:
                code = "" if value is None or q["type"] == "text" else json.dumps(value) if isinstance(value, list) else value
                text = _show({**q, "type": "single"}, value)
                w.writerow([a["agent_id"], safe(m.get("role", "")), f"{m.get('provider')}/{m.get('model')}", a["sample"] + 1, q["id"], row, q["type"],
                            code, safe(text), a.get("confidence") or "", safe(a.get("reason", "")), " ".join(a.get("sources") or [])])
    return buf.getvalue()
