"""Private keys of agents created on this machine.

One file per DID, readable by its owner only, outside every survey folder
so that a shared or zipped survey never carries a key. The place is
SYMPHYSIS_KEYSTORE, or ~/.symphysis/keys.

shortcut: keys are plain files guarded by file permissions, encrypt them if
the machine is shared by people who must not sign for each other.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Optional

from .did import AgentIdentity


def _dir() -> Path:
    return Path(os.environ.get("SYMPHYSIS_KEYSTORE") or Path.home() / ".symphysis" / "keys")


def _path(did: str) -> Path:
    return _dir() / f"{hashlib.sha256(did.encode()).hexdigest()[:32]}.key"


def save(identity: AgentIdentity) -> None:
    folder = _dir()
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(_path(identity.did), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(identity._sk.private_bytes_raw())


def load(did: str, agent_id: str) -> Optional[AgentIdentity]:
    path = _path(did)
    if not path.is_file():
        return None
    identity = AgentIdentity._from_private_bytes(agent_id, path.read_bytes(), deterministic=False)
    return identity if identity.did == did else None
