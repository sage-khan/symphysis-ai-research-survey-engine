"""Panel results for ordinary questionnaires.

The unit is the agent. Repeats of one agent are not independent opinions,
so each agent's repeats are first reduced to one contribution, and agents
then count equally however many repeats they gave.
"""

from __future__ import annotations

import statistics
from typing import Any, Dict, List, Optional

from ..questionnaire import is_visible, normalise


def _shares(per_agent: List[List[Any]], codes: List[Any]) -> Dict[str, float]:
    """Each agent spreads a weight of one over what it said."""
    return {str(c): round(sum(sum(v == c for v in vs) / len(vs) for vs in per_agent) / len(per_agent), 4) for c in codes}


def _stability(per_agent: List[List[Any]]) -> Optional[float]:
    """How often an agent repeated its own most frequent answer; None when
    nobody was asked twice."""
    repeated = [vs for vs in per_agent if len(vs) > 1]
    return round(sum(max(vs.count(v) for v in vs) / len(vs) for vs in repeated) / len(repeated), 4) if repeated else None


def _choice(per_agent: List[List[Any]], codes: List[Any]) -> Dict[str, Any]:
    shares = _shares(per_agent, codes)
    top = max(shares, key=lambda c: shares[c])
    return {"distribution": shares, "top": top, "top_share": shares[top], "stability": _stability(per_agent)}


def _numeric(per_agent: List[List[float]]) -> Dict[str, Any]:
    means = [statistics.fmean(vs) for vs in per_agent]
    return {"mean": round(statistics.fmean(means), 4), "median": round(statistics.median(means), 4),
            "sd_between_agents": round(statistics.stdev(means), 4) if len(means) > 1 else None,
            "lowest_agent": round(min(means), 4), "highest_agent": round(max(means), 4), "stability": _stability(per_agent)}


def _kendalls_w(rows: List[List[float]]) -> Optional[float]:
    """Agreement between rankings, 0 (none) to 1 (identical), for complete rankings."""
    m, n = len(rows), len(rows[0])
    if m < 2 or n < 2:
        return None
    totals = [sum(r[i] for r in rows) for i in range(n)]
    mean = sum(totals) / n
    # Mean ranks over an agent's repeats can tie, which lowers the largest possible spread; correct for it.
    ties = sum(sum(t**3 - t for t in (r.count(v) for v in set(r))) for r in rows)
    denominator = m**2 * (n**3 - n) - m * ties
    return round(12 * sum((t - mean) ** 2 for t in totals) / denominator, 4) if denominator else None


def _ranked(values: List[float]) -> List[float]:
    order = sorted(values)
    return [order.index(v) + (order.count(v) + 1) / 2 for v in values]


def _summary(q: Dict[str, Any], per_agent: List[List[Any]]) -> Dict[str, Any]:
    kind, codes = q["type"], [o["code"] for o in q.get("options", [])]
    if kind == "single":
        return _choice(per_agent, codes)
    if kind == "multi":
        return {"distribution": {c: round(sum(sum(c in v for v in vs) / len(vs) for vs in per_agent) / len(per_agent), 4) for c in codes},
                "stability": _stability(per_agent)}
    if kind == "matrix":
        rows = {}
        for r in q["rows"]:
            given = [vs for vs in ([v[r["code"]] for v in vals if v.get(r["code"]) is not None] for vals in per_agent) if vs]
            if given:
                rows[r["code"]] = {"n_agents": len(given), **_choice(given, codes)}
        return {"rows": rows}
    if kind == "scale":
        return {**_numeric(per_agent), "distribution": _shares(per_agent, list(range(q["min"], q["max"] + 1)))}
    if kind == "number":
        return _numeric(per_agent)
    if kind == "rank":
        # An option an agent left off its list (only possible with a limit) takes the mean of the places left over.
        def place(v: List[str], c: str) -> float:
            return v.index(c) + 1 if c in v else (len(v) + 1 + len(codes)) / 2

        means = [[statistics.fmean(place(v, c) for v in vs) for c in codes] for vs in per_agent]
        return {"mean_rank": {c: round(statistics.fmean(m[i] for m in means), 4) for i, c in enumerate(codes)},
                "agreement_w": _kendalls_w([_ranked(m) for m in means]), "stability": _stability(per_agent)}
    return {}


def solve(questionnaire: Dict[str, Any], samples: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """`samples` are {"agent_id", "sample", "payload"}. One entry per question,
    with how many agents answered, could not judge, or gave no valid answer."""
    out = []
    for q in normalise(questionnaire)["questions"]:
        by_agent: Dict[str, Dict[str, List[Any]]] = {}
        answers = []
        for s in samples:
            entry = s["payload"]["answers"].get(q["id"])
            state = by_agent.setdefault(s["agent_id"], {"given": [], "null": [], "failed": []})
            if entry is None:
                if q["id"] in (s["payload"].get("unanswered") or {}) and is_visible(q, s["payload"]["answers"]):
                    state["failed"].append(1)
                continue
            answers.append({"agent_id": s["agent_id"], "sample": s["sample"], **entry})
            state["null" if entry["answer"] is None else "given"].append(entry["answer"])
        per_agent = [st["given"] for st in by_agent.values() if st["given"]]
        out.append({
            "id": q["id"], "type": q["type"], "text": q["text"], "section": q["section"],
            "n_agents": len(per_agent),
            "n_cannot_judge": sum(bool(st["null"]) and not st["given"] for st in by_agent.values()),
            "n_no_valid_answer": sum(bool(st["failed"]) and not st["given"] and not st["null"] for st in by_agent.values()),
            "n_not_asked": sum(not any(st.values()) for st in by_agent.values()),
            "summary": _summary(q, per_agent) if per_agent else None,
            "answers": answers,
        })
    return out
