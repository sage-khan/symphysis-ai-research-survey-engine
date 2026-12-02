"""Tests for the features added for the December 2026 TrustRouter agent panel:
robust answer extraction, best-to-worst consistency, the Delphi round
instrument, typed per-sample outcomes, Ollama options and fingerprint, and
replacement of stale samples on rerun."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from symphysis.guardrails import run_with_guardrails
from symphysis.instruments.bwm import BWMInstrument, extract_answer_object
from symphysis.instruments.bwm_delphi import BWMDelphiInstrument
from symphysis.providers.base import ProviderError, ProviderResponse

CODES = ["A", "B", "C"]
PARAMS = {"dimensions": CODES, "dimension_labels": {"A": "Alpha", "B": "Beta", "C": "Gamma"}}
GOOD = {"best": "A", "worst": "C", "best_to_others": {"A": 1, "B": 3, "C": 6},
        "others_to_worst": {"A": 6, "B": 2, "C": 1}, "reasoning": "r"}


def test_think_block_with_braces_is_ignored():
    raw = "<think>maybe {\"best\": \"B\"} or {x}</think>\n```json\n" + json.dumps(GOOD) + "\n```"
    obj, err = extract_answer_object(raw, "best")
    assert err == "" and obj["best"] == "A"


def test_prose_with_braces_before_answer():
    raw = "I considered {A, B} first. Final: " + json.dumps(GOOD)
    assert BWMInstrument().parse(raw, PARAMS).valid


def test_unclosed_leading_think():
    raw = "thinking about {it}...</think>" + json.dumps(GOOD)
    assert BWMInstrument().parse(raw, PARAMS).valid


def test_consistency_check_is_opt_in_and_catches_mismatch():
    bad = json.loads(json.dumps(GOOD))
    bad["others_to_worst"]["A"] = 5  # BO[C]=6 but OW[A]=5
    assert BWMInstrument().parse(json.dumps(bad), PARAMS).valid
    res = BWMInstrument().parse(json.dumps(bad), {**PARAMS, "require_bwm_consistency": True})
    assert not res.valid and any("same number" in e for e in res.errors)


def test_consistency_requires_best_to_worst_largest():
    bad = json.loads(json.dumps(GOOD))
    bad["best_to_others"]["B"] = 7
    res = BWMInstrument().parse(json.dumps(bad), {**PARAMS, "require_bwm_consistency": True})
    assert any("largest" in e for e in res.errors)


def test_descriptions_reach_the_prompt():
    msgs = BWMInstrument().build_messages("role", [], {**PARAMS, "dimension_descriptions": {"A": "the first one"}})
    assert "- A: Alpha. the first one" in msgs[1]["content"]


def _delphi_params(agent_id="ag-r2"):
    return {**PARAMS, "_agent_id": agent_id, "group_feedback": "A 0.6, B 0.3, C 0.1",
            "round1_answers": {"ag": {"1": GOOD, "0": {**GOOD, "best_to_others": {"A": 1, "B": 2, "C": 6}}}}}


def test_delphi_prompt_shows_own_matching_repeat_and_group():
    msgs = BWMDelphiInstrument().build_messages("role", [], _delphi_params())
    u = msgs[1]["content"]
    assert "Best-to-Others: A=1, B=3, C=6" in u and "A 0.6, B 0.3, C 0.1" in u


def test_delphi_changed_flag_must_match():
    inst = BWMDelphiInstrument()
    kept = {**GOOD, "changed": False, "change_reason": "still right"}
    assert inst.parse(json.dumps(kept), _delphi_params()).valid
    lie = {**GOOD, "changed": True, "change_reason": "moved"}
    assert not inst.parse(json.dumps(lie), _delphi_params()).valid
    moved = {**GOOD, "best_to_others": {"A": 1, "B": 2, "C": 6}, "changed": True, "change_reason": "group"}
    assert inst.parse(json.dumps(moved), _delphi_params()).valid


class _Seq:
    def __init__(self, items):
        self.items = list(items)

    def complete(self, messages, **kw):
        item = self.items.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def _run(provider, repeats=3):
    return run_with_guardrails(provider, BWMInstrument(), [{"role": "user", "content": "x"}], PARAMS,
                               model="m", temperature=0.3, max_tokens=10, top_p=1.0, seed=1, repeats=repeats,
                               max_retries_on_malformed=2, agreement_threshold=0.0,
                               provider_kwargs={"options": {"num_ctx": 16384}})


def test_typed_outcomes():
    ok = ProviderResponse(text=json.dumps(GOOD), finish_reason="stop")
    empty = ProviderResponse(text="", finish_reason="length")
    run = _run(_Seq([ok, ProviderError("timeout"), empty, ok]), repeats=3)
    outcomes = [o["outcome"] for o in run.sample_outcomes]
    assert outcomes == ["success", "harness_error", "harness_error"]
    assert [o["seed"] for o in run.sample_outcomes] == [1, 2, 3]
    assert len(run.accepted) == 1


def test_model_failure_after_retries():
    bad = ProviderResponse(text="no json here", finish_reason="stop")
    run = _run(_Seq([bad, bad, bad]), repeats=1)
    assert run.sample_outcomes[0]["outcome"] == "model_failure" and run.sample_outcomes[0]["attempts"] == 3


def test_ollama_options_and_fingerprint(monkeypatch):
    from symphysis.providers import ollama_provider as op

    sent = {}

    class R:
        def __init__(self, data):
            self.data = data

        def json(self):
            return self.data

        def raise_for_status(self):
            pass

    def post(url, json=None, timeout=None):
        sent.update(json)
        return R({"message": {"content": "{}", "thinking": "t"}, "done_reason": "stop", "eval_count": 5})

    def get(url, timeout=None):
        if url.endswith("/api/version"):
            return R({"version": "0.40.15"})
        return R({"models": [{"name": "phi4:14b", "digest": "abc", "size": 1, "details": {"quantization_level": "Q4_K_M"}}]})

    monkeypatch.setattr(op.requests, "post", post)
    monkeypatch.setattr(op.requests, "get", get)
    r = op.OllamaProvider(base_url="http://x").complete([], model="phi4:14b", temperature=0.3, max_tokens=9,
                                                        options={"num_ctx": 16384}, think="low")
    assert sent["options"]["num_ctx"] == 16384 and sent["think"] == "low"
    assert r.raw["_engine"]["digest"] == "abc" and r.raw["_engine"]["ollama_version"] == "0.40.15"


def test_stale_samples_removed_on_rerun(tmp_path):
    from symphysis.audit.logger import SurveyStorage

    st = SurveyStorage(tmp_path)
    ok = ProviderResponse(text=json.dumps(GOOD), finish_reason="stop", raw={"prompt_eval_count": 3})
    st.write_guarded_run("ag", _run(_Seq([ok, ok, ok])), instrument_params=PARAMS)
    assert len(list((tmp_path / "agents/ag/samples").glob("sample_*.json"))) == 3
    st.write_guarded_run("ag", _run(_Seq([ok]), repeats=1), instrument_params=PARAMS)
    assert len(list((tmp_path / "agents/ag/samples").glob("sample_*.json"))) == 1
    res = json.loads((tmp_path / "agents/ag/result.json").read_text())
    assert res["consistency"][0]["consistency_ratio"] >= 0 and res["sample_outcomes"][0]["outcome"] == "success"


# --- choice_grid (routing task of the December 2026 panel) ---------------------------------------------------------
from symphysis.instruments.choice_grid import ChoiceGridInstrument

_GRID = {"intro": "Intro.", "options": [{"code": "DB", "text": "Database"}, {"code": "HASH", "text": "Hash"}],
         "pages": [{"header": "Page A", "items": [{"code": "A1", "text": "a1"}, {"code": "A2", "text": "a2"}]},
                   {"header": "Page B", "items": [{"code": "B1", "text": "b1"}]}]}


def test_choice_grid_prompt_lists_every_item_and_option():
    m = ChoiceGridInstrument().build_messages("role", [], _GRID)
    u = m[1]["content"]
    for c in ("A1", "A2", "B1", "- DB: Database", "- HASH: Hash", "(3 in total)"):
        assert c in u


def test_choice_grid_parse_valid_and_errors():
    inst = ChoiceGridInstrument()
    ok = inst.parse('<think>{x}</think>{"answers": {"A1": "DB", "A2": "HASH", "B1": "DB"}, "reasoning": "r"}', _GRID)
    assert ok.valid and ok.payload["answers"]["A2"] == "HASH"
    bad = inst.parse('{"answers": {"A1": "DB", "A2": "FULL", "C9": "DB"}, "reasoning": ""}', _GRID)
    assert not bad.valid
    msg = " ".join(bad.errors)
    assert "B1" in msg and "C9" in msg and "FULL" in msg and "reasoning" in msg
