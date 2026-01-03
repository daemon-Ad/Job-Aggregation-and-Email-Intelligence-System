# Job Application Intelligence & Tracking System — Truth Paper

This document is the **single source of truth** for the project. It reflects the *actual state* of the system as designed and partially implemented, including all corrections, boundary decisions, and updated understanding reached so far. Nothing here is aspirational unless explicitly marked as future work.

---

## 1. What This Project Is (Truth, Not Marketing)

This project is a **job application intelligence and tracking engine** built using **event-driven design** and a **finite state machine (FSM)**.

At the current stage:

- The **architecture is fully designed and validated**
- The **core FSM logic is implemented and correct**
- The system is **not yet fully operationalized** (manual triggers still exist)
- ML/NLP is **designed, but not implemented yet**
- No UI exists yet

Correct description:

> A partially operational event-driven system with a complete FSM core, deterministic workflows, and a pluggable intelligence layer.

---

## 2. Original Objective

The original intent was to:

- Automatically track job applications
- Read incoming emails
- Detect application progress (acknowledgment, interview, rejection)
- Update application state
- Send reminders

During design, this evolved into a **formal event-driven system**, because naive approaches were unsafe and not auditable.

---

## 3. Locked Design Principles

These principles are non-negotiable and already enforced:

- Event-driven architecture
- Append-only events (no deletes, no updates)
- Immutable facts
- FSM decisions ≠ FSM mutations
- Single authority for state mutation
- Idempotent workflows
- Separation of concerns
- ML is probabilistic, FSM is deterministic
- Humans can override automation

---

## 4. Domain Model — FSM

### States

- DISCOVERED
- APPLIED
- ACKNOWLEDGED
- ASSESSMENT
- INTERVIEW
- OFFER (terminal)
- REJECTED (terminal)
- NO_RESPONSE
- ARCHIVED (terminal)
- WITHDRAWN (terminal, manual)

### FSM Characteristics

- FSM transitions are **explicitly hardcoded**
- No implicit transitions
- Late recovery from NO_RESPONSE is supported
- Manual override uses the same FSM rules

---

## 5. Database Design (Final)

### Tables

- `companies`
- `job_applications`
- `emails` (immutable)
- `events` (append-only)
- `reminders`

### Critical Decisions

- Emails do **not** directly reference applications
- Application linkage is expressed via events
- FSM state is stored only in `job_applications.current_state`
- All interpretation lives in `events.payload`

No enums are used for categories. Categories are **data**, not schema.

---

## 6. Email Ingestion (Fact Layer)

### Workflow: `job.email_ingestion_pipeline`

- Trigger: Manual (dev) → IMAP (prod)
- Ingests **all emails**, including personal/non-job
- Normalizes email fields
- Canonical Message-ID normalization enforced
- Inserts into `emails`
- Emits `EMAIL_RECEIVED`

### Canonical Email Shape

```json
{
  "message_id": "<id@domain>",
  "sender": "no-reply@company.com",
  "subject": "...",
  "body": "...",
  "received_at": "..."
}
```

No ML, no filtering, no deletion happens here.

---

## 7. Email Classification (Interpretation Layer)

### Workflow: `job.email_classifier`

This is the **only place where meaning is assigned**.

#### Outputs

- Job-related categories:
  - APPLICATION_ACK
  - INTERVIEW_SIGNAL
  - ASSESSMENT_SIGNAL
  - OFFER_SIGNAL
  - REJECTION_SIGNAL
- Non-job category:
  - NON_JOB

`NON_JOB` is a **terminal classifier outcome**, not an FSM state.

#### Current State (Now)

- Rule-based classification
- `NON_JOB` produced when no job signal is detected

#### Future State

- ML/NLP service replaces or augments rules
- ML returns `{ category, confidence }`
- Rule node arbitrates (threshold + fallback)

ML is **independent**, external, and stateless.

---

## 8. Email ↔ Application Linking

### Workflow: `job.email_application_linker`

Purpose:

> Determine which job application (if any) an email belongs to.

Behavior:

- Considers **only job-related categories**
- Ignores `NON_JOB`
- Uses sender domain → company → applications
- Emits:
  - `EMAIL_LINKED`
  - or `EMAIL_UNLINKED`

No guessing. Ambiguity is explicit.

---

## 9. FSM Decision Engine

### Workflow: `job.fsm_decision_engine`

Responsibilities:

- Combine:
  - EMAIL_CLASSIFIED (job-only)
  - EMAIL_LINKED
  - current FSM state
- Normalize classifier category → FSM intent
- Emit `FSM_TRANSITION_ELIGIBLE`

A **dedicated normalization node** converts category → intent.

FSM never consumes raw classifier output.

---

## 10. FSM Mutator (Single Authority)

### Workflow: `job.fsm_mutator`

- Only workflow allowed to change state
- Revalidates transition pessimistically
- Updates `job_applications.current_state`
- Emits `STATE_TRANSITIONED`

FSM correctness is enforced here.

---

## 11. Time-Based Automation

### Workflow: `job.timeout_engine`

- Triggered by cron
- Detects inactivity
- Emits `FSM_TRANSITION_ELIGIBLE` for:
  - NO_RESPONSE
  - ARCHIVED

Timeouts do not depend on new emails.

---

## 12. Reminder System

### Reminder Scheduler

- Workflow: `job.reminder_scheduler`
- Creates reminder intent
- Inserts into `reminders`
- Emits `REMINDER_SCHEDULED`

### Reminder Executor

- Workflow: `job.reminder_executor`
- Sends notifications
- Updates reminder status
- Emits `REMINDER_SENT`

Reminders do not mutate FSM state.

---

## 13. Manual Override

### Workflow: `job.manual_override_pipeline`

- User-triggered
- Emits MANUAL intent
- Uses same FSM rules and mutator
- Fully auditable

---

## 14. Workflow Orchestration Model (Important)

- Only ingestion listens to the outside world
- All other workflows:
  - Triggered by cron
  - Act only when DB state requires action

Workflows are connected via **events + queries**, not direct calls.

---

## 15. What Is NOT Implemented Yet

- IMAP trigger fully enabled in production
- Cron triggers enabled system-wide
- ML/NLP classifier service
- UI / dashboard

These are execution steps, not design gaps.

---

## 16. What Was Corrected During Design

- Prevented ML from influencing ingestion
- Prevented FSM from guessing intent
-our fix ensures canonical Message-ID storage
- Rejected deletion of NON_JOB emails
- Added explicit NON_JOB classification
- Clarified that irrelevance is expressed by inaction

---

## 17. What Comes Next (Execution Plan)

1. Replace manual trigger with IMAP
2. Add cron triggers to all processors
3. Run system end-to-end once
4. Implement ML/NLP service
5. Add minimal observability / UI

---

## 18. Final Grounding Statement

The system is **architecturally complete but operationally paused**.

Remaining work is execution and wiring, not redesign.

---

## 19. Mental Model to Remember

> Ingest everything → Interpret meaning → Act selectively → Never delete facts.

This document supersedes all prior explanations.

