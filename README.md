# SWYNEX Agentic AI Project

All data in this repository is synthetic. No credentials, real customer records
or production systems are used.

## Tasks

| Task | Topic | Deliverable | Status |
|---|---|---|---|
| [Task 01](task-01-bounded-tools/) | Define bounded tools | Tool contract + validation | Complete |
| [Task 02](task-02-agent-workflow/) | Build agent workflow | Local routing workflow + mock tools + validation (13/13 pass) | Complete |
| [Task 03](task-03-permission-tests/) | Test permissions and failures | Permission/failure test suite + fail-closed guard + Colab notebook (25/25 pass) | Complete |
| [Task 04](task-04-evaluation-report/) | Deliver evaluation report | Reproducible evaluation harness, report, guardrail failure catalog + Colab notebook (12/12 pass) | Complete |

## Repository layout
```
task-01-bounded-tools/     tool contract + policy gate (decide / execute)
task-02-agent-workflow/    routing workflow that reuses Task 01's policy with mock tools
task-03-permission-tests/  permission, invalid-input & failed-tool tests + fail-closed guard + Colab notebook
task-04-evaluation-report/ reproducible evaluation harness, report & guardrail failure catalog + Colab notebook
```
Tasks import from earlier task folders, so keep all task folders side by side.

## How to run any task
Each task folder has its own README with setup steps. Tasks use only the
Python standard library unless the task README says otherwise.
