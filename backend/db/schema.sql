-- =========================
-- Companies
-- =========================
CREATE TABLE companies (
    company_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    domain TEXT,
    careers_url TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(domain)
);

-- =========================
-- Job Applications
-- =========================
CREATE TABLE job_applications (
    application_id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    role_title TEXT NOT NULL,
    current_state TEXT NOT NULL,
    applied_date DATETIME,
    last_state_change DATETIME,
    source TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (company_id) REFERENCES companies(company_id),
    CHECK (current_state IN (
      'DISCOVERED','APPLIED','ACKNOWLEDGED','ASSESSMENT',
      'INTERVIEW','OFFER','REJECTED','WITHDRAWN','ARCHIVED','NO_RESPONSE'
    ))
);

-- =========================
-- Emails (Immutable)
-- =========================
CREATE TABLE emails (
    email_id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id TEXT UNIQUE NOT NULL,
    sender TEXT NOT NULL,
    subject TEXT,
    body TEXT,
    received_at DATETIME NOT NULL,

    company_id INTEGER,
    application_id INTEGER,

    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (company_id) REFERENCES companies(company_id),
    FOREIGN KEY (application_id) REFERENCES job_applications(application_id)
);

-- =========================
-- Events (Audit Log)
-- =========================
CREATE TABLE events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    application_id INTEGER,
    email_id INTEGER,
    previous_state TEXT,
    new_state TEXT,
    triggered_by TEXT NOT NULL, -- system | user
    metadata TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (application_id) REFERENCES job_applications(application_id),
    FOREIGN KEY (email_id) REFERENCES emails(email_id),
    CHECK (event_type IN (
      'EMAIL_RECEIVED','STATE_TRANSITIONED',
      'REMINDER_SCHEDULED','REMINDER_SENT',
      'MANUAL_OVERRIDE'
    ))
);

-- =========================
-- Reminders
-- =========================
CREATE TABLE reminders (
    reminder_id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id INTEGER NOT NULL,
    reminder_type TEXT NOT NULL,
    scheduled_for DATETIME NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    created_by TEXT NOT NULL, -- system | user
    FOREIGN KEY (application_id) REFERENCES job_applications(application_id)
);

-- =========================
-- Opportunity Processing Queue
-- =========================
-- This table acts as a queue for job opportunity links that are extracted
-- from emails. A separate workflow processes items from this queue.
CREATE TABLE opportunity_processing_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email_id INTEGER,
    job_links TEXT NOT NULL, -- Storing as JSON text
    status TEXT NOT NULL DEFAULT 'pending',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    processed_at DATETIME,

    FOREIGN KEY (email_id) REFERENCES emails(email_id),
    CHECK (status IN ('pending', 'processing', 'processed', 'failed'))
);

-- Index for efficiently querying pending items
CREATE INDEX idx_opp_queue_status ON opportunity_processing_queue(status);

-- =========================
-- Manual Review Queue
-- =========================
-- This table holds emails that were classified as opportunities but
-- failed initial link extraction, requiring manual review or a more
-- powerful LLM-based extraction process.
CREATE TABLE manual_review_queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email_id INTEGER UNIQUE NOT NULL,
    reason TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (email_id) REFERENCES emails(email_id) ON DELETE CASCADE
);



