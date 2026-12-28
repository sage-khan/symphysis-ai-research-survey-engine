import io
import json

import pytest
import requests
from typer.testing import CliRunner

from symphysis.agent_card import ModelSpec, load_card, new_card
from symphysis.cli import app
from symphysis.identity import did_web
from symphysis.identity.card_signature import card_status

URL = "https://example.org/repo"
runner = CliRunner()


def make(tmp_path, agent_id="a1", folder="agents", **kw):
    path = tmp_path / folder / f"{agent_id}.json"
    path.parent.mkdir(exist_ok=True)
    new_card(agent_id, "Engineer", "d", "p.txt", ModelSpec("ollama", "m"), **kw).write(path)
    return path


def publish(tmp_path, path, url=URL):
    return runner.invoke(app, ["publish-did", str(path), "--url", url, "--site", str(tmp_path / "site")])


def serve(monkeypatch, body, status=200):
    class Reply:
        status_code = status
        raw = type("Raw", (io.BytesIO,), {"read": lambda self, n, decode_content: io.BytesIO.read(self, n)})(body)
        __enter__ = lambda self: self  # noqa: E731
        __exit__ = lambda self, *a: None  # noqa: E731

    def get(url, **kw):
        assert url == "https://example.org/repo/agents/a1/did.json" and kw["allow_redirects"] is False
        return Reply()
    monkeypatch.setattr(requests, "get", get)


def test_did_and_address():
    assert did_web.did_web(URL + "/", "a1") == "did:web:example.org:repo:agents:a1"
    assert did_web.did_url("did:web:example.org") == "https://example.org/.well-known/did.json"
    port = did_web.did_web("https://example.org:8443", "a1")
    assert port == "did:web:example.org%3A8443:agents:a1"
    assert did_web.did_url(port) == "https://example.org:8443/agents/a1/did.json"


@pytest.mark.parametrize("url,agent", [("http://example.org", "a"), ("https://127.0.0.1", "a"), ("https://localhost", "a"),
                                       ("https://u@example.org", "a"), (URL, ".."), (URL, "a/b"), (URL, "a:b")])
def test_unsafe_addresses_and_names_are_refused(url, agent):
    with pytest.raises(did_web.DidWebError):
        did_web.did_web(url, agent)


@pytest.mark.parametrize("did", ["did:key:z6Mk", "did:web:127.0.0.1:a", "did:web:example.org:..", "did:web:example.org%2Fx:a",
                                 "did:web:example.org:%2e%2e", "did:web:"])
def test_unsafe_dids_are_never_looked_up(did, monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *a, **k: pytest.fail("looked up"))
    assert did_web.check(did, "did:key:z6Mk")[0] == "mismatch"


def test_publish_then_verify(tmp_path, monkeypatch):
    path = make(tmp_path)
    assert publish(tmp_path, path).exit_code == 0
    card = load_card(path)
    assert card.did.web == "did:web:example.org:repo:agents:a1" and card_status(json.loads(path.read_text())) == "valid"
    body = (tmp_path / "site/agents/a1/did.json").read_bytes()

    serve(monkeypatch, body)
    ok = runner.invoke(app, ["verify", str(tmp_path)])
    assert ok.exit_code == 0 and "confirmed" in ok.output

    serve(monkeypatch, b"", status=404)
    gone = runner.invoke(app, ["verify", str(tmp_path)])
    assert gone.exit_code == 0 and "unreachable" in gone.output

    for bad in (b"<html>", b"[]", b"x" * 70_000, body.replace(card.did.public_key_multibase.encode(), b"zOther")):
        serve(monkeypatch, bad)
        assert runner.invoke(app, ["verify", str(tmp_path)]).exit_code == 1
    monkeypatch.setattr(requests, "get", lambda *a, **k: pytest.fail("looked up"))
    assert runner.invoke(app, ["verify", str(tmp_path), "--offline"]).exit_code == 0


def test_key_change_keeps_the_address_and_needs_publishing_again(tmp_path, monkeypatch):
    path = make(tmp_path)
    publish(tmp_path, path)
    doc = tmp_path / "site/agents/a1/did.json"
    assert "publish-did again" in runner.invoke(app, ["rotate-key", str(path)]).output
    card = load_card(path)
    serve(monkeypatch, doc.read_bytes())
    assert did_web.check(card.did.web, card.did.id)[0] == "mismatch"
    assert publish(tmp_path, path).exit_code == 0
    serve(monkeypatch, doc.read_bytes())
    assert did_web.check(card.did.web, card.did.id)[0] == "confirmed"


def test_publish_refusals(tmp_path, monkeypatch):
    first = make(tmp_path)
    publish(tmp_path, first)
    before = (tmp_path / "site/agents/a1/did.json").read_text()
    same_name = make(tmp_path, folder="other")
    assert "another agent" in publish(tmp_path, same_name).output
    assert (tmp_path / "site/agents/a1/did.json").read_text() == before and load_card(same_name).did.web is None
    assert "published seed" in publish(tmp_path, make(tmp_path, "seeded", did_seed="s")).output
    answered = make(tmp_path, "answered")
    (tmp_path / "agents/answered").mkdir()
    (tmp_path / "agents/answered/result.json").write_text("{}")
    assert "before it runs" in publish(tmp_path, answered).output
    monkeypatch.setenv("SYMPHYSIS_KEYSTORE", str(tmp_path / "elsewhere"))
    assert "not on this machine" in publish(tmp_path, make_unsigned(tmp_path, monkeypatch)).output


def make_unsigned(tmp_path, monkeypatch):
    path = make(tmp_path, "nokey")
    monkeypatch.setenv("SYMPHYSIS_KEYSTORE", str(tmp_path / "empty"))
    return path


def test_cards_without_a_web_identity_are_written_as_before(tmp_path):
    assert "web" not in json.loads(make(tmp_path).read_text())["did"]
