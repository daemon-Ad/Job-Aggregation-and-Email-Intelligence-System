-- =========================
-- Companies
-- =========================
CREATE TABLE companies (
    company_id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    domain TEXT,
    careers_url TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(domain)
);

-- =========================
-- Job Applications
-- =========================
CREATE TABLE job_applications (
    application_id SERIAL PRIMARY KEY,
    company_id INTEGER NOT NULL,
    role_title TEXT NOT NULL,
    current_state TEXT NOT NULL,
    applied_date TIMESTAMP,
    last_state_change TIMESTAMP,
    source TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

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
    email_id SERIAL PRIMARY KEY,
    message_id TEXT UNIQUE NOT NULL,
    sender TEXT NOT NULL,
    subject TEXT,
    body TEXT,
    received_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- =========================
-- Events (Audit Log)
-- =========================
CREATE TABLE events (
    event_id SERIAL PRIMARY KEY,
    event_type TEXT NOT NULL,
    application_id INTEGER,
    payload JSONB,
    triggered_by TEXT NOT NULL, -- system | user
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (application_id) REFERENCES job_applications(application_id),
    CHECK (event_type IN (
      'EMAIL_RECEIVED','EMAIL_LINKED','STATE_TRANSITIONED',
      'REMINDER_SCHEDULED','REMINDER_SENT',
      'MANUAL_OVERRIDE'
    ))
);

-- =========================
-- Reminders
-- =========================
CREATE TABLE reminders (
    reminder_id SERIAL PRIMARY KEY,
    application_id INTEGER NOT NULL,
    reminder_type TEXT NOT NULL,
    scheduled_for TIMESTAMP NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    created_by TEXT NOT NULL, -- system | user
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (application_id) REFERENCES job_applications(application_id)
);

-- =========================
-- Email Classification Status (Read Model)
-- =========================
CREATE TABLE email_classification_status (
    email_id INTEGER PRIMARY KEY REFERENCES emails(email_id) ON DELETE CASCADE
);

-- =========================
-- Opportunities
-- =========================
CREATE TABLE opportunities (
    id TEXT PRIMARY KEY, -- MD5 hash of apply_url for deduplication
    job_url TEXT,
    apply_url TEXT UNIQUE NOT NULL,
    link_text TEXT,
    score INTEGER,
    reasons JSONB,
    source_type TEXT NOT NULL, -- 'telegram' or 'email'
    source_id TEXT NOT NULL,    -- telegram message_id or email_id
    metadata TEXT,              -- e.g., Telegram chat title
    discovered_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- =========================
-- Opportunity Processing Queue
-- =========================
-- This table acts as a queue for job opportunity links that are extracted
-- from emails. A separate workflow processes items from this queue.
CREATE TABLE opportunity_processing_queue (
    id SERIAL PRIMARY KEY,
    email_id INTEGER,
    job_links JSONB NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed_at TIMESTAMP,

    CONSTRAINT fk_email_id_in_opp_queue
        FOREIGN KEY (email_id)
        REFERENCES emails(email_id)
        ON DELETE SET NULL,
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
    id SERIAL PRIMARY KEY,
    email_id INTEGER UNIQUE NOT NULL,
    reason TEXT, -- e.g., "OPPORTUNITY_SIGNAL with no links found"
    status VARCHAR(20) NOT NULL DEFAULT 'pending', -- 'pending', 'reviewed', 'processed'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_email_id_in_review_queue
        FOREIGN KEY (email_id)
        REFERENCES emails(email_id)
        ON DELETE CASCADE
);
