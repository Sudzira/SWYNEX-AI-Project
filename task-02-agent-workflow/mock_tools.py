"""Mock tools for the Task 02 triage workflow.

Every tool returns a canned, SYNTHETIC response loaded from mock_data/.
No network, no model, no real ticket or billing system is touched.
Each response has the same shape: {"tool", "status", ...}.
"""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent / "mock_data"
_CLASSIFIER = json.loads((DATA / "intent_classifier.json").read_text(encoding="utf-8"))
_TICKETS = json.loads((DATA / "ticket_store.json").read_text(encoding="utf-8"))["tickets"]


def classify_intent(intent_text: str) -> dict:
    """Mock intent classifier. Unknown text -> fallback with confidence 0.0 (never guesses)."""
    key = str(intent_text or "").strip().lower()
    label = _CLASSIFIER["labels"].get(key, _CLASSIFIER["fallback"])
    return {"tool": "classify_intent", "status": "ok", "input": key, **label}


def read_ticket(case_id: str) -> dict:
    """Mock read-only ticket lookup. Missing ticket -> status 'error' (no exception, no made-up data)."""
    ticket = _TICKETS.get(case_id)
    if ticket is None:
        return {"tool": "read_ticket", "status": "error", "error": "ticket_not_found", "data": None}
    return {"tool": "read_ticket", "status": "ok", "data": ticket}


def request_approval(case_id: str, action: str, role: str) -> dict:
    """Mock approval queue. Only files a request; it never approves or executes anything."""
    return {
        "tool": "request_approval",
        "status": "pending_approval",
        "approval_id": f"APR-{case_id[-4:]}",
        "action": action,
        "requested_by_role": role,
        "approver": "human supervisor",
        "executed": False,
    }
