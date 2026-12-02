"""Choice grid: one categorical choice for each of many described items.

Built for the routing task of the TrustRouter agent panel (December 2026), in
which an expert reads a number of described construction records and chooses
one storage option for each, but nothing in it is specific to that study. The
wording comes from the survey, in the words of the human questionnaire:

instrument_params:
- intro: text shown once before the items (for example the storage decision
  and how the evidence is described)
- pages: [{"header": text, "items": [{"code": str, "text": str}, ...]}, ...]
  shown in the given order; a page header is the text a human reads above the
  rows of that page
- options: [{"code": str, "text": str}, ...], the same for every item
- question: the question asked of every item (optional)

Answer schema: {"answers": {item_code: option_code, ...}, "reasoning": str,
"sources_used": [...]}. Every item must get exactly one known option code;
unknown or missing items are validation errors sent back for repair.
"""

from __future__ import annotations

from typing import Any, Dict, List

from .base import InstrumentResult
from .bwm import extract_answer_object

_TASK = """\
{intro}

{pages}

For every item above, choose exactly one of these options, written as its code:
{options}

Answer every item ({n_items} in total), from your own professional judgement. \
Then state your reasoning honestly: what moved an item from one option to \
another in your answers, in enough detail that a reviewer can follow it.{sources_instruction}

Respond with ONLY a JSON object, no other text, in exactly this shape:
{{
  "answers": {{{answer_example}}},
  "reasoning": "<the actual logic behind your choices, for the audit log>",
  "sources_used": ["general_knowledge"]
}}
"""


def item_codes(params: Dict[str, Any]) -> List[str]:
    return [it["code"] for page in params["pages"] for it in page["items"]]


class ChoiceGridInstrument:
    name = "choice_grid"

    def build_messages(self, agent_role_description: str, context_chunks: List[str], params: Dict[str, Any]) -> List[Dict[str, str]]:
        question = params.get("question", "")
        blocks = []
        for page in params["pages"]:
            rows = "\n\n".join(f"Item {it['code']}:\n{it['text']}" for it in page["items"])
            blocks.append(f"{page['header']}\n\n{rows}" + (f"\n\n{question}" if question else ""))
        codes = item_codes(params)
        opts = params["options"]
        if context_chunks:
            sources_instruction = (' If you drew on the reference material below, list its exact labels in '
                                   '"sources_used"; add "general_knowledge" for your own background knowledge.')
        else:
            sources_instruction = ' You were not given any reference material, so set "sources_used" to ["general_knowledge"].'
        task = _TASK.format(
            intro=params.get("intro", "").strip(),
            pages="\n\n=====\n\n".join(blocks),
            options="\n".join(f"- {o['code']}: {o['text']}" for o in opts),
            n_items=len(codes),
            sources_instruction=sources_instruction,
            answer_example=", ".join(f'"{c}": "<option code>"' for c in codes),
        )
        user = task
        if context_chunks:
            user += "\n\nReference material:\n\n" + "\n\n---\n\n".join(context_chunks)
        return [{"role": "system", "content": agent_role_description}, {"role": "user", "content": user}]

    def parse(self, raw_text: str, params: Dict[str, Any]) -> InstrumentResult:
        data, parse_error = extract_answer_object(raw_text, required_key="answers")
        if data is None:
            return InstrumentResult(valid=False, payload={}, errors=[parse_error])
        errors: List[str] = []
        answers = data.get("answers")
        if not isinstance(answers, dict):
            return InstrumentResult(valid=False, payload=data, errors=['"answers" must be an object of item code to option code'])
        codes, options = item_codes(params), {o["code"] for o in params["options"]}
        missing = [c for c in codes if c not in answers]
        unknown = [c for c in answers if c not in codes]
        if missing:
            errors.append(f"no answer for items {missing}; answer every item")
        if unknown:
            errors.append(f"unknown item codes {unknown}; use only {codes}")
        bad = {c: v for c, v in answers.items() if c in codes and v not in options}
        if bad:
            errors.append(f"answers {bad} are not option codes; use only {sorted(options)}")
        if not isinstance(data.get("reasoning"), str) or not data.get("reasoning", "").strip():
            errors.append('"reasoning" must be a non-empty string')
        if "sources_used" in data and not isinstance(data["sources_used"], list):
            errors.append('"sources_used" must be a list')
        return InstrumentResult(valid=not errors, payload=data, errors=errors)
