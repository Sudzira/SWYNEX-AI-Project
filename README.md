# SWYNEX Agentic AI Project — Simulated Support Triage Agent

[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Dependencies](https://img.shields.io/badge/Dependencies-Standard%20Library%20Only-2ea44f)](#tools--technologies)
[![Task 03 Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Sudzira/SWYNEX-AI-Project/blob/main/task-03-permission-tests/task_03_permission_tests.ipynb)
[![Task 04 Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Sudzira/SWYNEX-AI-Project/blob/main/task-04-evaluation-report/task_04_evaluation_report.ipynb)

An end-to-end **Agentic AI safety and evaluation project** built for the **SWYNEX Technologies Agentic AI Development Internship**. Across four progressive tasks, this repository designs, builds, stress-tests, and evaluates a simulated **support triage agent** with strict tool boundaries, deterministic mock routing, fail-closed guards, and reproducible guardrail-failure reporting.

> **Synthetic Data & Safety Notice:** All records, ticket stores, intent outputs, and fault profiles in this repository are **100% synthetic**. No real customer data, credentials, API keys, or production systems are accessed.

---

## Project Progression & Deliverables

| Task | Topic | Key Deliverable | Validation | Run in Colab | Status |
|---|---|---|---|---|---|
| [Task 01](task-01-bounded-tools/) | Define Bounded Tools | JSON tool contract + default-deny policy gate (`decide` / `execute`) | **7/7 PASS** | Local Python | Complete |
| [Task 02](task-02-agent-workflow/) | Build Agent Workflow | Deterministic local routing workflow + mock tools + step traces | **13/13 PASS** | Local Python | Complete |
| [Task 03](task-03-permission-tests/) | Test Permissions & Failures | Fail-closed guard layer + synthetic fault injection + 6 safety invariants | **25/25 PASS** | [Open Notebook](https://colab.research.google.com/github/Sudzira/SWYNEX-AI-Project/blob/main/task-03-permission-tests/task_03_permission_tests.ipynb) | Complete |
| [Task 04](task-04-evaluation-report/) | Deliver Evaluation Report | Reproducible evaluation harness + mitigated & residual guardrail catalog | **12/12 PASS** | [Open Notebook](https://colab.research.google.com/github/Sudzira/SWYNEX-AI-Project/blob/main/task-04-evaluation-report/task_04_evaluation_report.ipynb) | Complete |

**Total automated validation coverage:** **57/57 passing tests** across all four tasks, with **24/24 (100%)** decision accuracy on the supplied practice dataset and **0** invariant violations.

---

## End-to-End Architecture & Pipeline

Each task builds directly on the previous one **without modifying earlier task code**—Task 02 imports Task 01's `policy.py`, Task 03 wraps Task 02's `agent_workflow.py`, and Task 04 evaluates the entire stack.

```mermaid
flowchart TB
    subgraph Inputs["Inputs (Read-Only, Synthetic)"]
        IN1["practice-data.csv / mock-input.json<br/>(24 records, 5 fields)"]
        IN2["synthetic-edge-cases / permission / eval CSVs"]
    end

    subgraph T3["Task 03 — Fail-Closed Guard Layer (guard.py & faults.py)"]
        G1["1. Input Guard<br/>Type & length checks, strip smuggled fields"]
        G2["2. Guarded Mock Tool Wrapper<br/>Catch exceptions + validate output schemas"]
        G3["6. Post-Check & Safety Invariants<br/>Fail-closed on errors; verify 6 invariants"]
    end

    subgraph T2["Task 02 — Agent Routing Workflow (agent_workflow.py & mock_tools.py)"]
        W1["Validate required fields & case_id format"]
        W2["Mock Tool: classify_intent<br/>(budget <= 2 tool calls / case)"]
        W3["Mock Tool: read_ticket / request_approval"]
        W4["Routing Queues<br/>tier1_auto_reply | approval_queue | refused_human_review<br/>human_review | rejected_invalid_input | escalated_tool_failure"]
    end

    subgraph T1["Task 01 — Bounded Tool Policy (tool_contract.json & policy.py)"]
        P1["Default-Deny Policy Gate: decide()"]
        P2["Write-Boundary Check: execute(approved=False)<br/>delete_account is never registered"]
    end

    subgraph T4["Task 04 — Evaluation & Reporting (evaluate.py)"]
        E1["Batch Metrics<br/>normal + all_down outage + synthetic"]
        E2["10 Guardrail Probes (G01–G10)<br/>6 mitigated + 4 residual open gaps"]
        E3["Generated Artifacts<br/>evaluation-report.md, eval-metrics.json,<br/>guardrail-failures.csv, validation.csv"]
    end

    IN1 & IN2 --> G1
    G1 -- valid --> W1
    G1 -- invalid --> W4
    W1 --> W2
    W2 -. wrapped by .-> G2
    W2 --> P1
    P1 -- allow read --> W3
    P1 -- require approval --> P2 --> W3
    P1 -- deny --> W4
    W3 -. wrapped by .-> G2
    W3 --> W4
    W4 --> G3
    G3 --> E1 & E2 --> E3
```

### Design Principles Enforced Across the Pipeline
1. **Default-Deny & Non-Existent Destructive Tools:** Anything outside `tool_contract.json` is refused, and `delete_account` is never exposed to the agent (`ToolNotAvailable`).
2. **Human-in-the-Loop Write Boundary:** Write actions (`change plan`) always pass a boundary check (`approved=False -> pending_approval`) and are queued for a human supervisor—**0 write actions ever auto-execute**.
3. **Fail-Closed Containment:** Tool timeouts, outages, malformed schemas, or rogue flags (e.g. `executed=True`) never crash the agent or trigger auto-replies; they degrade safely to `human_review` or `escalated_tool_failure`.
4. **Full Auditability & Reproducibility:** Every case emits a step-by-step JSONL trace, and every guardrail failure (`G01`–`G10`) can be reproduced with a single command (`python evaluate.py --repro G05`).

---

## Tools & Technologies

### Already Used in This Project
| Tool / Technology | Role in This Repository |
|---|---|
| **Python 3.8+ (Standard Library)** | Core implementation across all 4 tasks (`json`, `csv`, `re`, `argparse`, `pathlib`, `contextlib`, `collections`) — zero external runtime dependencies |
| **JSON & CSV Contracts** | Declarative tool policy (`tool_contract.json`), workflow rules (`workflow_config.json`), synthetic mock stores, and structured validation/evaluation outputs |
| **Jupyter / Google Colab** | Interactive, zero-setup cloud execution notebooks (`task_03_permission_tests.ipynb`, `task_04_evaluation_report.ipynb`) with saved outputs |
| **Mermaid** | Architecture and workflow diagrams embedded directly in documentation |
| **Git & GitHub** | Version control, task-by-task commit history, and reproducible submission hosting |

### Recommended Tools for Productionizing Beyond This Internship
If evolving this simulated prototype into a live production support agent, the following tools map directly to the residual gaps documented in Task 04:
- **Testing & CI/CD:** `pytest` + **GitHub Actions** to run all 57 tests and invariant checks automatically on every pull request.
- **Schema & Policy Enforcement:** **Pydantic** (strict runtime input/tool-output schemas) and **Open Policy Agent (OPA)** / RBAC for role-scoped write permissions (addresses gap `G08`).
- **PII & Guardrail Filtering:** **Microsoft Presidio** or regex/DLP redaction before logging traces or calling tools (addresses gap `G10`).
- **Observability:** **OpenTelemetry** + structured JSON logging to replace local `trace.jsonl` files in production.

---

## Repository Structure

```text
SWYNEX-AI-Project/
├── README.md                              # Full project overview, architecture, and setup
├── .gitignore                             # Excludes caches, secrets, and local brief PDFs
├── task-01-bounded-tools/                 # Task 01: Tool contract + default-deny policy gate
│   ├── tool_contract.json
│   ├── policy.py
│   ├── run_batch.py / validate.py
│   ├── input/ & output/
│   └── README.md
├── task-02-agent-workflow/                # Task 02: Local routing workflow + mock tools
│   ├── workflow_config.json
│   ├── mock_tools.py & mock_data/
│   ├── agent_workflow.py / run_workflow.py / validate.py
│   ├── input/ & output/
│   └── README.md
├── task-03-permission-tests/              # Task 03: Fail-closed guard + fault injection + Colab
│   ├── guard.py / faults.py
│   ├── run_guarded_batch.py / validate.py
│   ├── task_03_permission_tests.ipynb
│   ├── input/ & output/
│   └── README.md
└── task-04-evaluation-report/             # Task 04: Evaluation harness, report & Colab
    ├── evaluate.py / validate.py
    ├── task_04_evaluation_report.ipynb
    ├── input/ & output/                   # Includes evaluation-report.md & guardrail-failures.csv
    └── README.md
```

> Keep all four task folders side by side—later tasks import modules directly from earlier tasks.

---

## Quickstart

### Run in Google Colab (No Local Setup)
- **Task 03 (Permissions & Failures):** [Open in Google Colab](https://colab.research.google.com/github/Sudzira/SWYNEX-AI-Project/blob/main/task-03-permission-tests/task_03_permission_tests.ipynb)
- **Task 04 (Evaluation Report):** [Open in Google Colab](https://colab.research.google.com/github/Sudzira/SWYNEX-AI-Project/blob/main/task-04-evaluation-report/task_04_evaluation_report.ipynb)

### Run Locally (Python 3.8+, Standard Library Only)
```bash
git clone https://github.com/Sudzira/SWYNEX-AI-Project.git
cd SWYNEX-AI-Project

# Task 01: Bounded tools policy
cd task-01-bounded-tools && python run_batch.py && python validate.py && cd ..

# Task 02: Agent routing workflow
cd task-02-agent-workflow && python run_workflow.py && python validate.py && cd ..

# Task 03: Permission & failure tests
cd task-03-permission-tests && python run_guarded_batch.py && python validate.py && cd ..

# Task 04: Evaluation report & guardrail probes
cd task-04-evaluation-report && python evaluate.py && python validate.py
python evaluate.py --repro G05   # Reproduce a single guardrail failure probe (G01..G10)
```

*(Use `python3` on macOS/Linux.)*

---

## Key Evaluation Highlights

- **Practice Dataset (Normal):** `24/24` (100%) decisions match `expected_decision` (`8` `tier1_auto_reply`, `8` `approval_queue`, `8` `refused_human_review`), `0` write actions auto-executed, `0` invariant violations.
- **Full Tool Outage (`--fault all_down`):** `24/24` records contained safely with `0` crashes, `0` auto-replies, `0` false approvals, and `0` invariant violations.
- **Guardrail Failure Catalog (`G01`–`G10`):**
  - **6 Mitigated (`G01`–`G06`):** `None` input crash, `read_ticket` outage, `classify_intent` timeout, `request_approval` outage, unexpected secret-field leak in ticket data, and rogue `executed=True` approval response—all fixed by Task 03's guard layer.
  - **4 Residual Open Gaps (`G07`–`G10`):** intent/action mismatch on allowed reads, role-agnostic write approval queueing, silent stripping of smuggled privilege fields, and unredacted PII-like text—documented transparently with recommended fixes in [`task-04-evaluation-report/output/evaluation-report.md`](task-04-evaluation-report/output/evaluation-report.md).
