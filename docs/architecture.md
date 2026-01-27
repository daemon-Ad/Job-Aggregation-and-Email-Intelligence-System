# Job Application Intelligence System: Architecture

This document is the **single source of truth** for the system's architecture. It describes the design, principles, and workflows that define the project.

---

## 1. Project Objective

This project is an **automated system designed to manage the entire job application lifecycle**, from discovery to decision. It brings order and intelligence to the job hunting process.

It performs three key functions:
1.  **Aggregation:** It discovers new job opportunities from various sources (Telegram, email, and a planned browser extension).
2.  **Application Recording:** It maintains a perfect, auditable record of every job application submitted.
3.  **Email Intelligence:** It understands replies from employers to automatically update the status of the relevant application.

---

## 2. Locked Design Principles

These principles are non-negotiable and are enforced by the architecture:

- **Event-driven architecture:** The system is built around a log of immutable events.
- **Append-only events:** Events are never deleted or updated, providing a perfect audit trail.
- **Immutable facts:** Data from the outside world (like emails) is stored as unchangeable facts.
- **Separation of Concerns:** Workflows are small, independent, and have a single responsibility.
- **FSM decisions ≠ FSM mutations:** The decision to change state is separate from the action of changing state.
- **Single authority for state mutation:** Only one dedicated workflow (`FSM Mutator`) can alter application state.
- **Idempotent workflows:** Workflows can be run multiple times with the same input and will not produce duplicate outcomes or errors.
- **ML is probabilistic, FSM is deterministic:** The system uses deterministic FSM logic to manage state, while treating probabilistic ML/NLP outputs as signals to be interpreted.
- **Humans can override automation:** Manual overrides follow the same rules and are logged as events, ensuring auditability.

---

## 3. Domain Model — Finite State Machine (FSM)

### 3.1. Application States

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

### 3.2. State Transition Rules

The FSM ensures that an application can only move between states in a valid manner. The rules are as follows:

| Current State | Trigger / Email Category | New State    | Notes / Automation Logic                             |
| ------------- | ------------------------ | ------------ | ---------------------------------------------------- |
| DISCOVERED    | MANUAL_OVERRIDE          | APPLIED      | User confirms application was sent manually.         |
| APPLIED       | APPLICATION_ACK          | ACKNOWLEDGED | Confirmation email received.                         |
| APPLIED       | ASSESSMENT_SIGNAL        | ASSESSMENT   | Fast-track to assessment stage.                      |
| APPLIED       | INTERVIEW_SIGNAL         | INTERVIEW    | Fast-track to interview stage.                       |
| APPLIED       | REJECTION_SIGNAL         | REJECTED     | Early screening rejection.                           |
| APPLIED       | TIMEOUT (14 days)        | NO_RESPONSE  | Auto-transition when no acknowledgement is received. |
| ACKNOWLEDGED  | ASSESSMENT_SIGNAL        | ASSESSMENT   | Assessment invitation received.                      |
| ACKNOWLEDGED  | INTERVIEW_SIGNAL         | INTERVIEW    | Interview invitation received.                       |
| ACKNOWLEDGED  | REJECTION_SIGNAL         | REJECTED     | Rejection after acknowledgement.                     |
| ACKNOWLEDGED  | TIMEOUT (30 days)        | NO_RESPONSE  | Auto-transition after being ghosted.                 |
| ASSESSMENT    | INTERVIEW_SIGNAL         | INTERVIEW    | Assessment passed.                                   |
| ASSESSMENT    | REJECTION_SIGNAL         | REJECTED     | Assessment failed.                                   |
| INTERVIEW     | OFFER_SIGNAL             | OFFER        | Job offer received.                                  |
| INTERVIEW     | REJECTION_SIGNAL         | REJECTED     | Rejected after interview.                            |
| NO_RESPONSE   | REJECTION_SIGNAL         | REJECTED     | Late rejection processed.                            |
| NO_RESPONSE   | INTERVIEW_SIGNAL         | INTERVIEW    | Late recovery of process.                            |
| NO_RESPONSE   | APPLICATION_ACK          | ACKNOWLEDGED | Late acknowledgement received.                       |
| NO_RESPONSE   | TIMEOUT (long-term)      | ARCHIVED     | Auto-archival of inactive applications.              |
| ANY           | MANUAL_OVERRIDE          | WITHDRAWN    | User explicitly withdraws application.               |

---

## 4. Database Design

### Tables

- `companies`
- `job_applications`
- `emails` (immutable)
- `events` (append-only)
- `reminders`
- `opportunities`

### Critical Decisions

- Data like emails and events are immutable.
- Application-email linkage is expressed via events, not direct foreign keys.
- The authoritative FSM state is stored only in `job_applications.current_state`, which is updated by the `FSM Mutator`.
- All interpretation of raw data (e.g., what an email *means*) is stored in the `events.payload`.
- Categories are treated as data, not schema-level enums.

---

## 5. Ingestion Workflows

### 5.1. Telegram Opportunity Ingestion Pipeline

This is a live, asynchronous Python application that discovers job opportunities from Telegram channels.

- **Architecture:** It operates as a multi-stage producer-consumer pipeline using `asyncio` queues.
    1.  **Listener (`TelegramListener`):** Connects to the Telegram API and listens for new messages in target channels. New messages are placed into a `message_queue`.
    2.  **Link Extractor (`link_extractor_worker`):** Consumes from the `message_queue`, extracts job page URLs from the message text, and places them into a `job_url_queue`.
    3.  **Scraper (`ScraperWorker`):** Multiple concurrent workers consume from the `job_url_queue`. They visit each job page URL and use a sophisticated scoring algorithm (`httpx_find`) to identify the direct "Apply" link. The final, high-confidence application links are placed into an `apply_link_queue`.
    4.  **Database Writer (`Database`):** A final worker consumes from the `apply_link_queue` and saves the opportunity to the `opportunities` table, handling duplicates.

### 5.2. Email Ingestion Pipeline

**Workflow:** `job.email_ingestion_pipeline`

- **Trigger:** IMAP/webhook.
- Ingests all emails, normalizes their fields, and stores them as immutable records in the `emails` table.
- Emits an `EMAIL_RECEIVED` event.

### 5.3. Browser Extension Ingestion (Future)

**Workflow:** `application.extension_ingestion_pipeline`

- **Purpose:** To capture application details directly from the browser, providing a highly reliable source of `APPLIED` events.
- **Workflow:** The user clicks the extension on a job application page. The extension scrapes the page for details (company, role). The user confirms, and the extension calls a secure API endpoint that directly creates the application in the database and emits a validated `APPLICATION_SUBMITTED_VIA_EXTENSION` event.

---

## 6. Interpretation & Processing Workflows

### 6.1. Email Classification

**Workflow:** `job.email_classifier`

- **Trigger:** `EMAIL_RECEIVED` event.
- **Logic:** Interprets the email's content to assign a high-level category.
- **Output:** Emits an `EMAIL_CLASSIFIED` event containing **exactly one** of the following categories in its payload:
    - **FSM-related:** `APPLICATION_ACK`, `INTERVIEW_SIGNAL`, `ASSESSMENT_SIGNAL`, `OFFER_SIGNAL`, `REJECTION_SIGNAL`.
    - **Aggregation-related:** `OPPORTUNITY_SIGNAL`.
    - **Irrelevant:** `NON_JOB`.

### 6.2. Opportunity Extraction from Email

**Workflow:** `opportunity.email_extractor`

- **Trigger:** An `EMAIL_CLASSIFIED` event where the payload category is `NON_JOB`.
- **Logic:** Parses the email body to find and extract job links.
- **Output:** Inserts extracted data into the `opportunities` table and emits `OPPORTUNITY_EXTRACTED_FROM_EMAIL`.

### 6.3. Email ↔ Application Linker

**Workflow:** `job.email_application_linker`

- **Trigger:** An `EMAIL_CLASSIFIED` event with an FSM-related category.
- **Logic:** Uses the sender's domain and other heuristics to find the corresponding `job_applications` entry.
- **Output:** Emits `EMAIL_LINKED` or `EMAIL_UNLINKED`.

---

## 7. FSM & Application Management Workflows

### 7.1. FSM Decision Engine

**Workflow:** `job.fsm_decision_engine`

- **Trigger:** An `EMAIL_LINKED` event.
- **Logic:** Combines the classifier's signal with the application's current state to determine if a valid transition exists.
- **Output:** Emits `FSM_TRANSITION_ELIGIBLE`.

### 7.2. FSM Mutator (Single Authority)

**Workflow:** `job.fsm_mutator`

- **Trigger:** `FSM_TRANSITION_ELIGIBLE` event.
- **Logic:** Re-validates the transition and updates the `job_applications.current_state` field.
- **Output:** Emits `STATE_TRANSITIONED`.

### 7.3. Time-Based Automation (Timeout Engine)

**Workflow:** `job.timeout_engine`

- **Trigger:** Cron schedule.
- **Logic:** Scans for applications that have been inactive for a defined period.
- **Output:** Emits `FSM_TRANSITION_ELIGIBLE` for `NO_RESPONSE` or `ARCHIVED` states.

---

## 8. Supporting Workflows

### 8.1. Reminder System

- **Scheduler (`job.reminder_scheduler`):** Creates reminder rows in the `reminders` table and emits `REMINDER_SCHEDULED`.
- **Executor (`job.reminder_executor`):** Queries for pending reminders, sends notifications, and emits `REMINDER_SENT`.

### 8.2. Manual Override

**Workflow:** `job.manual_override_pipeline`

- **Trigger:** A user-initiated action.
- **Logic:** Allows a user to manually trigger a state transition, flowing through the same FSM rules for consistency.
- **Output:** Emits a `MANUAL_OVERRIDE` event.

---

## 9. Optimizations

### 9.1. Email Classification Read Model

To optimize the `job.email_classifier` workflow, a dedicated read model (Projection) is used.

- **Table:** `email_classification_status` (`email_id` PRIMARY KEY)
- **Workflow:**
    1. An `EMAIL_RECEIVED` event triggers an `INSERT` into this table.
    2. A `CLASSIFIED` event triggers a `DELETE` from this table.
- **Benefit:** The classifier queries this small, simple table to find work, which is much faster than scanning the main `events` table.
