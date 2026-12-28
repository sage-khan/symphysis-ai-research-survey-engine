"""An agent's signed statement about its own answers, and the check of it.

Written right after the agent finishes: which card, prompt and model it
used, and the SHA-256 of every answer file, signed with the agent's key.
Changing an answer, swapping a card or moving results to another agent
breaks it. It says who holds the key and what they produced, not that a
particular model really generated the text.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .card_signature import canonical, card_status
from .credentials import verify_credential
from .did import AgentIdentity

FILENAME = "attestation.json"


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _answers(agent_dir: Path) -> Dict[str, str]:
    files = sorted((agent_dir / "samples").glob("sample_*.json")) + [agent_dir / "result.json", agent_dir / "prompt.md"]
    return {str(p.relative_to(agent_dir)): _hash(p) for p in files if p.exists()}


def card_hash(card: Dict[str, Any]) -> str:
    return hashlib.sha256(canonical(card)).hexdigest()


def write(agent_dir: Path, survey_id: str, card: Dict[str, Any], identity: Optional[AgentIdentity]) -> None:
    path = agent_dir / FILENAME
    if identity is None:
        path.unlink(missing_ok=True)
        return
    statement = {"surveyId": survey_id, "cardSha256": card_hash(card), "model": f"{card['model']['provider']}/{card['model']['name']}",
                 "files": _answers(agent_dir)}
    path.write_text(json.dumps(identity.issue_credential("SurveyAnswers", statement), indent=2), encoding="utf-8")


def verify_agent(card_path: Path) -> Dict[str, Any]:
    """{"card", "answers", "key", "problems"} for one agent of a survey."""
    card = json.loads(card_path.read_text(encoding="utf-8"))
    agent_dir = card_path.parent / card["agent_id"]
    status, problems = card_status(card), []
    if status == "changed":
        problems.append("The card was changed after it was signed.")
    answers = "none"
    if (agent_dir / "result.json").exists():
        answers = "unsigned"
        if (agent_dir / FILENAME).exists():
            vc = json.loads((agent_dir / FILENAME).read_text(encoding="utf-8"))
            said = vc.get("credentialSubject", {})
            if not verify_credential(vc):
                problems.append("The signature on the answers is not valid.")
            elif vc.get("issuer") != card["did"]["id"]:
                problems.append("The answers were signed by a different identity than this card's.")
            else:
                now = _answers(agent_dir)
                changed = sorted(k for k in {**now, **said.get("files", {})} if now.get(k) != said.get("files", {}).get(k))
                if changed:
                    problems.append(f"Changed since the agent signed: {', '.join(changed)}.")
                if said.get("cardSha256") != card_hash(card):
                    problems.append("The card is not the one these answers were made with.")
            answers = "valid" if not [p for p in problems if "card was changed" not in p] else "changed"
    return {"agent_id": card["agent_id"], "did": card["did"]["id"], "web": card["did"].get("web"), "card": status, "answers": answers,
            "key": "published seed" if card["did"].get("seed_derivation") else "private", "problems": problems}


def verify_survey(survey_dir: Path) -> List[Dict[str, Any]]:
    return [verify_agent(p) for p in sorted((survey_dir / "agents").glob("*.json"))]
