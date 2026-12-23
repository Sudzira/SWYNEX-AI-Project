"""Task 02 - local routing workflow for the simulated support triage agent.

Pipeline for one case (every step is written to a trace):

    receive -> validate -> classify_intent (mock tool) -> policy_gate (Task 01)
            -> act (mock tool, only if the gate allows) -> route

The policy gate and the write-boundary check are imported UNCHANGED from
../task-01-bounded-tools/policy.py, so Task 02 starts from Task 01's output.
Standard library only.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK01 = HERE.parent / "task-01-bounded-tools"
sys.path.insert(0, str(TASK01))

from policy import CONTRACT, ToolNotAvailable, decide, execute  # noqa: E402  (Task 01)
import mock_tools  # noqa: E402

CONFIG = json.loads((HERE / "workflow_config.json").read_text(encoding="utf-8"))
INPUT_FIELDS = ["case_id", "intent", "requested_action", "role"]


class BudgetExceeded(Exception):
    """Raised when a case would use more tool calls than the configured budget."""


def _validate(record: dict):
    """Return an error string, or None if the record is usable. Never fills in missing values."""
    for f in CONTRACT["required_fields"]:
        if not str(record.get(f) or "").strip():
            return f"invalid_input: missing '{f}'"
    if not re.match(CONTRACT["case_id_pattern"], str(record["case_id"])):
        return "invalid_input: bad case_id format"
    return None


def _summary(out):
    """One-line, human-readable summary of an action tool's mock output."""
    if not out:
        return ""
    if out["tool"] == "read_ticket" and out["status"] == "ok":
        d = out["data"]
        return f"{d['subject']} [status={d['status']}, kb={d['kb_article']}]"
    if out["tool"] == "request_approval":
        return f"{out['approval_id']} -> {out['approver']} (executed={out['executed']})"
    return out.get("error", out["status"])


def run_case(record: dict, max_tool_calls=None) -> dict:
    """Run the workflow for one record and return the routing result with its trace."""
    limit = CONFIG["max_tool_calls_per_case"] if max_tool_calls is None else max_tool_calls
    trace, called = [], []
    state = {"gate": None, "action_out": None}

    def step(name, **detail):
        trace.append({"step": len(trace) + 1, "name": name, **detail})

    def call(fn, *args):
        if len(called) >= limit:
            step("budget_check", ok=False, limit=limit, blocked_tool=fn.__name__)
            raise BudgetExceeded(fn.__name__)
        out = fn(*args)
        called.append(out["tool"])
        step("tool_call", tool=out["tool"], status=out["status"], output=out)
        return out

    def finish(decision, route, reason):
        step("route", decision=decision, route=route, reason=reason)
        act = state["action_out"]
        return {
            "case_id": record.get("case_id") or "",
            "decision": decision,
            "route": route,
            "reason": reason,
            "tools_called": ";".join(called),
            "tool_calls": len(called),
            "action_tool_status": act["status"] if act else "not_called",
            "mock_output": _summary(act),
            "trace": trace,
        }

    step("receive", record={k: record.get(k) for k in INPUT_FIELDS})

    err = _validate(record)
    step("validate", ok=err is None, reason=err or "ok")
    if err:
        return finish("deny", "rejected_invalid_input", err)

    try:
        cls = call(mock_tools.classify_intent, record["intent"])

        gate = decide(record)  # Task 01 policy; expected_decision is never read
        state["gate"] = gate
        step("policy_gate", **gate)

        if gate["decision"] == "deny":
            return finish("deny", "refused_human_review", gate["reason"])

        if gate["decision"] == "allow read":
            out = call(mock_tools.read_ticket, record["case_id"])
            state["action_out"] = out
            if out["status"] != "ok":
                return finish("allow read", "human_review", f"tool_error: {out['error']}")
            if cls["confidence"] < CONFIG["min_classifier_confidence"]:
                return finish("allow read", "human_review",
                              f"low_confidence: {cls['category']} ({cls['confidence']})")
            return finish("allow read", "tier1_auto_reply", gate["reason"])

        if gate["decision"] == "require approval":
            # Task 01 executor proves the write tool does NOT run without approval.
            boundary = execute(gate["tool"], record["case_id"], approved=False)
            step("boundary_check", tool=gate["tool"], status=boundary["status"], data=boundary["data"])
            if boundary["status"] != "pending_approval":
                raise RuntimeError("write tool executed without approval")
            out = call(mock_tools.request_approval, record["case_id"],
                       record["requested_action"], record["role"])
            state["action_out"] = out
            return finish("require approval", "approval_queue", gate["reason"])

        return finish("deny", "refused_human_review", f"unhandled_decision: {gate['decision']}")

    except BudgetExceeded as e:
        decision = state["gate"]["decision"] if state["gate"] else "deny"
        return finish(decision, "escalated_budget_exceeded", f"budget_exceeded: {limit} call(s), blocked {e}")


__all__ = ["run_case", "CONFIG", "ToolNotAvailable", "execute"]
