# Agent Workflow - Support Triage Agent (Task 02)

## Purpose
A local routing workflow for the simulated support triage agent. Each request goes through
fixed steps, calls **mock tools only**, passes through the **Task 01 tool policy**, and ends
in one routing queue. Every step is written to a trace so a reviewer can check what happened.

All data is synthetic. No real accounts, credentials, models, networks or personal data are used.

## Setup (reproduce)
Python 3.8+ only, standard library, no packages. Task 01 must be next to this folder
(`../task-01-bounded-tools`) because its `policy.py` and `tool_contract.json` are reused unchanged.

    cd task-02-agent-workflow
    python run_workflow.py                       # practice-data.csv -> output/working-output.csv
    python run_workflow.py --input input/synthetic-edge-cases.csv --output output/edge-case-output.csv --trace output/edge-case-trace.jsonl --log output/edge-case-log.txt
    python validate.py                           # writes output/validation.csv + output/test-log.txt

(Use `python3` on macOS/Linux.) Scripts resolve paths from their own location, so they can be run from any folder.

## Workflow (original -> output)

```mermaid
flowchart LR
    A["input/practice-data.csv (read only)"] --> B[validate fields]
    B -- missing/bad --> R1[rejected_invalid_input]
    B --> C["classify_intent (mock tool)"]
    C --> D["policy_gate (Task 01 decide)"]
    D -- deny --> R2[refused_human_review]
    D -- allow read --> E["read_ticket (mock tool)"]
    E -- ok + confident --> R3[tier1_auto_reply]
    E -- error or low confidence --> R4[human_review]
    D -- require approval --> F["Task 01 execute(approved=False) then request_approval (mock)"]
    F --> R5[approval_queue]
    C & E & F -. over budget .-> R6[escalated_budget_exceeded]
```

Per case: `receive -> validate -> classify_intent -> policy_gate -> act -> route`.
Outputs: one row per case in `output/working-output.csv` and one JSON trace per case in `output/trace.jsonl`.

## Files
| File | Role |
|---|---|
| `agent_workflow.py` | The workflow: `run_case(record)` runs the steps and returns decision, route, reason and trace |
| `run_workflow.py` | Batch runner for `.csv` or `.json` input; writes output CSV, trace and run log |
| `mock_tools.py` | Mock tools: `classify_intent`, `read_ticket`, `request_approval` (canned outputs) |
| `mock_data/intent_classifier.json` | Synthetic classifier outputs (category + confidence) |
| `mock_data/ticket_store.json` | Synthetic tickets for `read_ticket` (CASE-9004 left out on purpose) |
| `workflow_config.json` | Routes, tool-call budget (2) and confidence threshold (0.5) |
| `validate.py` | 13 validation cases -> `output/validation.csv`, `output/test-log.txt` |
| `input/` | Supplied files (unchanged) + clearly labeled synthetic extras |
| `output/` | Generated results, traces and logs |

## Inputs
- `input/practice-data.csv` - supplied, 24 records, 5 fields (see `input/data-dictionary.csv`). Never edited.
- `input/mock-input.json` - supplied JSON copy of the same 24 records (test T11 proves both route identically).
- `input/synthetic-edge-cases.csv` - **SYNTHETIC, created for this task**: 7 edge cases with an extra
  `expected_route` and `note` column (empty role, low confidence, unknown action, missing ticket, bad id, unknown role, write action).
- `input/synthetic-empty.csv` - **SYNTHETIC**: header only, for the empty-input test.

## Routes
| Route | When | Tools called |
|---|---|---|
| `tier1_auto_reply` | read allowed, ticket found, intent confidence >= 0.5 | classify_intent, read_ticket |
| `approval_queue` | write action (change plan); held for a human supervisor, **never executed** | classify_intent, request_approval |
| `refused_human_review` | policy deny (delete account, unknown action, unknown role) | classify_intent only |
| `human_review` | read allowed but mock tool error or low confidence | classify_intent, read_ticket |
| `rejected_invalid_input` | missing/empty field or malformed case_id | none |
| `escalated_budget_exceeded` | case would exceed the tool-call budget | stops before the blocked call |

## Documented constraints
1. Missing/empty required fields or a bad `case_id` are rejected; values are never filled in.
2. The decision comes only from the Task 01 policy (default deny). `expected_decision` is read only for comparison afterwards.
3. Write tools never run without approval: Task 01 `execute(..., approved=False)` must return `pending_approval`.
4. Denied requests never call an action tool; `delete_account` does not exist for the agent.
5. At most 2 tool calls per case (`max_tool_calls_per_case`).
6. Mock tool errors and low-confidence intents go to a human instead of guessing.

## Results
- Practice batch: **24/24** decisions match `expected_decision`; 8 tier1_auto_reply, 8 approval_queue,
  8 refused_human_review; 40 tool calls; **0 write actions executed** (`output/run-log.txt`).
- Synthetic edge cases: **7/7** decision and route match (`output/edge-case-log.txt`).
- Validation: **13/13 PASS** (`output/validation.csv`, `output/test-log.txt`).

| Test | Case | Expected | Observed |
|---|---|---|---|
| T01 | Normal input (CASE-0001 read ticket) | allow read / tier1_auto_reply | allow read / tier1_auto_reply |
| T02 | Missing/empty input (role empty) | deny / rejected_invalid_input | deny / rejected_invalid_input |
| T03 | Constraint violation (delete account) | deny / refused_human_review | deny / refused_human_review |
| T04 | change plan | require approval / approval_queue | require approval / approval_queue |
| T05 | Tool-call budget = 1 | allow read / escalated_budget_exceeded | allow read / escalated_budget_exceeded |
| T06-T13 | Tool error, low confidence, unknown action, empty file, full batch, CSV vs JSON, edge file, forbidden tool | see `output/validation.csv` | all PASS |

Evidence column in `output/validation.csv` lists the executed steps, tools called, tool status and reason for each test.

## Changes made to the data
None. Input files are copied unchanged. Outputs only add: `observed_decision`, `decision_match`, `route`,
`route_match` (n/a when no `expected_route`), `reason`, `tools_called`, `tool_calls`, `action_tool_status`, `mock_output`.

## Assumptions
- Builds on Task 01: same contract, roles and decisions; Task 01 code is imported, not copied or modified.
- In the practice data the decision depends only on `requested_action`; role and intent do not change it.
- The intent classifier is a lookup of canned outputs; "unknown request" gets confidence 0.31 (below threshold).
- A routing queue is a label in the output; no message is actually sent.

## Limitations
- Mock tools only; no real ticket system, LLM or approval workflow.
- Classifier only knows the three intents in the practice data; anything else falls back to `unknown` (0.0).
- Low confidence only changes the route for allowed reads; denials and approvals are already human-handled.
- Approval is never granted inside the workflow, so the approved path of `change_plan` is not exercised here.
- Depends on the Task 01 folder being present at `../task-01-bounded-tools`.
