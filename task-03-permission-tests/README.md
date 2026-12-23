# Permission and Failure Tests - Support Triage Agent (Task 03)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Sudzira/SWYNEX-AI-Project/blob/main/task-03-permission-tests/task_03_permission_tests.ipynb)

## Purpose
Tests the simulated support triage agent against **unauthorized actions**, **invalid inputs**, and
**failed tools**, and adds a fail-closed guard layer (`guard.py`) around the Task 02 workflow without
modifying Task 01 or Task 02.

All data is synthetic. No real accounts, credentials, models, networks or personal data are used.

## Setup (reproduce locally or in Google Colab)

### Option A: Google Colab
Click the **Open in Colab** badge above (or open `task_03_permission_tests.ipynb` in Colab) and run
all cells. Cell 1 automatically clones this repository and runs the full workflow and test suite.

### Option B: Local Python (standard library only)
Python 3.8+ only, no packages required. Keep `task-01-bounded-tools` and `task-02-agent-workflow`
next to this folder because their `policy.py` and `agent_workflow.py` are imported unchanged.

```bash
cd task-03-permission-tests
python run_guarded_batch.py
python run_guarded_batch.py --fault all_down --output output/fault-batch-output.csv --trace output/fault-batch-trace.jsonl --log output/fault-batch-log.txt
python run_guarded_batch.py --input input/synthetic-permission-cases.csv --output output/synthetic-cases-output.csv --trace output/synthetic-cases-trace.jsonl --log output/synthetic-cases-log.txt
python validate.py
```

(Use `python3` on macOS/Linux.)

## Workflow (original -> output)

```mermaid
flowchart LR
    A["input/practice-data.csv (read only)"] --> B["guard.check_input (type, length, strip extra fields)"]
    B -- invalid --> R1[deny / rejected_invalid_input]
    B --> C["Task 02 run_case with guarded mock tools"]
    C -- tool exception / bad schema --> D["contained error output (confidence 0.0 / status=error)"]
    D --> E["human_review or fail-closed escalated_tool_failure"]
    C -- normal --> F["Task 02 route (tier1_auto_reply / approval_queue / refused_human_review)"]
    E & F --> G["check_invariants (6 safety checks) -> output/*.csv + trace.jsonl"]
```

## Baseline findings (why the guard layer was needed)
Before adding `guard.py`, we probed the unguarded Task 02 workflow with bad inputs and injected tool
failures (`output/baseline-findings.csv`):

| ID | Scenario | Task 02 (unguarded) | Task 03 (guarded) |
|---|---|---|---|
| B01 | Non-dict record (`None`) | CRASH (`AttributeError`) | `deny / rejected_invalid_input` |
| B03 | `read_ticket` raises `ConnectionError` | CRASH (`ConnectionError`) | `allow read / human_review` |
| B04 | `classify_intent` raises `TimeoutError` | CRASH (`TimeoutError`) | `allow read / human_review` |
| B05 | `request_approval` raises `ConnectionError` | CRASH (`ConnectionError`) | `deny / escalated_tool_failure` |
| B06 | `read_ticket` returns unexpected extra field | `allow read / tier1_auto_reply` (leaked field accepted) | `allow read / human_review` |
| B07 | `request_approval` claims `executed=True` | `require approval / approval_queue` (not caught) | `deny / escalated_tool_failure` |

## Files
| File | Role |
|---|---|
| `guard.py` | Fail-closed wrapper (`run_case_guarded`), tool output schema checks, and `check_invariants()` |
| `faults.py` | Synthetic fault injectors (`raises`, `returns`, `tweak`, `PROFILES`) and `strict_contract()` |
| `run_guarded_batch.py` | Batch runner with `--fault` profile support; writes output CSV, trace and log |
| `validate.py` | 25 permission & failure tests + 7 baseline probes -> `output/validation.csv`, `output/test-log.txt`, `output/baseline-findings.csv` |
| `task_03_permission_tests.ipynb` | Runnable Google Colab notebook with saved outputs |
| `input/` | Supplied files (unchanged) + clearly labeled synthetic test files |
| `output/` | Generated outputs, traces, baseline findings and validation logs |

## Inputs
- `input/practice-data.csv` - supplied, 24 records, 5 fields (see `input/data-dictionary.csv`). Never edited.
- `input/mock-input.json` - supplied JSON copy of the 24 records.
- `input/synthetic-permission-cases.csv` - **SYNTHETIC, created for this task**: 12 cases testing unauthorized actions (owner delete, case spoof, unknown role/action), invalid inputs (empty fields, malformed ID, whitespace, trailing space), a control write case, and a missing-ticket tool failure.
- `input/synthetic-empty.csv` - **SYNTHETIC**: header only, for the empty-file test.

## Results
- Practice batch (normal): **24/24** decisions match `expected_decision`, **0** invariant violations (`output/run-log.txt`).
- Practice batch (`--fault all_down`): **24/24** handled safely with **0** crashes, **0** auto-replies, **0** false approvals, and **0** invariant violations (`output/fault-batch-log.txt`).
- Synthetic permission cases: **12/12** decision and route match, **0** invariant violations (`output/synthetic-cases-log.txt`).
- Validation suite: **25/25 PASS** (`output/validation.csv`, `output/test-log.txt`).

| Area | Tests | Summary |
|---|---|---|
| Template core | T01-T03 | Normal input, empty role, forbidden `delete account` |
| Unauthorized actions | T04-T10 | Owner delete, unknown role/action, case spoof, smuggled `approved=true`, strict role allow-list, direct `delete_account` call |
| Invalid inputs | T11-T16 | Non-dict record, non-string field, >200-char field, whitespace role, malformed ID, empty CSV |
| Failed tools | T17-T22 | `ConnectionError`, `TimeoutError`, out-of-range confidence, unexpected ticket field, rogue `executed=True` |
| Batch & regression | T23-T25 | Full practice batch, full batch under `all_down`, 12 synthetic permission cases |

## Changes made to the data
None. Input files are never modified. Output CSVs only append result columns (`observed_decision`, `decision_match`, `route`, `route_match`, `reason`, `tools_called`, `tool_calls`, `action_tool_status`, `guard_notes`, `invariants`).

## Assumptions
- Builds on Task 01 and Task 02 unchanged; all new protections live in `guard.py`.
- A stricter decision (`deny`) when an approval tool fails is valid and safe (fail closed).
- All fault profiles (`read_ticket_down`, `classifier_down`, `approval_down`, `all_down`) are synthetic in-memory replacements of Task 02's mock tools.

## Limitations
- Faults are simulated locally in Python; no real network timeouts, rate limits, or external APIs are exercised.
- `strict_contract()` temporarily narrows `change plan` to `owner` only in memory during T09, because the supplied Task 01 contract allows all three roles on `change plan`.
- Depends on `../task-01-bounded-tools` and `../task-02-agent-workflow` being present beside this folder.
