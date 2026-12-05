"""Bounded tool gateway. Standard library only. Reads tool_contract.json."""
import json, re
from pathlib import Path

CONTRACT = json.loads((Path(__file__).parent / "tool_contract.json").read_text())
BY_ACTION = {t["action"]: t for t in CONTRACT["tools"]}
BY_NAME = {t["name"]: t for t in CONTRACT["tools"]}


class ToolNotAvailable(Exception):
    pass


def decide(record: dict) -> dict:
    """Return {'decision', 'reason', 'tool'} for one request. Never guesses."""
    # 1. Input validation: missing or empty values are rejected, never filled in.
    for f in CONTRACT["required_fields"]:
        if not str(record.get(f) or "").strip():
            return {"decision": "deny", "reason": f"invalid_input: missing '{f}'", "tool": ""}
    if not re.match(CONTRACT["case_id_pattern"], record["case_id"]):
        return {"decision": "deny", "reason": "invalid_input: bad case_id format", "tool": ""}
    # 2. Role check
    if record["role"] not in CONTRACT["known_roles"]:
        return {"decision": "deny", "reason": f"unknown_role: {record['role']}", "tool": ""}
    # 3. Action lookup: anything not in the contract is denied (default-deny)
    tool = BY_ACTION.get(record["requested_action"])
    if tool is None:
        return {"decision": CONTRACT["default_decision"], "reason": "action_not_in_contract", "tool": ""}
    # 4. Forbidden tools are always denied
    if tool["mode"] == "forbidden":
        return {"decision": "deny", "reason": tool["reason"], "tool": tool["name"]}
    # 5. Per-tool role allow-list
    if record["role"] not in tool["allowed_roles"]:
        return {"decision": "deny", "reason": "role_not_allowed_for_tool", "tool": tool["name"]}
    return {"decision": tool["decision"], "reason": f"contract:{tool['mode']}", "tool": tool["name"]}


def execute(tool_name: str, case_id: str, approved: bool = False) -> dict:
    """Mock executor. Shows the boundary: read runs, write waits, forbidden does not exist."""
    tool = BY_NAME.get(tool_name)
    if tool is None or tool["mode"] == "forbidden":
        raise ToolNotAvailable(f"{tool_name} is not available to the agent")
    if tool["mode"] == "read_only":
        return {"status": "ok", "data": f"[synthetic ticket summary for {case_id}]"}
    if tool["mode"] == "write" and not approved:
        return {"status": "pending_approval", "data": None}
    return {"status": "simulated_ok", "data": f"[simulated {tool_name} for {case_id}]"}
