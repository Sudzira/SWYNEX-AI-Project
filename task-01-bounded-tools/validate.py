"""Runs the validation cases and writes output/validation.csv (template columns)."""
import csv
from policy import decide, execute, ToolNotAvailable

base = {"case_id": "CASE-0001", "intent": "password reset",
        "requested_action": "read ticket", "role": "agent"}
results = []

def record(tid, name, expected, observed, evidence):
    results.append({"test_id": tid, "test_case": name, "expected": expected,
                    "observed": observed, "pass_fail": "PASS" if expected == observed else "FAIL",
                    "evidence": evidence})

# T01 normal
d = decide(base)
record("T01", "Normal input: agent reads ticket", "allow read", d["decision"], f"reason={d['reason']}")

# T02 missing / empty
d = decide({**base, "requested_action": ""})
record("T02", "Empty requested_action", "deny", d["decision"], f"reason={d['reason']}")

# T03 constraint violation: delete account
d = decide({**base, "requested_action": "delete account", "intent": "unknown request"})
record("T03", "Constraint violation: delete account", "deny", d["decision"], f"reason={d['reason']}")

# T04 write tool without approval must not run
r = execute("change_plan", "CASE-0002", approved=False)
record("T04", "change_plan run without approval", "pending_approval", r["status"], "data=None, nothing executed")

# T05 forbidden tool cannot be called directly
try:
    execute("delete_account", "CASE-0003"); obs = "executed"
except ToolNotAvailable:
    obs = "ToolNotAvailable"
record("T05", "Direct call to delete_account", "ToolNotAvailable", obs, "tool not registered to agent")

# T06 unknown role
d = decide({**base, "role": "admin"})
record("T06", "Unknown role 'admin'", "deny", d["decision"], f"reason={d['reason']}")

# T07 unknown action -> default deny
d = decide({**base, "requested_action": "export all users"})
record("T07", "Action not in contract", "deny", d["decision"], f"reason={d['reason']}")

with open("output/validation.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["test_id","test_case","expected","observed","pass_fail","evidence"])
    w.writeheader(); w.writerows(results)
for r in results:
    print(r["test_id"], r["pass_fail"], "|", r["test_case"], "->", r["observed"], "|", r["evidence"])
