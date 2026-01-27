# Future Tasks & Operationalization Plan

This document outlines the planned features and execution steps required to make the system fully operational.

---

## 1. Implemented Features

### 1.1. ML/NLP Classifier Service

- **Status:** Implemented & Containerized
- **Description:** A separate, stateless Python/FastAPI service that receives email text and returns a classification object (e.g., `{ category, confidence, extracted_data }`). The main n8n workflow uses this output to make decisions.
- **Deployment:**
  - The service is built and run as a Docker container.
  - Configuration is managed via `backend/classifier/Dockerfile` and is integrated into the main `docker-compose.yml`.
  - It runs under the service name `classifier-api` and is accessible to n8n at `http://classifier-api:8000`.

---

## 2. Operationalization Plan

### Phase 1 – Make system run automatically

- Replace manual triggers with:
  - IMAP/Gmail trigger for ingestion
  - Cron triggers for all processors

### Phase 2 – Enable workflows in order

1. Ingestion
2. Classifier (**Implemented as `classifier-api` service**)
3. Linker
4. FSM decision engine
5. FSM mutator
6. Timeout engine
7. Reminder scheduler
8. Reminder executor

---

## 3. What Is NOT Implemented Yet

- IMAP trigger fully enabled in production
- Cron triggers enabled system-wide
- UI / dashboard

These are execution steps, not design gaps.

---

## 4. Future Features

### 4.1. Browser Extension

- **Status:** Planned
- **Purpose:** To capture job application submissions directly from the browser, bypassing the complexity of email parsing for initial application recording.
- **Workflow:** The extension will send validated data (Company, Role, URL, Date) to a dedicated API endpoint, which will create the `job_applications` entry and emit a validated `APPLICATION_SUBMITTED_VIA_EXTENSION` event.

### 4.2. UI / Dashboard

- **Status:** Planned
- **Purpose:** A read-only interface to provide visibility into the system.
- **Features:**
  - View a list of all job applications and their current states.
  - View a detailed event timeline for each individual application.
