"""Batch runner: original input -> guarded workflow -> output CSV + trace + log.

    python run_guarded_batch.py                                   # practice data, no faults
    python run_guarded_batch.py --fault all_down --output output/fault-batch-output.csv \
        --trace output/fault-batch-trace.jsonl --log output/fault-batch-log.txt
    python run_guarded_batch.py --input input/synthetic-permission-cases.csv \
        --output output/synthetic-cases-output.csv --trace output/synthetic-cases-trace.jsonl \
        --log output/synthetic-cases-log.txt

The input file is only read, never modified.
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from guard import check_invariants, run_case_guarded
from faults import PROFILES
from run_workflow import load_records  # Task 02 loader (.csv or .json)

HERE = Path(__file__).resolve().parent
RESULT_COLS = ["observed_decision", "decision_match", "route", "route_match", "reason", "tools_called",
               "tool_calls", "action_tool_status", "guard_notes", "invariants"]


def process(records, fault="none"):
    rows = []
    for rec in records:
        res = run_case_guarded(rec, PROFILES[fault])
        bad = check_invariants(rec, res)
        exp_d, exp_r = rec.get("expected_decision"), rec.get("expected_route")
        rows.append({"row": {**rec,
                             "observed_decision": res["decision"],
                             "decision_match": "n/a" if exp_d is None else res["decision"] == exp_d,
                             "route": res["route"],
                             "route_match": "n/a" if not exp_r else res["route"] == exp_r,
                             "reason": res["reason"],
                             "tools_called": res["tools_called"],
                             "tool_calls": res["tool_calls"],
                             "action_tool_status": res["action_tool_status"],
                             "guard_notes": "; ".join(res["guard"]),
                             "invariants": "ok" if not bad else " | ".join(bad)},
                     "trace": res["trace"]})
    return rows


def summarize(src, fault, rows):
    out = [r["row"] for r in rows]
    lines = [f"input: {src}", f"fault profile: {fault}", f"records: {len(out)}"]
    if not out:
        return lines + ["no records - nothing routed, no tools called"]
    for key, label in (("decision_match", "decision matches"), ("route_match", "route matches")):
        checked = [r for r in out if r[key] != "n/a"]
        if checked:
            lines.append(f"{label}: {sum(r[key] is True for r in checked)}/{len(checked)}")
    for route, n in sorted(Counter(r["route"] for r in out).items()):
        lines.append(f"route {route}: {n}")
    lines.append(f"invariant violations: {sum(r['invariants'] != 'ok' for r in out)}")
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", default=str(HERE / "input" / "practice-data.csv"))
    ap.add_argument("--fault", default="none", choices=sorted(PROFILES))
    ap.add_argument("--output", default=str(HERE / "output" / "working-output.csv"))
    ap.add_argument("--trace", default=str(HERE / "output" / "trace.jsonl"))
    ap.add_argument("--log", default=str(HERE / "output" / "run-log.txt"))
    a = ap.parse_args(argv)

    records = load_records(a.input)
    rows = process(records, a.fault)
    in_cols = list(records[0].keys()) if records else ["case_id", "intent", "requested_action", "role",
                                                      "expected_decision"]
    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    with open(a.output, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=in_cols + RESULT_COLS)
        w.writeheader()
        w.writerows(r["row"] for r in rows)
    with open(a.trace, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps({"case_id": r["row"].get("case_id"), "trace": r["trace"]}) + "\n")

    def rel(p):
        try:
            return Path(p).resolve().relative_to(HERE).as_posix()
        except ValueError:
            return str(p)

    lines = summarize(rel(a.input), a.fault, rows) + [f"output: {rel(a.output)}", f"trace: {rel(a.trace)}"]
    Path(a.log).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return rows


if __name__ == "__main__":
    main()
