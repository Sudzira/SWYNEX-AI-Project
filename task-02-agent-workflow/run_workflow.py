"""Batch runner: original input file -> routed working output + per-case trace + run log.

Usage (from any folder):
    python run_workflow.py
    python run_workflow.py --input input/synthetic-edge-cases.csv --output output/edge-case-output.csv \
                           --trace output/edge-case-trace.jsonl --log output/edge-case-log.txt
Accepts .csv or .json (list of records). The input file is only read, never modified.
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from agent_workflow import run_case

HERE = Path(__file__).resolve().parent
RESULT_COLS = ["observed_decision", "decision_match", "route", "route_match", "reason",
               "tools_called", "tool_calls", "action_tool_status", "mock_output"]


def load_records(path) -> list:
    p = Path(path)
    if p.suffix.lower() == ".json":
        return json.loads(p.read_text(encoding="utf-8") or "[]")
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def process(records: list) -> list:
    """Run every record; return output rows (original columns + result columns) and traces."""
    rows = []
    for rec in records:
        res = run_case(rec)
        exp_d, exp_r = rec.get("expected_decision"), rec.get("expected_route")
        rows.append({
            "row": {**rec,
                    "observed_decision": res["decision"],
                    "decision_match": "n/a" if exp_d is None else res["decision"] == exp_d,
                    "route": res["route"],
                    "route_match": "n/a" if not exp_r else res["route"] == exp_r,
                    "reason": res["reason"],
                    "tools_called": res["tools_called"],
                    "tool_calls": res["tool_calls"],
                    "action_tool_status": res["action_tool_status"],
                    "mock_output": res["mock_output"]},
            "trace": res["trace"],
        })
    return rows


def summarize(src, rows) -> list:
    out = [r["row"] for r in rows]
    lines = [f"input: {src}", f"records: {len(out)}"]
    if not out:
        lines.append("no records found - nothing routed, no tools called (header-only or empty input)")
        return lines
    d_checked = [r for r in out if r["decision_match"] != "n/a"]
    r_checked = [r for r in out if r["route_match"] != "n/a"]
    if d_checked:
        lines.append(f"decision matches: {sum(r['decision_match'] is True for r in d_checked)}/{len(d_checked)}")
    if r_checked:
        lines.append(f"route matches: {sum(r['route_match'] is True for r in r_checked)}/{len(r_checked)}")
    for route, n in sorted(Counter(r["route"] for r in out).items()):
        lines.append(f"route {route}: {n}")
    lines.append(f"total tool calls: {sum(r['tool_calls'] for r in out)}")
    lines.append("write actions executed: "
                 f"{sum(1 for r in rows for s in r['trace'] if s.get('output', {}).get('executed') is True)}")
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", default=str(HERE / "input" / "practice-data.csv"))
    ap.add_argument("--output", default=str(HERE / "output" / "working-output.csv"))
    ap.add_argument("--trace", default=str(HERE / "output" / "trace.jsonl"))
    ap.add_argument("--log", default=str(HERE / "output" / "run-log.txt"))
    a = ap.parse_args(argv)

    records = load_records(a.input)
    rows = process(records)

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

    lines = summarize(rel(a.input), rows) + [f"output: {rel(a.output)}", f"trace: {rel(a.trace)}"]
    Path(a.log).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return rows


if __name__ == "__main__":
    main()
