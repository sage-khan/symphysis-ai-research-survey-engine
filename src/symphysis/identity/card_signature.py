"""Signatures on Agent Cards.

Built the way the Agent2Agent protocol signs its cards (section 8.4): the
card without its `signatures` field is written as canonical JSON (RFC 8785)
and signed as a detached JSON Web Signature (RFC 7515), here with EdDSA and
the agent's own did:key. A valid signature shows that the holder of that
key wrote exactly this card. It does not show that the card is harmless.
"""

from __future__ import annotations

import base64
import json
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .did import AgentIdentity, verify_signature


def _json(value: Any) -> str:
    if isinstance(value, dict):
        keys = sorted(value, key=lambda k: k.encode("utf-16-be"))
        return "{" + ",".join(f"{_json(k)}:{_json(value[k])}" for k in keys) + "}"
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(map(_json, value)) + "]"
    if isinstance(value, float):
        # RFC 8785 writes numbers as JavaScript does: 1.0 is 1, 1e-07 is 1e-7.
        if value.is_integer() and abs(value) < 1e21:
            return str(int(value))
        text = json.dumps(value, allow_nan=False)
        return format(Decimal(text), "f") if 1e-6 <= abs(value) < 1e-4 else text.replace("e-0", "e-")
    return json.dumps(value, ensure_ascii=False)


def canonical(data: Dict[str, Any]) -> bytes:
    return _json(data).encode("utf-8")


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _signing_input(card: Dict[str, Any], protected: str) -> bytes:
    body = canonical({k: v for k, v in card.items() if k != "signatures"})
    return f"{protected}.{_b64(body)}".encode()


def sign_card(card: Dict[str, Any], identity: Optional[AgentIdentity]) -> List[Dict[str, str]]:
    if identity is None:
        return []
    kid = f"{identity.did}#{identity.did.split(':')[-1]}"
    protected = _b64(canonical({"alg": "EdDSA", "kid": kid}))
    return [{"protected": protected, "signature": _b64(identity.sign(_signing_input(card, protected)))}]


def card_status(card: Dict[str, Any]) -> str:
    """'valid', 'unsigned' or 'changed'. Only the card's own DID counts: a
    signature by any other key does not vouch for it."""
    signatures = card.get("signatures")
    if not signatures:
        return "unsigned"
    try:
        for s in signatures:
            header = json.loads(_unb64(s["protected"]))
            if header.get("alg") != "EdDSA" or header.get("kid", "").split("#")[0] != card["did"]["id"]:
                continue
            if verify_signature(card["did"]["id"], _signing_input(card, s["protected"]), _unb64(s["signature"])):
                return "valid"
    except (KeyError, TypeError, ValueError):
        pass
    return "changed"
