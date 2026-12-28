"""Upload a document, check the questions, add agents, run, stop, read results."""

import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web"))

from test_expert_runtime import GOOD, QUESTIONS, Script

SURVEY = {"id": "s1", "title": "Site data", "instrument": "questionnaire", "questionnaire": QUESTIONS}


def agent(agent_id="a1", **kw):
    return {"agent_id": agent_id, "role": "Site engineer", "role_description": "Runs sites.", "model": {"provider": "ollama", "name": "m"}, **kw}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SURVEYS_ROOT", str(tmp_path / "surveys"))
    monkeypatch.setenv("LIBRARY_ROOT", str(tmp_path / "library"))
    for name in [m for m in sys.modules if m == "backend" or m.startswith("backend.")]:
        del sys.modules[name]
    from fastapi.testclient import TestClient

    from backend.main import app

    return TestClient(app)


def wait(client, *states):
    for _ in range(200):
        status = client.get("/api/surveys/s1/run-status").json()
        if status["status"] in states:
            return status
        time.sleep(0.05)
    raise AssertionError(status)


def test_from_document_to_results(client, monkeypatch):
    parsed = client.post("/api/surveys/parse", files={"file": ("q.txt", b"1. Do you trust sensor logs?\n- Yes\n- No\n")}).json()
    first = parsed["questionnaire"]["questions"][0]
    assert (first["type"], first["options"][1]) == ("single", {"code": "A2", "label": "No"})  # the editor needs codes
    assert client.post("/api/surveys/parse", files={"file": ("q.exe", b"x")}).status_code == 400

    bad = client.post("/api/surveys", json={**SURVEY, "questionnaire": {"questions": [{"text": "x", "type": "single"}]}})
    assert bad.status_code == 422 and "at least two options" in bad.json()["detail"]
    assert client.post("/api/surveys", json=SURVEY).status_code == 200

    card = client.post("/api/surveys/s1/agents", json=agent()).json()
    assert (card["instrument"], card["runtime_backend"]) == ("questionnaire", "expert")
    assert card["did"]["seed_derivation"] is None

    monkeypatch.setattr("symphysis.agent.get_provider", lambda name: Script([GOOD]))
    client.post("/api/surveys/s1/run")
    status = wait(client, "complete")
    assert status["agents"]["a1"]["activity"] == "done"
    assert client.get("/api/surveys/s1/results").json()["combined_results"]["questions"][0]["n_agents"] == 1
    assert client.get("/api/surveys/s1/responses.csv").text.startswith("agent_id,")
    who = client.get("/api/surveys/s1/identities").json()[0]
    assert (who["card"], who["answers"], who["key"]) == ("valid", "valid", "private")
    # Answers were given to the old wording, so the questions are now fixed.
    assert client.put("/api/surveys/s1/questionnaire", json=QUESTIONS).status_code == 409


def test_editing_an_agent_keeps_what_the_form_did_not_send(client):
    client.post("/api/surveys", json=SURVEY)
    before = client.post("/api/surveys/s1/agents", json=agent(
        permissions={"network": ["iso.org"], "max_cost_usd": 2}, harness={"review": False}, runtime_backend="direct_completion")).json()
    after = client.put("/api/surveys/s1/agents/a1", json=agent(role_description="Runs three sites.", model={"provider": "openrouter", "name": "x"})).json()
    assert after["role_description"] == "Runs three sites."
    assert after["permissions"]["network"] == ["iso.org"] and after["permissions"]["max_cost_usd"] == 2
    assert "openrouter" in after["permissions"]["allowed_providers"]
    assert (after["harness"]["review"], after["runtime_backend"], after["did"]) == (False, "direct_completion", before["did"])
    new = client.post("/api/surveys/s1/agents/a1/rotate-key").json()
    assert new["did"]["id"] != before["did"]["id"]


def test_library_agent_takes_the_instrument_of_the_survey(client):
    client.post("/api/surveys", json=SURVEY)
    client.post("/api/library/agents", json=agent("lib"))
    assert client.post("/api/library/agents/lib/assign/s1").json()["instrument"] == "questionnaire"


def test_stop_then_resume(client, monkeypatch):
    client.post("/api/surveys", json=SURVEY)
    for a in ("a1", "a2"):
        client.post("/api/surveys/s1/agents", json=agent(a, harness={"review": False}, sampling={"repeats": 1}))
    hold, entered = threading.Event(), threading.Event()

    class Slow(Script):
        def complete(self, messages, **kw):
            entered.set()
            assert hold.wait(10)
            return super().complete(messages, **kw)

    monkeypatch.setattr("symphysis.agent.get_provider", lambda name: Slow([GOOD]))
    client.post("/api/surveys/s1/run")
    assert entered.wait(10)
    assert client.post("/api/surveys/s1/run").status_code == 409
    assert client.delete("/api/surveys/s1").status_code == 409
    assert client.post("/api/surveys/s1/stop").json()["stopping"]
    hold.set()
    assert "Continue" in wait(client, "stopped")["message"]
    client.post("/api/surveys/s1/run?resume=true")
    status = wait(client, "complete")
    assert status["agents"]["a1"]["detail"] == "kept from the earlier run" and status["agents"]["a2"]["detail"].startswith("1 of 1")


def test_an_agent_skipped_in_the_latest_run_no_longer_counts(client, monkeypatch, tmp_path):
    from symphysis.config import load_survey_config
    from symphysis.orchestrator import regenerate_report
    from symphysis.providers.base import ProviderError

    client.post("/api/surveys", json=SURVEY)
    for a in ("a1", "a2"):
        client.post("/api/surveys/s1/agents", json=agent(a, model={"provider": "openai" if a == "a2" else "ollama", "name": "m"}))
    monkeypatch.setattr("symphysis.agent.get_provider", lambda name: Script([GOOD]))
    client.post("/api/surveys/s1/run")
    wait(client, "complete")

    def second(name):
        if name == "openai":
            raise ProviderError("no key set")
        return Script([GOOD])

    monkeypatch.setattr("symphysis.agent.get_provider", second)
    client.post("/api/surveys/s1/run")
    wait(client, "complete")
    a2 = next(a for a in client.get("/api/surveys/s1/analytics").json()["per_agent"] if a["agent_id"] == "a2")
    assert a2["status"] == "skipped" and "no key set" in a2["detail"]
    again = regenerate_report(load_survey_config(tmp_path / "surveys" / "s1"))
    assert again["agent_panel"]["num_agents"] == 1


def test_a_reading_model_cannot_add_questions():
    from symphysis.intake.assisted import read_with_model

    reply = '{"sections": [{"title": "Trust", "questions": [{"text": "Do you trust it?", "type": "single", "options": ["Yes", "No", "Maybe"]},' \
            '{"text": "How old are you?", "type": "number"}]}]}'
    out = read_with_model("Trust\nDo you  trust it?  yes / no", Script([reply]), "m")
    [q] = out["questionnaire"]["questions"]
    assert [o["label"] for o in q["options"]] == ["Yes", "No"]
    assert any("How old" in w for w in out["warnings"]) and any("Maybe" in w for w in out["warnings"])


def test_word_file_can_be_uploaded_as_knowledge(client, tmp_path):
    import io

    from docx import Document

    client.post("/api/surveys", json=SURVEY)
    buf = io.BytesIO()
    doc = Document()
    doc.add_paragraph("Loggers drift after nine months.")
    doc.save(buf)
    resp = client.post("/api/surveys/s1/knowledge", files={"file": ("note.docx", buf.getvalue())})
    assert resp.status_code == 200, resp.text
    assert "drift" in (tmp_path / "surveys" / "s1" / "knowledge_repo" / "note.md").read_text()


def test_survey_ids_may_hold_a_dot_but_never_leave_the_folder(client):
    assert client.post("/api/surveys", json={**SURVEY, "id": "panel-llama3.1-8b"}).status_code == 200
    assert client.get("/api/surveys/panel-llama3.1-8b").status_code == 200
    for bad in ("..", ".hidden", "a/b", "a\n"):
        assert client.post("/api/surveys", json={**SURVEY, "id": bad}).status_code == 400
