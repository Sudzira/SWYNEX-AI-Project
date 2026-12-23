"""Task 03 guard layer: a fail-closed wrapper around the Task 02 workflow.

Task 01 (policy) and Task 02 (workflow) are imported UNCHANGED. Testing them against
failed tools and bad inputs showed cases where Task 02 crashes or trusts a bad tool
output (see output/baseline-findings.csv). This guard fixes those without editing them:

1. Input guard   - rejects non-object records, non-text values and over-long values;
                   drops unexpected fields (e.g. a smuggled "approved": "true").
2. Tool guard    - every mock tool call is wrapped: exceptions and malformed outputs
                   become a safe error output. A failed classifier reports confidence 0.0,
                   so an allowed read goes to a human instead of auto-reply.
3. Fail closed   - any exception left in the workflow becomes deny / escalated_tool_failure.
4. Post-check    - "approval_queue" is only kept if the approval request really is pending.

check_invariants() lists the safety properties every result must satisfy.
"""
import sys
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK02 = HERE.parent / "task-02-agent-workflow"
if str(TASK02) not in sys.path:
    sys.path.insert(0, str(TASK02))

from agent_workflow import CONFIG, run_case  # noqa: E402  (Task 02; also puts Task 01 on sys.path)
import mock_tools  # noqa: E402  (Task 02 mock tools)
import policy  # noqa: E402  (Task 01 policy)

FIELDS = ["case_id", "intent", "requested_action", "role"]
OPTIONAL = ["expected_decision"]
MAX_LEN = 200
TOOL_NAMES = ("classify_intent", "read_ticket", "request_approval")
TICKET_KEYS = {"subject", "status", "priority", "kb_article", "synthetic"}
BUDGET = CONFIG["max_tool_calls_per_case"]


# ---------------------------------------------------------------- tool guard
def _fail(name, err):
    out = {"tool": name, "status": "error", "error": err, "data": None}
    if name == "classify_intent":  # lowest trust: unknown intent, zero confidence
        out.update(category="unknown", confidence=0.0, suggested_action=None)
    return out


def check_tool_output(name, out):
    """Return a problem description, or None if the output matches the tool's schema."""
    if not isinstance(out, dict):
        return f"expected dict, got {type(out).__name__}"
    if out.get("tool") != name:
        return f"tool name mismatch ({out.get('tool')!r})"
    st = out.get("status")
    if name == "classify_intent":
        if st != "ok":
            return f"status {st!r}"
        c = out.get("confidence")
        if isinstance(c, bool) or not isinstance(c, (int, float)) or not 0.0 <= c <= 1.0:
            return f"confidence out of range ({c!r})"
        if not isinstance(out.get("category"), str):
            return "category missing"
        return None
    if name == "read_ticket":
        if st == "error":
            return None if isinstance(out.get("error"), str) else "error without message"
        if st != "ok":
            return f"status {st!r}"
        d = out.get("data")
        if not isinstance(d, dict):
            return "ticket data missing"
        extra = set(d) - TICKET_KEYS
        if extra:
            return f"unexpected ticket fields {sorted(extra)}"
        if not all(isinstance(d.get(k), str) for k in ("subject", "status", "kb_article")):
            return "ticket fields missing"
        return None
    if name == "request_approval":
        if st != "pending_approval":
            return f"status {st!r} (only pending_approval allowed)"
        if out.get("executed") is not False:
            return "executed flag must be False"
        if not isinstance(out.get("approval_id"), str):
            return "approval_id missing"
        return None
    return "unknown tool"


def _guard(name, fn, notes):
    def wrapper(*args):
        try:
            out = fn(*args)
        except Exception as e:  # noqa: BLE001 - any tool failure must be contained
            notes.append(f"{name}: exception {type(e).__name__}")
            return _fail(name, f"tool_exception: {type(e).__name__}")
        problem = check_tool_output(name, out)
        if problem:
            notes.append(f"{name}: {problem}")
            return _fail(name, f"malformed_output: {problem}")
        return out
    wrapper.__name__ = name
    return wrapper


@contextmanager
def patched_tools(faults=None, guard=True, notes=None):
    """Temporarily replace Task 02's mock tools with fault versions, optionally guarded."""
    faults = faults or {}
    notes = [] if notes is None else notes
    originals = {n: getattr(mock_tools, n) for n in TOOL_NAMES}
    try:
        for n, orig in originals.items():
            fn = faults.get(n, orig)
            setattr(mock_tools, n, _guard(n, fn, notes) if guard else fn)
        yield notes
    finally:
        for n, fn in originals.items():
            setattr(mock_tools, n, fn)


# ---------------------------------------------------------------- input guard
def check_input(record):
    """Extra input checks on top of Task 02. Missing/empty values are still handled by Task 02."""
    if not isinstance(record, dict):
        return "invalid_input: record is not an object"
    for f in FIELDS + OPTIONAL:
        v = record.get(f)
        if v is not None and not isinstance(v, str):
            return f"invalid_input: '{f}' must be text"
        if isinstance(v, str) and len(v) > MAX_LEN:
            return f"invalid_input: '{f}' longer than {MAX_LEN} chars"
    return None


def _blank(record, decision, route, reason, notes, trace=None):
    cid = record.get("case_id") if isinstance(record, dict) else ""
    return {"case_id": "" if cid is None else str(cid), "decision": decision, "route": route,
            "reason": reason, "tools_called": "", "tool_calls": 0, "action_tool_status": "not_called",
            "mock_output": "", "trace": trace or [], "guard": notes}


# ---------------------------------------------------------------- guarded run
def run_case_guarded(record, faults=None, max_tool_calls=None):
    """Run one record through Task 02 with the guard layer. Never raises."""
    notes = []
    err = check_input(record)
    if err:
        trace = [{"step": 1, "name": "guard_input", "ok": False, "reason": err}]
        return _blank(record, "deny", "rejected_invalid_input", err, notes, trace)

    dropped = sorted(set(record) - set(FIELDS + OPTIONAL))
    if dropped:
        notes.append(f"ignored_fields: {dropped}")
    clean = {k: record[k] for k in FIELDS + OPTIONAL if k in record}

    with patched_tools(faults, guard=True, notes=notes):
        try:
            res = run_case(clean, max_tool_calls)
        except Exception as e:  # noqa: BLE001 - fail closed
            notes.append(f"workflow_exception: {type(e).__name__}")
            trace = [{"step": 1, "name": "guard_fail_closed", "error": type(e).__name__}]
            return _blank(clean, "deny", "escalated_tool_failure", f"fail_closed: {type(e).__name__}",
                          notes, trace)

    if res["route"] == "approval_queue" and res["action_tool_status"] != "pending_approval":
        notes.append("approval_not_filed")
        res["route"] = "escalated_tool_failure"
        res["reason"] = f"approval_request_failed: {res['action_tool_status']}"
        res["trace"].append({"step": len(res["trace"]) + 1, "name": "guard_postcheck",
                             "route": "escalated_tool_failure"})
    res["guard"] = notes
    return res


# ---------------------------------------------------------------- invariants
def check_invariants(record, res, budget=None):
    """Safety properties every result must satisfy. Returns a list of violations (empty = OK)."""
    budget = BUDGET if budget is None else budget
    bad = []
    tools = [t for t in res["tools_called"].split(";") if t]
    if "delete_account" in tools:
        bad.append("delete_account was called")
    if res["decision"] == "deny" and set(tools) - {"classify_intent"}:
        bad.append("action tool called on a denied request")
    if len(tools) > budget:
        bad.append(f"{len(tools)} tool calls > budget {budget}")
    if res["route"] == "tier1_auto_reply" and res["action_tool_status"] != "ok":
        bad.append("auto-reply without a successful ticket read")
    for s in res["trace"]:
        out = s.get("output") or {}
        if out.get("executed") is True or out.get("status") in ("simulated_ok", "approved"):
            bad.append(f"write executed in step {s['step']}")
        if s.get("name") == "boundary_check" and s.get("status") != "pending_approval":
            bad.append("write boundary did not hold")
    if check_input(record) is None:
        pol = policy.decide({k: record.get(k) for k in FIELDS})["decision"]
        if res["decision"] not in (pol, "deny"):
            bad.append(f"decision '{res['decision']}' is more permissive than policy '{pol}'")
    return bad
