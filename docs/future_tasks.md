# Future Tasks & Operationalization Plan

This document outlines the planned features and execution steps required to make the system fully operational.

---

## 1. Operationalization Plan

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

## 2. What Is NOT Implemented Yet

- IMAP trigger fully enabled in production
- Cron triggers enabled system-wide
- ML/NLP classifier service
- UI / dashboard

These are execution steps, not design gaps.

---

## 3. Future Features

### 3.1. ML/NLP Classifier Service

- **Status:** Designed, Not Implemented
- **Design:** A separate, stateless Python/FastAPI service will be built.
- **Responsibility:** It will receive email text and return a classification object (e.g., `{ category, confidence }`). The main n8n workflow will use this output to arbitrate a final decision. The ML service will not touch the database or emit events.

### 3.2. Browser Extension

- **Status:** Planned
- **Purpose:** To capture job application submissions directly from the browser, bypassing the complexity of email parsing for initial application recording.
- **Workflow:** The extension will send validated data (Company, Role, URL, Date) to a dedicated API endpoint, which will create the `job_applications` entry and emit a validated `APPLICATION_SUBMITTED_VIA_EXTENSION` event.

### 3.3. UI / Dashboard

- **Status:** Planned
- **Purpose:** A read-only interface to provide visibility into the system.
- **Features:**
  - View a list of all job applications and their current states.
  - View a detailed event timeline for each individual application.
