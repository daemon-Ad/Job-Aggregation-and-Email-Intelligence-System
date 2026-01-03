# Job Application Intelligence & Tracking System

This document is the **single source of truth** for the project. It captures what has been planned, what has been built, what problems were solved along the way, and what remains to be done. It is meant to remove confusion and serve as a long-term reference.

---

## 1. Project Objective

Build a **job application tracking system** that:

- Automatically ingests emails related to job applications
- Interprets email meaning (acknowledgment, interview, rejection, etc.)
- Maintains a **correct and auditable application state** using a finite state machine (FSM)
- Handles time-based behavior (no response, archival)
- Allows human override when automation is insufficient
- Is extensible with ML/NLP **without breaking business logic**

This is **not** a CRUD app. It is a **workflow orchestration system**.

---

## 2. Original High-Level Plan (Initial Intent)

Initial intent was simple:

1. Track job applications
2. Read emails automatically
3. Update application status
4. Send reminders

During design, this evolved into a **formal event-driven system** because naive approaches were unsafe and incorrect.

---

## 3. Core Design Principles (Locked)

These principles guided every decision:

- Event-driven architecture
- Append-only event log (no deletes, no updates)
- FSM decisions ≠ FSM mutations
- Single authority for state mutation
- Idempotent workflows
- Separation of concerns
- ML is probabilistic, FSM is deterministic
- Humans can always override automation

---

## 4. Domain Model

### FSM States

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

FSM transitions were explicitly derived and audited. No implicit transitions exist.

---

## 5. Database Design

### Tables

- `companies`
- `job_applications` (holds current FSM state)
- `emails` (immutable facts)
- `events` (append-only event log)
- `reminders`

### Key Decisions

- Emails do **not** directly reference applications
- All relationships are expressed through events
- FSM transitions are represented as events, not just column updates

---

## 6. Workflow Architecture Overview

Workflows are **not chained**. They are connected via:

- Database state
- Presence / absence of events
- Idempotent queries

Manual triggers were used during development. In production, workflows are driven by **cron + events**.

---

## 7. Implemented Workflows (Current State)

### 7.1 Email Ingestion
**Workflow:** `job.email_ingestion_pipeline`
- Trigger: Manual (dev) → IMAP/Gmail (future)
- Stores email as immutable fact
- Emits `EMAIL_RECEIVED`

---

### 7.2 Email Classification
**Workflow:** `job.email_classifier`
- Interprets email text
- Emits signals (e.g. `INTERVIEW_SIGNAL`)
- No FSM knowledge
- ML/NLP will plug in here

---

### 7.3 Email ↔ Application Linking
**Workflow:** `job.email_application_linker`
- Determines which application an email belongs to
- Deterministic, no guessing
- Emits `EMAIL_LINKED` or `EMAIL_UNLINKED`

---

### 7.4 FSM Decision Engine
**Workflow:** `job.fsm_decision_engine`
- Combines:
  - classifier signal
  - linker result
  - current FSM state
- Normalizes signal → FSM intent
- Emits `FSM_TRANSITION_ELIGIBLE`
- Does NOT mutate state

---

### 7.5 FSM Mutator
**Workflow:** `job.fsm_mutator`
- Only workflow allowed to change state
- Re-validates transition pessimistically
- Updates `job_applications.current_state`
- Emits `STATE_TRANSITIONED`

---

### 7.6 Timeout Engine
**Workflow:** `job.timeout_engine`
- Time-based FSM logic
- Emits `FSM_TRANSITION_ELIGIBLE` for NO_RESPONSE / ARCHIVED

---

### 7.7 Reminder Scheduler
**Workflow:** `job.reminder_scheduler`
- Decides when reminders should exist
- Inserts rows into `reminders`
- Emits `REMINDER_SCHEDULED`

---

### 7.8 Reminder Executor
**Workflow:** `job.reminder_executor`
- Sends reminders
- Updates reminder status
- Emits `REMINDER_SENT`

---

### 7.9 Manual Override
**Workflow:** `job.manual_override_pipeline`
- Allows user-driven FSM transitions
- Uses same FSM rules + mutator
- Fully auditable

---

## 8. Major Design Corrections Made

### Problems Identified and Fixed

- Prevented classifier from emitting FSM intent
- Introduced explicit normalization layer
- Prevented FSM from guessing intent
- Rejected speculative event types (e.g. FSM_TRANSITION_SKIPPED)
- Split decision vs mutation into separate workflows
- Added late recovery transitions

These fixes significantly improved correctness.

---

## 9. ML/NLP Integration Plan

ML/NLP is **not embedded in n8n**.

### Design

- Separate Docker container
- Python + FastAPI
- HTTP interface
- Stateless service

### Responsibility

- Input: subject + body
- Output: `{ category, confidence }`

ML does NOT:
- Touch DB
- Emit events
- Know FSM states

---

## 10. Operationalization Plan (Next Mandatory Steps)

### Phase 1 – Make system run automatically

- Replace manual triggers with:
  - IMAP/Gmail trigger for ingestion
  - Cron triggers for all processors

### Phase 2 – Enable workflows in order

1. Ingestion
2. Classifier
3. Linker
4. FSM decision engine
5. FSM mutator
6. Timeout engine
7. Reminder scheduler
8. Reminder executor

---

## 11. UI (Future)

UI is intentionally deferred.

Planned:
- Read-only dashboard
- Application list
- Timeline per application

---

## 12. Tech Stack Summary

### Core
- Linux Mint
- Docker / Docker Compose
- n8n (workflow orchestration)
- Postgres (event store + state)

### Logic
- SQL
- JavaScript (n8n Function nodes)

### ML (planned)
- Python
- FastAPI
- spaCy / scikit-learn / embeddings

---

## 13. Current Status (Honest)

- Architecture: COMPLETE
- FSM correctness: COMPLETE
- Core workflows: COMPLETE
- Operational triggers: NOT ENABLED
- ML/NLP: DESIGNED, NOT IMPLEMENTED
- UI: NOT STARTED

---

## 14. Final Grounding Statement

This project is **architecturally correct but operationally paused**.

The remaining work is execution and wiring, not redesign.

---

## 15. How to Use This Document

When confused, ask:

- Is this a design problem? → Refer to FSM & workflows
- Is this an execution problem? → Enable triggers
- Is this an intelligence problem? → Improve classifier only

This document replaces all ad-hoc explanations.

