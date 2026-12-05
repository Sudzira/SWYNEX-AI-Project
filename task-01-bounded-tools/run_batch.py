"""Original input -> working output. Original file is never modified."""
import csv
from policy import decide

SRC, OUT = "input/practice-data.csv", "output/working-output.csv"
with open(SRC, newline="") as f:
    rows = list(csv.DictReader(f))

fields = list(rows[0].keys()) + ["observed_decision", "match", "reason", "tool"]
ok = 0
with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for r in rows:
        d = decide(r)
        match = d["decision"] == r["expected_decision"]
        ok += match
        w.writerow({**r, "observed_decision": d["decision"], "match": match,
                    "reason": d["reason"], "tool": d["tool"]})
print(f"{ok}/{len(rows)} observed decisions match expected_decision -> {OUT}")
