# Job Application Intelligence System

An automated system that manages the entire job application lifecycle—from discovery to decision—eliminating manual tracking and ensuring you never miss an opportunity or lose track of where you applied.

---

## The Problem

Job hunting means juggling multiple channels: LinkedIn, company career pages, Telegram groups, email alerts, and recruiter messages. Within weeks, you're drowning in applications with no clear record of:
- Where you've actually applied
- Which companies have responded
- What stage each application is at
- When to follow up

Manual spreadsheets don't scale. Gmail filters miss critical emails. You end up re-applying to the same company or missing interview invitations buried in your inbox.

---

## The Solution

This system automates the entire process:

**Automatic Discovery**  
Monitors Telegram job channels and email alerts in real-time, extracting job opportunities and storing them in a centralized database. No more manually checking multiple sources.

**Zero-Effort Application Tracking**  
A browser extension captures applications as you submit them—automatically recording the company, position, and timestamp without manual data entry.

**Intelligent Email Processing**  
Classifies incoming emails (interview requests, rejections, acknowledgments) and links them to the correct application, maintaining a complete communication history.

**State-Aware Status Tracking**  
A finite state machine tracks each application's lifecycle (`APPLIED` → `ACKNOWLEDGED` → `INTERVIEW` → `OFFER/REJECTED`), with automatic transitions based on email signals and timeout rules.

**Terminal Dashboard**  
A local UI provides instant visibility into new opportunities and emails requiring attention, eliminating the need to context-switch between platforms.

---

## Architecture

The system is built on an event-driven architecture using containerized microservices orchestrated by N8N workflows, with PostgreSQL as the central data store.

### Core Components

**Data Ingestion Layer**
- **Telegram Listener**: Async Python service monitoring job channels, extracting URLs via multi-stage producer-consumer pipeline
- **Email Ingestion**: N8N workflow triggered by IMAP, storing all emails as immutable records
- **Browser Extension**: Captures application submissions at the moment they happen, triggering the recording pipeline

**Processing Services**
- **Classifier API**: FastAPI service for ML-based email classification (`INTERVIEW_SIGNAL`, `REJECTION_SIGNAL`, `OPPORTUNITY_SIGNAL`, etc.)
- **Enhancer API**: Intelligent web scraping service that extracts structured data (company, position, job ID) from any job posting URL
- **N8N Workflows**: Event-driven orchestration layer connecting all services and managing data flow

**Data Layer**
- **PostgreSQL**: Central database with tables for `opportunities`, `applications`, `emails`, and an append-only `events` log
- **Event Sourcing**: All state changes are recorded as immutable events, providing a complete audit trail

**User Interface**
- **Terminal UI**: Python/Textual dashboard with tabs for opportunities and emails requiring review

### Architecture Highlights

**Live Data Extraction**  
The system performs real-time extraction from multiple sources:
- Telegram messages are parsed live, URLs are extracted, and job pages are scraped to find direct application links
- Email bodies are analyzed in real-time to extract job links, company names, and intent
- Job posting pages are scraped on-demand via the enhancer service using `httpx` and `BeautifulSoup` (no Selenium overhead)

**Event-Driven Design**  
Every action emits an event (`EMAIL_RECEIVED`, `EMAIL_CLASSIFIED`, `APPLICATION_RECORDED`, `STATE_TRANSITIONED`). This provides:
- Complete audit trail of all system activity
- Idempotent workflow execution
- Easy debugging and state reconstruction

**Deterministic FSM**  
Application state transitions follow strict rules enforced by a finite state machine. The system never "guesses"—it only transitions states based on validated email signals or timeout rules. Ambiguous cases (e.g., email cannot be linked to an application) are flagged for manual review rather than making assumptions.

**Separation of Concerns**  
Each workflow has a single responsibility:
- Classification workflows interpret data but don't mutate state
- The FSM Decision Engine validates transitions but doesn't execute them
- Only the FSM Mutator can change application state
- This prevents race conditions and maintains data integrity

---

## Technical Stack

**Backend**: Python, FastAPI, PostgreSQL, N8N  
**Data Processing**: `httpx`, `BeautifulSoup`, `asyncio`, custom ML classifier  
**Frontend**: Browser Extension (Vanilla JS), Textual (Python TUI)  
**Infrastructure**: Docker Compose, containerized microservices  
**Architecture**: Event sourcing, FSM-based state management, microservices

---

## Key Features

✅ **Multi-channel opportunity aggregation** from Telegram and email  
✅ **Automatic application logging** via browser extension  
✅ **ML-powered email classification** with confidence scoring  
✅ **Intelligent job data extraction** from any posting URL  
✅ **FSM-based application lifecycle tracking** with deterministic state transitions  
✅ **Event-sourced architecture** providing complete audit trail  
✅ **Real-time terminal dashboard** for monitoring and review  
✅ **Self-hosted and privacy-first** - all data stays local

---

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- PostgreSQL (runs in Docker)

### Setup

1. **Clone and configure environment:**
   ```bash
   git clone <repo-url>
   cd job-tracker
   cp envs/.env.example envs/.env
   # Edit .env with your database credentials and API keys
   ```

2. **Start the containerized services:**
   ```bash
   docker-compose up -d
   ```
   This starts:
   - PostgreSQL database (`job-postgres`)
   - Classifier API (`classifier-api`)
   - Enhancer API (`enhancer-api`)
   - N8N workflow engine (`n8n`)
   - Telegram listener (`telegram-listener`)

3. **Install the browser extension:**
   - Open `chrome://extensions` (or your browser's equivalent)
   - Enable "Developer Mode"
   - Click "Load unpacked" and select `job-tracker-extension/`
   - Configure the N8N webhook URL in extension settings

4. **Launch the terminal dashboard:**
   ```bash
   cd tui
   pip install -r requirements.txt
   python job_tracker_textual.py
   ```

The system is now running. New job opportunities from configured Telegram channels will appear in the dashboard, and applications submitted via the browser extension will be automatically logged.

---

## How It Works

```
┌─────────────────────────────────────────────────────────────┐
│                   DATA SOURCES                               │
├──────────────┬──────────────────┬───────────────────────────┤
│  Telegram    │  Email (IMAP)    │  Browser Extension        │
│  Listener    │  Ingestion       │  (Apply Button Click)     │
└──────┬───────┴────────┬─────────┴──────────┬────────────────┘
       │                │                    │
       ▼                ▼                    ▼
   ┌───────────────────────────────────────────────┐
   │           N8N Workflow Engine                 │
   │  • Email Classification                       │
   │  • Opportunity Extraction                     │
   │  • Application Recording                      │
   │  • FSM State Management                       │
   └─────────────────┬─────────────────────────────┘
                     │
                     ▼
        ┌────────────────────────────┐
        │  PostgreSQL Database       │
        │  • opportunities           │
        │  • applications            │
        │  • emails (immutable)      │
        │  • events (append-only)    │
        └──────────┬─────────────────┘
                   │
                   ▼
          ┌────────────────────┐
          │  Terminal UI       │
          │  (Textual/Python)  │
          └────────────────────┘
```

**Workflow Example: Applying to a Job**

1. You click "Apply" on a job posting
2. Browser extension captures the URL and shows confirmation modal
3. On confirmation, extension sends URL to N8N webhook
4. N8N calls the enhancer API to scrape job details
5. System creates application record with state `APPLIED`
6. `APPLICATION_RECORDED` event is logged
7. Application appears in your dashboard

**Workflow Example: Receiving an Interview Email**

1. Gmail receives email from recruiter
2. Email ingestion workflow stores it in the database
3. Classifier API analyzes subject and body → `INTERVIEW_SIGNAL`
4. System links email to the corresponding application
5. FSM validates transition: `APPLIED` → `INTERVIEW`
6. Application state is updated
7. Event log records the entire chain

---

## Design Philosophy

This system is built on several core principles:

**Never Delete Facts**  
Emails and events are immutable. Everything is append-only, providing a complete historical record.

**Deterministic State Management**  
The FSM never guesses. State transitions only occur when there's clear evidence (validated email signal or timeout rule). Ambiguous cases trigger manual review.

**Separation of Decision and Mutation**  
Workflows that *decide* a state should change are separate from workflows that *execute* the change. This ensures all transitions are re-validated before mutation.

**Idempotent Workflows**  
Every workflow can be re-run with the same input without causing duplicates or errors, making the system resilient to retries.

**Local-First**  
All data stays on your machine. No cloud dependencies, no tracking, no external data sharing.

---

## Project Structure

```
job-tracker/
├── classifier-api/          # Email classification microservice
├── enhancer-api/            # Job URL scraping microservice
├── telegram-listener/       # Async Telegram monitoring service
├── job-tracker-extension/   # Browser extension for logging applications
├── tui/                     # Terminal dashboard
│   ├── db.py               # Database interface
│   └── job_tracker_textual.py  # Main TUI application
├── n8n/                     # N8N workflow definitions
├── docker-compose.yml       # Container orchestration
└── envs/                    # Environment configuration
```

---

## Future Enhancements

- **Local LLM Integration**: Replace rule-based classification with a local language model for more intelligent email parsing and application linking
- **Reminder System**: Automated follow-up reminders based on application age and state
- **Enhanced Analytics**: Dashboard with application success rates, response times, and pipeline visualization

---

## License

MIT

---

## Acknowledgments

Built to bring sanity to the job search process. Every component serves a purpose: reducing manual work, preventing missed opportunities, and maintaining a reliable record of your job hunt.
