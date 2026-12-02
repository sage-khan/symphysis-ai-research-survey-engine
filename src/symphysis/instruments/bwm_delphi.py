"""Best-Worst Method, Delphi feedback round.

Round 2 of a Delphi study over a flat BWM comparison. Each agent sees the
same comparison and criterion definitions as in round 1, its own round-1
answer, and the anonymised group result of round 1 (supplied by the survey,
never computed here). It is asked to keep or revise its answer and to say
why. No other agent's model, role or name is shown.

instrument_params, beyond those of the flat BWM instrument:
- round1_answers: {agent_id: {sample_idx (as str): payload}} or the path of
  a JSON file holding that mapping (round1_answers_file). A sample's
  round-1 answer is matched by the agent id the Agent injects as
  `_agent_id` and by `_round1_sample` (the round-1 repeat this card stands
  for, set per card through survey.yaml's per-agent params or a card id
  suffix "-r<k>").
- group_feedback: the anonymised group result, plain text.

The answer schema is the flat BWM schema plus "changed" (bool) and
"change_reason" (str). "changed" must agree with whether the ratings or the
best/worst choice actually differ from the round-1 answer; a mismatch is a
validation error sent back for repair.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List

from .base import InstrumentResult
from .bwm import BWMInstrument

_ROUND2_TASK = """\
This is the second round of a Delphi study. In the first round you answered \
the comparison below. A Delphi round lets each participant see the anonymised \
group result and then keep or revise their own answer. Revise only if the \
group result gives you a reason you find convincing from your own expertise; \
keeping your answer is equally acceptable. Do not move towards the group \
just because it is the group.

Your first-round answer:
{own_answer}

Anonymised group result of the first round (all participants pooled):
{group_feedback}

Now give your second-round answer to the same comparison, following the same \
rules as before.

{round1_task}

Add two more fields to the JSON object:
  "changed": true if your best, worst or any rating differs from your \
first-round answer, false if you keep it exactly,
  "change_reason": "<why you kept or revised it, in one to three sentences>"
"""


def _load_round1(params: Dict[str, Any]) -> Dict[str, Any]:
    if "round1_answers" in params:
        return params["round1_answers"]
    path = params.get("round1_answers_file")
    if not path:
        raise ValueError("bwm_delphi needs round1_answers or round1_answers_file in instrument_params")
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _round1_key(params: Dict[str, Any]) -> tuple[str, str]:
    agent_id = params.get("_agent_id")
    if not agent_id:
        raise ValueError("bwm_delphi needs the agent id (_agent_id), injected by Agent.run")
    sample = params.get("_round1_sample")
    m = re.search(r"-r(\d+)$", agent_id)
    base = agent_id[: m.start()] if m else agent_id
    if sample is None:
        sample = int(m.group(1)) - 1 if m else 0
    return base, str(sample)


def own_round1_answer(params: Dict[str, Any]) -> Dict[str, Any]:
    base, sample = _round1_key(params)
    answers = _load_round1(params)
    try:
        return answers[base][sample]
    except KeyError as exc:
        raise ValueError(f"no round-1 answer for agent {base}, sample {sample}") from exc


def _render_answer(ans: Dict[str, Any], codes: List[str], labels: Dict[str, str]) -> str:
    lines = [f"- Most important (best): {ans['best']} ({labels.get(ans['best'], ans['best'])})",
             f"- Least important (worst): {ans['worst']} ({labels.get(ans['worst'], ans['worst'])})",
             "- Best-to-Others: " + ", ".join(f"{c}={ans['best_to_others'][c]}" for c in codes),
             "- Others-to-Worst: " + ", ".join(f"{c}={ans['others_to_worst'][c]}" for c in codes)]
    if ans.get("reasoning"):
        lines.append(f"- Your reason then: {ans['reasoning']}")
    return "\n".join(lines)


class BWMDelphiInstrument(BWMInstrument):
    name = "bwm_delphi"
    needs_agent_id = True

    def build_messages(self, agent_role_description: str, context_chunks: List[str], params: Dict[str, Any]) -> List[Dict[str, str]]:
        round1 = super().build_messages(agent_role_description, context_chunks, params)
        codes: List[str] = params["dimensions"]
        labels: Dict[str, str] = params.get("dimension_labels", {})
        own = own_round1_answer(params)
        user = _ROUND2_TASK.format(
            own_answer=_render_answer(own, codes, labels),
            group_feedback=params.get("group_feedback", "(none supplied)"),
            round1_task=round1[1]["content"],
        )
        return [round1[0], {"role": "user", "content": user}]

    def parse(self, raw_text: str, params: Dict[str, Any]) -> InstrumentResult:
        result = super().parse(raw_text, params)
        data, errors = result.payload, list(result.errors)
        if not data:
            return result
        if not isinstance(data.get("changed"), bool):
            errors.append('"changed" must be true or false')
        if not isinstance(data.get("change_reason"), str) or not data.get("change_reason", "").strip():
            errors.append('"change_reason" must be a non-empty string')
        if not errors:
            own = own_round1_answer(params)
            differs = any(data[k] != own[k] for k in ("best", "worst")) or any(
                data[v].get(c) != own[v].get(c) for v in ("best_to_others", "others_to_worst") for c in params["dimensions"]
            )
            if differs != data["changed"]:
                errors.append(
                    f'"changed" is {str(data["changed"]).lower()} but the answer '
                    + ("differs from" if differs else "is identical to")
                    + " your first-round answer; set it to match what you actually did"
                )
        return InstrumentResult(valid=not errors, payload=data, errors=errors)
