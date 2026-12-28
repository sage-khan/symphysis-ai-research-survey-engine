import json
import stat

import pytest

from symphysis.agent_card import AgentCardError, ModelSpec, load_card, new_card, rotate_key, signer_for
from symphysis.identity import keystore
from symphysis.identity.card_signature import canonical, card_status
from symphysis.identity.credentials import verify_credential


def card(**kw):
    return new_card("a1", "Engineer", "d", "p.txt", ModelSpec("ollama", "m"), **kw)


def test_new_agents_get_a_private_key_that_is_not_in_the_card(tmp_path):
    c = card()
    c.write(tmp_path / "a1.json")
    text = (tmp_path / "a1.json").read_text()
    key_file = keystore._path(c.did.id)
    assert key_file.read_bytes().hex() not in text and c.did.seed_derivation is None
    assert stat.S_IMODE(key_file.stat().st_mode) == 0o600
    assert card().did.id != c.did.id


def test_a_signed_card_shows_any_change(tmp_path):
    path = tmp_path / "a1.json"
    card().write(path)
    data = json.loads(path.read_text())
    assert card_status(data) == "valid"
    data["role"] = "Someone else"
    assert card_status(data) == "changed"


def test_a_signature_by_another_key_does_not_count(tmp_path):
    a, b = card(), card()
    a.write(tmp_path / "a.json")
    b.write(tmp_path / "b.json")
    forged = json.loads((tmp_path / "a.json").read_text())
    forged["signatures"] = json.loads((tmp_path / "b.json").read_text())["signatures"]
    assert card_status(forged) == "changed"


def test_a_card_edited_where_its_key_is_missing_is_written_unsigned(tmp_path, monkeypatch):
    path = tmp_path / "a1.json"
    card().write(path)
    monkeypatch.setenv("SYMPHYSIS_KEYSTORE", str(tmp_path / "elsewhere"))
    c = load_card(path)
    assert signer_for(c) is None
    c.write(path)
    assert card_status(json.loads(path.read_text())) == "unsigned"
    with pytest.raises(AgentCardError):
        rotate_key(c)


def test_cards_with_a_published_seed_keep_their_did_and_can_sign():
    c = card(did_seed="old-seed")
    assert c.did.id == card(did_seed="old-seed").did.id
    assert signer_for(c).did == c.did.id


def test_key_change_is_signed_by_the_old_key(tmp_path):
    c = card()
    old = c.did.id
    rotate_key(c).write(tmp_path / "a1.json")
    back = load_card(tmp_path / "a1.json")
    assert back.did.id != old and card_status(json.loads((tmp_path / "a1.json").read_text())) == "valid"
    assert verify_credential(back.did.rotation) and back.did.rotation["issuer"] == old
    assert back.did.rotation["credentialSubject"]["newDid"] == back.did.id


def test_canonical_json_follows_rfc_8785():
    assert canonical({"b": 1.0, "a": [0.7, 1e-7, 0.00002, 1e21, True, None], "é": "ü\n"}).decode() == \
        '{"a":[0.7,1e-7,0.00002,1e+21,true,null],"b":1,"é":"ü\\n"}'
