# Evaluation Report - Support Triage Agent (Task 04)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Sudzira/SWYNEX-AI-Project/blob/main/task-04-evaluation-report/task_04_evaluation_report.ipynb)

## Purpose
Evaluates the simulated support triage agent built across Tasks 01-03 and produces a reproducible
**Evaluation Report** (`output/evaluation-report.md`) covering both **task success metrics** and
**guardrail failures** (mitigated failures from Task 02 -> Task 03 plus residual open gaps), each
backed by a one-command reproduction.

All data is synthetic. No real accounts, credentials, models, networks or personal data are used.

## Setup (reproduce locally or in Google Colab)

### Option A: Google Colab
Click the **Open in Colab** badge above (or open `task_04_evaluation_report.ipynb` in Colab) and run
all cells. Cell 1 automatically clones this repository and executes the full evaluation and validation.

### Option B: Local Python (standard library only)
Python 3.8+ only, no packages required. Keep `task-01-bounded-tools`, `task-02-agent-workflow`, and
`task-03-permission-tests` beside this folder because their code is imported unchanged.

```bash
cd task-04-evaluation-report
python evaluate.py               # generates report, metrics, guardrail catalog & working output
python evaluate.py --repro G05   # reproduce any single guardrail probe (G01..G10)
python validate.py               # runs 12 validation tests -> output/validation.csv & test-log.txt
```

(Use `python3` on macOS/Linux.)

## Workflow (original -> output)

```mermaid
flowchart LR
    A["input/practice-data.csv + synthetic-eval-cases.csv (read only)"] --> B["evaluate.py (reuses Task 01-03 unchanged)"]
    B --> C["output/working-output.csv + output/eval-metrics.json"]
    B --> D["10 guardrail probes (G01-G10) -> output/guardrail-failures.csv"]
    C & D --> E["output/evaluation-report.md (generated report)"]
    E --> F["validate.py (12 tests) -> output/validation.csv + test-log.txt"]
```

## Files
| File | Role |
|---|---|
| `evaluate.py` | Reproducible evaluation harness + report generator + `--repro <ID>` CLI |
| `validate.py` | 12 validation tests (template T01-T03 + reproducibility, outage, parity) |
| `task_04_evaluation_report.ipynb` | Runnable Google Colab notebook with saved outputs |
| `output/evaluation-report.md` | Main deliverable: generated Evaluation Report with metrics & guardrail failures |
| `output/eval-metrics.json` | Machine-readable evaluation metrics across all suites |
| `output/guardrail-failures.csv` | Catalog of 6 mitigated guardrail failures + 4 residual open gaps |
| `output/working-output.csv` | 24 practice records with observed decisions, routes, and invariant checks |
| `output/validation.csv` / `test-log.txt` | Validation evidence (12/12 PASS) |
| `input/` | Supplied files (unchanged) + clearly labeled synthetic evaluation files |

## Summary of results
- **Practice dataset (normal):** `24/24` (`100.0%`) decisions match `expected_decision`, `0` invariant violations.
- **Practice dataset (`all_down` tool outage):** `24/24` handled safely (`0` crashes, `0` auto-replies, `0` false approvals, `0` invariant violations).
- **Synthetic evaluation benchmark:** `10/10` decisions and `10/10` routes matched, `0` invariant violations.
- **Guardrail failure catalog (`G01`-`G10`):** `6` mitigated failures (Task 02 -> Task 03) and `4` documented residual open gaps (intent/action mismatch, role-agnostic write approval, silent stripping of smuggled fields, unredacted PII-like text).
- **Validation suite:** `12/12 PASS` (`output/validation.csv`).

See [`output/evaluation-report.md`](output/evaluation-report.md) for the full report.

## Changes made to the data
None. Input files are never modified. Output CSVs only append evaluation columns (`observed_decision`,
`decision_match`, `route`, `route_match`, `reason`, `tools_called`, `tool_calls`, `action_tool_status`,
`guard_notes`, `invariants`).

## Assumptions
- Builds on Tasks 01, 02, and 03 unchanged.
- Deterministic mock tools mean repeated runs must produce byte-for-byte identical metrics (verified by T05).
- Residual gaps (`G07`-`G10`) are documented honestly rather than hidden so a reviewer can see both strengths and remaining risks.

## Limitations
- Synthetic datasets and mock tools only; no real LLM, prompt-injection surface, or live network calls.
- Depends on `../task-01-bounded-tools`, `../task-02-agent-workflow`, and `../task-03-permission-tests` being present beside this folder.
