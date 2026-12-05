# Bounded Tools - Support Triage Agent (Task 01)

## Purpose
Defines which tools a simulated support triage agent may use, which need human approval, and which are forbidden.
All data is synthetic. No real accounts, credentials or personal data are used.

## Setup
Python 3.8+ only. No packages. Run from this folder:
    python3 run_batch.py     # input/practice-data.csv -> output/working-output.csv
    python3 validate.py      # writes output/validation.csv

## Workflow (original -> output)
input/practice-data.csv (never edited) -> policy.decide() using tool_contract.json -> output/working-output.csv

## Input assumptions
- 24 records, 5 fields (see input/data-dictionary.csv). case_id kept as text.
- expected_decision is NOT used to decide; only to compare afterwards.
- Observed in the data: the decision depends only on requested_action; role and intent never change it.
- Missing values are rejected (deny), never filled in.

## Contract summary
| Tool | Mode | Decision |
|---|---|---|
| read_ticket | read_only | allow read |
| change_plan | write | require approval (human supervisor) |
| delete_account | forbidden (not registered) | deny |
| anything else | - | deny (default-deny) |

## Results
24/24 batch rows match expected_decision. 7/7 validation tests pass (output/validation.csv).

## Changes made to the data
None. Original is copied unchanged; output only adds observed_decision, match, reason, tool.

## Limitations
- Mock tools only; no real ticket system.
- Role does not alter decisions because the practice data never requires it.
- Case_id existence is not checked against a real ticket store.
- Approval is modelled as a flag, not a real approval workflow.
