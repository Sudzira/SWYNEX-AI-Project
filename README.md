# SWYNEX Agentic AI Project

All data in this repository is synthetic. No credentials, real customer records
or production systems are used.

## Tasks

| Task | Topic | Deliverable | Status |
|---|---|---|---|
| [Task 01](task-01-bounded-tools/) | Define bounded tools | Tool contract + validation | Complete |
| [Task 02](task-02-agent-workflow/) | Build agent workflow | Local routing workflow + mock tools + validation (13/13 pass) | Complete |
| Task 03 | TBD | TBD | Pending |
| Task 04 | TBD | TBD | Pending |

## Repository layout
```
task-01-bounded-tools/   tool contract + policy gate (decide / execute)
task-02-agent-workflow/  routing workflow that reuses Task 01's policy with mock tools
```
Task 02 imports `task-01-bounded-tools/policy.py`, so keep both folders side by side.

## How to run any task
Each task folder has its own README with setup steps. Tasks use only the
Python standard library unless the task README says otherwise.
