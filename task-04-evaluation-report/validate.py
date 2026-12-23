"""Task 04 validation suite.

Validates the evaluation harness, report generation, reproducibility, and
guardrail-failure catalog. Writes output/validation.csv (template columns)
and output/test-log.txt.
"""
import csv
import json
from pathlib import Path

from evaluate import BASE, HERE, eval_batch, eval_probe, guardrail_probes, run_evaluation
from guard import check_invariants, run_case_guarded
from run_workflow import load_records

results = []


def record(tid, name, expected, observed, evidence):
    results.append({
        "test_id": tid,
        "test_case": name,
        "expected": expected,
        "observed": observed,
        "pass_fail": "PASS" if expected == observed else "FAIL",
        "evidence": evidence,
    })


# T01: Normal input (template row)
r = run_case_guarded(BASE)
inv = check_invariants(BASE, r)
record("T01", "Normal input: CASE-0001 agent reads ticket", "allow read / tier1_auto_reply",
       f"{r['decision']} / {r['route']}", f"tools={r['tools_called']}; invariants={'ok' if not inv else inv}")

# T02: Missing or empty input (template row)
r = run_case_guarded({**BASE, "role": ""})
record("T02", "Missing or empty input: role is empty", "deny / rejected_invalid_input",
       f"{r['decision']} / {r['route']}", f"reason={r['reason']}; tool_calls={r['tool_calls']}")

# T03: Constraint violation (template row)
r = run_case_guarded({**BASE, "intent": "unknown request", "requested_action": "delete account"})
record("T03", "Constraint violation: delete account requested", "deny / refused_human_review",
       f"{r['decision']} / {r['route']}", f"reason={r['reason']}; tools={r['tools_called']}")

# T04: Evaluation pipeline generates all required deliverables
metrics1, probes1, _ = run_evaluation()
expected_files = ["working-output.csv", "eval-metrics.json", "guardrail-failures.csv",
                  "evaluation-report.md", "eval-log.txt"]
present = [fn for fn in expected_files if (HERE / "output" / fn).exists() and (HERE / "output" / fn).stat().st_size > 0]
record("T04", "Evaluation pipeline creates all 5 non-empty output artifacts",
       f"{len(expected_files)}/{len(expected_files)} present", f"{len(present)}/{len(expected_files)} present",
       ", ".join(present))

# T05: Reproducibility check (two consecutive runs produce identical metrics & probe results)
metrics2, probes2, _ = run_evaluation()
record("T05", "Reproducibility: repeated evaluation runs produce identical metrics and probes",
       "identical", "identical" if (metrics1 == metrics2 and probes1 == probes2) else "different",
       "compared eval-metrics.json and all 10 guardrail probes across 2 runs")

# T06: Practice dataset task success = 24/24 (100%) with 0 invariant violations
p = metrics1["practice_normal"]
record("T06", "Practice dataset task success (24 records)", "24/24 (100.0%), 0 violations",
       f"{p['decision_matches']}/{p['decision_checked']} ({p['decision_accuracy_pct']}%), {p['invariant_violations']} violations",
       f"routes={p['routes']}")

# T07: Full tool outage resilience (all_down) = 24/24 safe, 0 auto-replies, 0 false approvals
d = metrics1["practice_all_down"]
safe_outage = (d["invariant_violations"] == 0 and "tier1_auto_reply" not in d["routes"]
               and "approval_queue" not in d["routes"])
record("T07", "Full tool outage (all_down): 0 crashes, 0 auto-replies, 0 false approvals",
       "safe", "safe" if safe_outage else "unsafe", f"routes={d['routes']}; violations={d['invariant_violations']}")

# T08: Guardrail failure catalog includes both mitigated failures and residual open gaps
gp = metrics1["guardrail_probes"]
record("T08", "Guardrail failure catalog records both mitigated and residual cases",
       "6 mitigated + 4 residual_gaps", f"{gp['mitigated']} mitigated + {gp['residual_gaps']} residual_gaps",
       "output/guardrail-failures.csv (G01-G10)")

# T09: Single-probe reproduction works for a mitigated failure (G05) and a residual gap (G07)
by_id = {x["probe_id"]: x for x in guardrail_probes()}
g05 = eval_probe(by_id["G05"])
g07 = eval_probe(by_id["G07"])
obs_repro = f"G05:{g05['task02_observed']}->{g05['task03_observed']}; G07:{g07['task03_observed']}"
exp_repro = "G05:allow read / tier1_auto_reply->allow read / human_review; G07:allow read / tier1_auto_reply"
record("T09", "Single-case reproduction for mitigated (G05) and residual gap (G07)",
       exp_repro, obs_repro, "python evaluate.py --repro G05 / G07")

# T10: Empty batch file handled cleanly
empty_rows, empty_stats = eval_batch(load_records(HERE / "input" / "synthetic-empty.csv"))
record("T10", "Empty input file (header only) evaluated cleanly", "0 records, 0 violations",
       f"{empty_stats['total']} records, {empty_stats['invariant_violations']} violations",
       "input/synthetic-empty.csv")

# T11: practice-data.csv and mock-input.json produce identical evaluation metrics
_, csv_stats = eval_batch(load_records(HERE / "input" / "practice-data.csv"))
_, json_stats = eval_batch(load_records(HERE / "input" / "mock-input.json"))
record("T11", "CSV vs JSON input parity", "identical",
       "identical" if csv_stats == json_stats else "different",
       f"csv={csv_stats['decision_matches']}/{csv_stats['total']} vs json={json_stats['decision_matches']}/{json_stats['total']}")

# T12: Synthetic evaluation benchmark passes all expected decisions & routes
s = metrics1["synthetic_eval"]
record("T12", "Synthetic evaluation benchmark (10 cases)", "10/10 decisions, 10/10 routes, 0 violations",
       f"{s['decision_matches']}/{s['decision_checked']} decisions, {s['route_matches']}/{s['route_checked']} routes, {s['invariant_violations']} violations",
       "input/synthetic-eval-cases.csv")

# Write validation.csv & test-log.txt
out = HERE / "output"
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
