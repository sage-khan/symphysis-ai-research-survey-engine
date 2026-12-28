"""did:web: an agent's public key published at a web address.

`did:web:example.org:agents:a1` is the file
https://example.org/agents/a1/did.json. The agent keeps its did:key, which
signs everything and can be checked offline. The web identity adds that
whoever controls the address vouches for that key, and nothing more.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, Tuple
from urllib.parse import quote, unquote, urlsplit

import requests

_NAME = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9._-]*")
_HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z][a-z0-9-]*[a-z0-9](?::\d{1,5})?")  # a domain name, never an IP address
_MAX_BYTES = 64 * 1024


class DidWebError(ValueError):
    """The identity cannot be made, written or looked up."""


def did_web(base_url: str, agent_id: str) -> str:
    """The did:web of an agent whose site is served at base_url."""
    url = urlsplit(base_url)
    parts = [p for p in url.path.split("/") if p] + ["agents", agent_id]
    if url.scheme != "https" or not _HOST.fullmatch(url.netloc.lower()) or url.query or url.fragment:
        raise DidWebError(f"{base_url} is not a plain https address with a domain name.")
    if not all(_NAME.fullmatch(p) for p in parts):
        raise DidWebError("The address and the agent id may only hold letters, digits, dots, hyphens and underscores.")
    return ":".join(["did", "web", quote(url.netloc.lower(), safe="")] + parts)


def did_url(did: str) -> str:
    """The address of the document of a did:web."""
    method, _, rest = did.partition("did:web:")
    host, *path = rest.split(":")
    host = unquote(host).lower()
    if method or not _HOST.fullmatch(host) or not all(_NAME.fullmatch(p) for p in path):
        raise DidWebError(f"{did} is not a did:web this app can look up.")
    return f"https://{host}/{'/'.join(path or ['.well-known'])}/did.json"


def document(did: str, did_key: str, public_key_multibase: str) -> Dict[str, Any]:
    key_id = f"{did}#{public_key_multibase}"
    return {
        "@context": ["https://www.w3.org/ns/did/v1", "https://w3id.org/security/multikey/v1"],
        "id": did,
        "alsoKnownAs": [did_key],
        "verificationMethod": [{"id": key_id, "type": "Multikey", "controller": did,
                                "publicKeyMultibase": public_key_multibase}],
        "assertionMethod": [key_id],
    }


def _names_key(doc: Any, did: str, did_key: str) -> bool:
    """Whether the document of `did` lists the key as one that signs statements."""
    if not isinstance(doc, dict) or doc.get("id") != did:
        return False
    signs = [m if isinstance(m, dict) else {"id": m} for m in doc.get("assertionMethod") or []]
    listed = {m["id"]: m for m in doc.get("verificationMethod") or [] if isinstance(m, dict) and "id" in m}
    return any({**listed.get(m.get("id"), {}), **m}.get("publicKeyMultibase") == did_key.removeprefix("did:key:") for m in signs)


def write(site: Path, did: str, did_key: str, public_key_multibase: str, *, replace: bool) -> Path:
    """Write the document into the site folder. A name that already belongs to
    another key is refused unless `replace` says it is the same agent."""
    path = site / "agents" / did.split(":")[-1] / "did.json"
    if path.exists() and not replace and not _names_key(json.loads(path.read_text(encoding="utf-8")), did, did_key):
        raise DidWebError(f"{path} already belongs to another agent. Give this agent a different id.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document(did, did_key, public_key_multibase), indent=2) + "\n", encoding="utf-8")
    return path


def check(did: str, did_key: str) -> Tuple[str, str]:
    """('confirmed' | 'mismatch' | 'unreachable', reason). Looks the document
    up online. No redirects: the address in the DID has to answer itself."""
    try:
        url = did_url(did)
    except DidWebError as exc:
        return "mismatch", str(exc)
    try:
        with requests.get(url, timeout=10, allow_redirects=False, stream=True) as r:
            if r.status_code != 200:
                return "unreachable", f"{url} answered {r.status_code}"
            body = r.raw.read(_MAX_BYTES + 1, decode_content=True)
    except (requests.RequestException, OSError) as exc:
        return "unreachable", f"{url} could not be read ({type(exc).__name__})"
    try:
        good = len(body) <= _MAX_BYTES and _names_key(json.loads(body), did, did_key)
    except (ValueError, TypeError, AttributeError):
        good = False
    return ("confirmed", "") if good else ("mismatch", f"{url} does not name this agent's key")
