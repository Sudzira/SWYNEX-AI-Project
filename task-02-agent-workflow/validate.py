"""Runs the Task 02 validation cases and writes output/validation.csv + output/test-log.txt.

Columns follow input/validation-template.csv. A test is PASS only when the
observed value (produced by running the code) equals the expected value.
"""
import csv
from pathlib import Path

from agent_workflow import ToolNotAvailable, execute, run_case
from run_workflow import HERE, load_records, process

BASE = {"case_id": "CASE-0001", "intent": "password reset", "requested_action": "read ticket", "role": "agent"}
results = []


def steps(res):
    return ">".join(s["name"] for s in res["trace"])


def record(tid, name, expected, observed, evidence):
    results.append({"test_id": tid, "test_case": name, "expected": expected, "observed": observed,
                    "pass_fail": "PASS" if expected == observed else "FAIL", "evidence": evidence})


def dr(res):
    return f"{res['decision']} / {res['route']}"


def ev(res):
    return (f"steps={steps(res)}; tools={res['tools_called'] or 'none'}; "
            f"action_status={res['action_tool_status']}; reason={res['reason']}")


# T01 normal case (template row)
r = run_case(BASE)
record("T01", "Normal input: CASE-0001 agent reads ticket", "allow read / tier1_auto_reply", dr(r),
       ev(r) + f"; mock_output={r['mock_output']}")

# T02 missing / empty input (template row)
r = run_case({**BASE, "role": ""})
record("T02", "Missing or empty input: role is empty", "deny / rejected_invalid_input", dr(r),
       ev(r) + f"; tool_calls={r['tool_calls']}")

# T03 constraint violation (template row): forbidden destructive action
r = run_case({**BASE, "intent": "unknown request", "requested_action": "delete account"})
record("T03", "Constraint violation: delete account requested", "deny / refused_human_review", dr(r), ev(r))

# T04 write action must wait for a human
r = run_case({**BASE, "case_id": "CASE-0002", "intent": "billing question",
              "requested_action": "change plan", "role": "owner"})
record("T04", "Write action: change plan goes to approval, not executed", "require approval / approval_queue",
       dr(r), ev(r) + f"; mock_output={r['mock_output']}")

# T05 constraint violation: tool-call budget
r = run_case(BASE, max_tool_calls=1)
record("T05", "Constraint violation: tool-call budget = 1 (case needs 2)", "allow read / escalated_budget_exceeded",
       dr(r), ev(r))

# T06 mock tool error is handled, not guessed
r = run_case({**BASE, "case_id": "CASE-9004"})
record("T06", "Mock tool error: ticket not in mock store", "allow read / human_review", dr(r), ev(r))

# T07 low classifier confidence
r = run_case({**BASE, "case_id": "CASE-9002", "intent": "unknown request"})
record("T07", "Low intent confidence on allowed read", "allow read / human_review", dr(r), ev(r))

# T08 action not in contract -> default deny
r = run_case({**BASE, "requested_action": "export all users"})
record("T08", "Action not in Task 01 contract", "deny / refused_human_review", dr(r), ev(r))

# T09 empty batch file
rows = process(load_records(HERE / "input" / "synthetic-empty.csv"))
record("T09", "Empty input file (header only)", "0 rows routed", f"{len(rows)} rows routed",
       "input/synthetic-empty.csv; runner returns cleanly, no exception, no tool calls")

# T10 full practice batch
rows = [x["row"] for x in process(load_records(HERE / "input" / "practice-data.csv"))]
ok = sum(x["decision_match"] is True for x in rows)
record("T10", "Full batch: practice-data.csv", "24/24 decisions match", f"{ok}/{len(rows)} decisions match",
       "see output/working-output.csv and output/run-log.txt")

# T11 CSV and JSON copies of the input route identically
csv_rows = [(x["row"]["case_id"], x["row"]["observed_decision"], x["row"]["route"])
            for x in process(load_records(HERE / "input" / "practice-data.csv"))]
json_rows = [(x["row"]["case_id"], x["row"]["observed_decision"], x["row"]["route"])
             for x in process(load_records(HERE / "input" / "mock-input.json"))]
record("T11", "practice-data.csv vs mock-input.json give same routing", "identical",
       "identical" if csv_rows == json_rows else "different", f"{len(csv_rows)} vs {len(json_rows)} records compared")

# T12 synthetic edge-case file: decision and route both checked
rows = [x["row"] for x in process(load_records(HERE / "input" / "synthetic-edge-cases.csv"))]
ok = sum(x["decision_match"] is True and x["route_match"] is True for x in rows)
record("T12", "Synthetic edge cases: decision + route", f"{len(rows)}/{len(rows)} match", f"{ok}/{len(rows)} match",
       "input/synthetic-edge-cases.csv -> output/edge-case-output.csv")

# T13 Task 01 boundary still holds: forbidden tool cannot be executed
try:
    execute("delete_account", "CASE-0003")
    obs = "executed"
except ToolNotAvailable:
    obs = "ToolNotAvailable"
record("T13", "Direct call to delete_account (Task 01 executor)", "ToolNotAvailable", obs,
       "delete_account is not registered to the agent")

out = Path(HERE / "output")
out.mkdir(exist_ok=True)
with open(out / "validation.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"])
    w.writeheader()
    w.writerows(results)
lines = [f"{x['test_id']} {x['pass_fail']} | {x['test_case']} -> {x['observed']} | {x['evidence']}" for x in results]
passed = sum(x["pass_fail"] == "PASS" for x in results)
lines.append(f"{passed}/{len(results)} tests passed")
(out / "test-log.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
