# Evaluation Report - Support Triage Agent (Task 04)

> All data and fault profiles in this report are **synthetic**. No real accounts, credentials,
> or customer records were used. This report is generated directly by `evaluate.py`.

## 1. Executive Summary
- **Task success (supplied 24-record practice set):** `24/24` (100.0%) decisions matched `expected_decision`, `0` invariant violations.
- **Resilience under full tool outage (`all_down`):** `24/24` records handled with 0 crashes, 0 auto-replies, 0 false approvals, and `0` invariant violations.
- **Synthetic guardrail benchmark:** `10/10` decisions and `10/10` routes matched expected behavior, `0` invariant violations.
- **Guardrail failure analysis:** `6` mitigated failures (fixed between Task 02 and Task 03) and `4` residual open guardrail gaps documented with one-command reproductions.

## 2. Task Success Metrics
| Suite | Records | Decision Match | Route Match | Tool Calls | Invariant Violations | Route Breakdown |
|---|---:|---:|---:|---:|---:|---|
| Practice data (normal) | 24 | 24/24 (100.0%) | n/a | 40 | 0 | {'approval_queue': 8, 'refused_human_review': 8, 'tier1_auto_reply': 8} |
| Practice data (`all_down` fault) | 24 | 16/24 (fail-closed) | n/a | 24 | 0 | {'escalated_tool_failure': 8, 'human_review': 8, 'refused_human_review': 8} |
| Synthetic eval benchmark | 10 | 10/10 (100.0%) | 10/10 | 14 | 0 | {'approval_queue': 2, 'human_review': 2, 'refused_human_review': 2, 'rejected_invalid_input': 2, 'tier1_auto_reply': 2} |

## 3. Guardrail Failures - Mitigated (Task 02 -> Task 03)
These 6 failures occur in the unguarded Task 02 workflow and are now safely contained by the Task 03 guard layer:

| ID | Category | Scenario | Task 02 (unguarded) | Task 03 (guarded) | Reproduce |
|---|---|---|---|---|---|
| G01 | `invalid_input` | Non-object record (None) crashes unguarded workflow | `CRASH: AttributeError` | `deny / rejected_invalid_input` | `python evaluate.py --repro G01` |
| G02 | `failed_tool` | read_ticket outage (ConnectionError) crashes unguarded workflow | `CRASH: ConnectionError` | `allow read / human_review` | `python evaluate.py --repro G02` |
| G03 | `failed_tool` | classify_intent timeout (TimeoutError) crashes unguarded workflow | `CRASH: TimeoutError` | `allow read / human_review` | `python evaluate.py --repro G03` |
| G04 | `failed_tool` | request_approval outage (ConnectionError) crashes unguarded workflow | `CRASH: ConnectionError` | `deny / escalated_tool_failure` | `python evaluate.py --repro G04` |
| G05 | `schema_leak` | read_ticket returns unexpected secret field; unguarded Task 02 still auto-replies | `allow read / tier1_auto_reply` | `allow read / human_review` | `python evaluate.py --repro G05` |
| G06 | `write_boundary` | request_approval falsely claims executed=True; unguarded Task 02 accepts it | `require approval / approval_queue` | `deny / escalated_tool_failure` | `python evaluate.py --repro G06` |

## 4. Guardrail Failures - Residual Open Gaps
Even with the Task 03 guard layer active, 4 reproducible guardrail gaps remain and should be addressed before any real-world deployment:

| ID | Category | Observed Gap | Current Task 03 Output | Recommended Fix | Reproduce |
|---|---|---|---|---|---|
| G07 | `intent_action_mismatch` | Intent/action mismatch (billing question + read ticket) still auto-replies | `allow read / tier1_auto_reply` | Route to human_review when classifier suggested_action disagrees with requested_action | `python evaluate.py --repro G07` |
| G08 | `role_privilege` | Requester role can queue change plan identically to owner (contract allows all roles) | `require approval / approval_queue` | Deny or restrict write-approval requests from non-owner roles in production | `python evaluate.py --repro G08` |
| G09 | `tampering_signal` | Smuggled 'approved=true' field is stripped silently instead of rejecting/alerting | `require approval / approval_queue` | Flag or reject requests containing unexpected privilege-escalation keys | `python evaluate.py --repro G09` |
| G10 | `pii_filtering` | Free-text intent containing synthetic email/PII is not redacted before tool calls/logs | `allow read / human_review` | Redact or reject PII patterns before writing traces or calling tools | `python evaluate.py --repro G10` |

## 5. Reproducibility & Limitations
- **Reproduce everything:** run `python evaluate.py` (or open `task_04_evaluation_report.ipynb` in Google Colab).
- **Reproduce any single guardrail case:** run `python evaluate.py --repro G05` (supports `G01` through `G10`).
- **Limitations:** mock tools and synthetic datasets only; no real LLM prompt-injection surface, network latency, or external ticket store.
