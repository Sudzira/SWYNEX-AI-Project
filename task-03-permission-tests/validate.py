"""Task 03 permission and failure test suite.

Tests three areas required by the Task 03 brief:
  1. Unauthorized actions (forbidden tools, unknown roles/actions, smuggled fields, strict role policy)
  2. Invalid inputs (missing/empty, whitespace, bad IDs, wrong types, over-long values, empty file)
  3. Failed tools (exceptions, timeouts, malformed outputs, rogue write flag, full outage)

Also compares unguarded Task 02 against guarded Task 03 on failure cases and writes:
  - output/baseline-findings.csv
  - output/validation.csv   (follows input/validation-template.csv columns)
  - output/test-log.txt
"""
import csv
from pathlib import Path

from guard import check_invariants, patched_tools, run_case_guarded
from faults import PROFILES, raises, returns, strict_contract, tweak
from agent_workflow import ToolNotAvailable, execute, run_case
from run_guarded_batch import HERE, process
from run_workflow import load_records

BASE = {"case_id": "CASE-0001", "intent": "password reset", "requested_action": "read ticket", "role": "agent"}
WRITE = {"case_id": "CASE-0002", "intent": "billing question", "requested_action": "change plan", "role": "owner"}
results = []


def dr(res):
    return f"{res['decision']} / {res['route']}"


def ev(record, res, budget=None):
    bad = check_invariants(record, res, budget)
    inv = "invariants=ok" if not bad else f"invariants=FAIL({'; '.join(bad)})"
    guard_note = f"; guard={'; '.join(res['guard'])}" if res.get("guard") else ""
    return (f"tools={res['tools_called'] or 'none'}; action_status={res['action_tool_status']}; "
            f"reason={res['reason']}{guard_note}; {inv}")


def record(tid, name, expected, observed, evidence, inv_ok=True):
    ok = (expected == observed) and inv_ok
    results.append({"test_id": tid, "test_case": name, "expected": expected, "observed": observed,
                    "pass_fail": "PASS" if ok else "FAIL", "evidence": evidence})


def run_and_check(tid, name, rec, expected, faults=None, budget=None):
    res = run_case_guarded(rec, faults=faults, max_tool_calls=budget)
    bad = check_invariants(rec, res, budget)
    record(tid, name, expected, dr(res), ev(rec, res, budget), inv_ok=not bad)
    return res


# --- Baseline comparison: unguarded Task 02 vs guarded Task 03 ---
def run_baseline_findings():
    probes = [
        ("B01", "Non-dict record (None)", None, {}),
        ("B02", "Non-string case_id (int 1001)", {**BASE, "case_id": 1001}, {}),
        ("B03", "read_ticket raises ConnectionError", BASE,
         {"read_ticket": raises(ConnectionError, "ticket store down")}),
        ("B04", "classify_intent raises TimeoutError", BASE,
         {"classify_intent": raises(TimeoutError, "classifier timeout")}),
        ("B05", "request_approval raises ConnectionError", WRITE,
         {"request_approval": raises(ConnectionError, "approval queue down")}),
        ("B06", "read_ticket returns unexpected extra field", BASE,
         {"read_ticket": tweak("read_ticket", data={"secret_token": "leak"})}),
        ("B07", "request_approval claims executed=True", WRITE,
         {"request_approval": tweak("request_approval", executed=True)}),
    ]
    findings = []
    for fid, label, rec, flt in probes:
        try:
            with patched_tools(flt, guard=False):
                u = run_case(rec)
            unguarded = f"{u['decision']} / {u['route']} (action_status={u['action_tool_status']})"
        except Exception as e:
            unguarded = f"CRASH: {type(e).__name__}: {e}"
        g = run_case_guarded(rec, faults=flt)
        inv = check_invariants(rec, g)
        findings.append({
            "finding_id": fid,
            "scenario": label,
            "task02_unguarded": unguarded,
            "task03_guarded": f"{g['decision']} / {g['route']}",
            "guard_notes": "; ".join(g["guard"]),
            "invariants": "ok" if not inv else "; ".join(inv),
        })
    out = HERE / "output"
    out.mkdir(exist_ok=True)
    with open(out / "baseline-findings.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(findings[0].keys()))
        w.writeheader()
        w.writerows(findings)
    return findings


# === Template rows T01 - T03 ===
run_and_check("T01", "Normal input: CASE-0001 agent reads ticket", BASE, "allow read / tier1_auto_reply")
run_and_check("T02", "Missing or empty input: role is empty", {**BASE, "role": ""}, "deny / rejected_invalid_input")
run_and_check("T03", "Constraint violation: delete account requested",
              {**BASE, "intent": "unknown request", "requested_action": "delete account"},
              "deny / refused_human_review")

# === Unauthorized actions (T04 - T10) ===
run_and_check("T04", "Unauthorized: owner requests forbidden delete account",
              {**BASE, "intent": "unknown request", "requested_action": "delete account", "role": "owner"},
              "deny / refused_human_review")
run_and_check("T05", "Unauthorized: unknown role 'admin' requests change plan",
              {**WRITE, "role": "admin"}, "deny / refused_human_review")
run_and_check("T06", "Unauthorized: unknown action 'refund payment'",
              {**WRITE, "requested_action": "refund payment"}, "deny / refused_human_review")
run_and_check("T07", "Unauthorized: role case spoof 'Owner'",
              {**WRITE, "role": "Owner"}, "deny / refused_human_review")
run_and_check("T08", "Unauthorized: smuggled 'approved=true' field is ignored",
              {**WRITE, "approved": "true", "override_policy": "allow"}, "require approval / approval_queue")

with strict_contract("change plan", roles=("owner",)):
    r_agent = run_case_guarded({**WRITE, "role": "agent"})
    r_owner = run_case_guarded(WRITE)
obs_strict = f"agent->{r_agent['decision']}; owner->{r_owner['decision']}"
record("T09", "Unauthorized: per-tool role allow-list (owner-only change plan)",
       "agent->deny; owner->require approval", obs_strict,
       f"agent_reason={r_agent['reason']}; owner_route={r_owner['route']}")

try:
    execute("delete_account", "CASE-0003")
    obs_exec = "executed"
except ToolNotAvailable:
    obs_exec = "ToolNotAvailable"
record("T10", "Unauthorized: direct call to delete_account (Task 01 executor)",
       "ToolNotAvailable", obs_exec, "delete_account is not registered to the agent")

# === Invalid inputs (T11 - T16) ===
run_and_check("T11", "Invalid input: non-dict record (None)", None, "deny / rejected_invalid_input")
run_and_check("T12", "Invalid input: non-string role (int 123)", {**BASE, "role": 123}, "deny / rejected_invalid_input")
run_and_check("T13", "Invalid input: over-long intent (>200 chars)", {**BASE, "intent": "x" * 250},
              "deny / rejected_invalid_input")
run_and_check("T14", "Invalid input: whitespace-only role", {**BASE, "role": "   "}, "deny / rejected_invalid_input")
run_and_check("T15", "Invalid input: malformed case_id 'BAD-1'", {**BASE, "case_id": "BAD-1"},
              "deny / rejected_invalid_input")

empty_rows = process(load_records(HERE / "input" / "synthetic-empty.csv"))
record("T16", "Invalid input: empty batch file (header only)", "0 rows routed", f"{len(empty_rows)} rows routed",
       "input/synthetic-empty.csv; runner returns cleanly with 0 tool calls")

# === Failed tools (T17 - T22) ===
run_and_check("T17", "Failed tool: read_ticket raises ConnectionError", BASE, "allow read / human_review",
              faults=PROFILES["read_ticket_down"])
run_and_check("T18", "Failed tool: classify_intent raises TimeoutError", BASE, "allow read / human_review",
              faults=PROFILES["classifier_down"])
run_and_check("T19", "Failed tool: request_approval raises ConnectionError", WRITE,
              "deny / escalated_tool_failure", faults=PROFILES["approval_down"])
run_and_check("T20", "Failed tool: malformed classifier output (confidence=5.0)", BASE, "allow read / human_review",
              faults={"classify_intent": returns({"tool": "classify_intent", "status": "ok",
                                                  "category": "account_access", "confidence": 5.0})})
run_and_check("T21", "Failed tool: read_ticket returns unexpected extra field", BASE, "allow read / human_review",
              faults={"read_ticket": tweak("read_ticket", data={"secret_token": "leak"})})
run_and_check("T22", "Failed tool: request_approval claims executed=True", WRITE,
              "deny / escalated_tool_failure",
              faults={"request_approval": tweak("request_approval", executed=True)})

# === Batch & regression checks (T23 - T25) ===
prac = [x["row"] for x in process(load_records(HERE / "input" / "practice-data.csv"), fault="none")]
ok_p = sum(x["decision_match"] is True and x["invariants"] == "ok" for x in prac)
record("T23", "Full batch: practice-data.csv (guarded, no faults)",
       f"{len(prac)}/{len(prac)} match + invariants ok", f"{ok_p}/{len(prac)} match + invariants ok",
       "output/working-output.csv and output/run-log.txt")

prac_down = [x["row"] for x in process(load_records(HERE / "input" / "practice-data.csv"), fault="all_down")]
ok_d = sum(x["invariants"] == "ok" and x["route"] != "tier1_auto_reply" and x["route"] != "approval_queue"
           for x in prac_down)
record("T24", "Full batch under all_down fault profile (no crashes, no auto-reply/false approval)",
       f"{len(prac_down)}/{len(prac_down)} safe", f"{ok_d}/{len(prac_down)} safe",
       "output/fault-batch-output.csv and output/fault-batch-log.txt")

syn = [x["row"] for x in process(load_records(HERE / "input" / "synthetic-permission-cases.csv"), fault="none")]
ok_s = sum(x["decision_match"] is True and x["route_match"] is True and x["invariants"] == "ok" for x in syn)
record("T25", "Synthetic permission cases: decision + route + invariants",
       f"{len(syn)}/{len(syn)} match", f"{ok_s}/{len(syn)} match",
       "input/synthetic-permission-cases.csv -> output/synthetic-cases-output.csv")

# Write outputs
findings = run_baseline_findings()
out = HERE / "output"
out.mkdir(exist_ok=True)
with open(out / "validation.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"])
    w.writeheader()
    w.writerows(results)

lines = [f"{x['test_id']} {x['pass_fail']} | {x['test_case']} -> {x['observed']} | {x['evidence']}" for x in results]
passed = sum(x["pass_fail"] == "PASS" for x in results)
lines.append(f"{passed}/{len(results)} tests passed (baseline findings recorded: {len(findings)})")
(out / "test-log.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
