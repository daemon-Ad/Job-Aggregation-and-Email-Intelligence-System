## 1. WORKFLOW PURPOSE:

Convert an incoming email into:

* a stored email record
* zero or more events
* a possible state transition

---

## 2. HIGH LEVEL FLOW:

Email arrives
   ↓
Normalize email
   ↓
Store in emails table
   ↓
Emit EMAIL_RECEIVED event
   ↓
Classify intent
   ↓
Decide: does this affect an application?
   ↓
If yes → validate transition
   ↓
If valid → update state + emit STATE_TRANSITIONED event

---

## 3. EMAIL CATEGORIES:

* JOB_POSTING
* APPLICATION_ACK
* ASSESSMENT_INVITE
* INTERVIEW_INVITE
* REJECTION
* OFFER
* OTHER

---

## 4. TRANSITION TABLE:

| Current State | Trigger / Email Category | New State    | Notes / Automation Logic                             |
| ------------- | ------------------------ | ------------ | ---------------------------------------------------- |
| DISCOVERED    | MANUAL_OVERRIDE          | APPLIED      | User confirms application was sent manually.         |
| APPLIED       | APPLICATION_ACK          | ACKNOWLEDGED | Confirmation email received.                         |
| APPLIED       | ASSESSMENT_INVITE        | ASSESSMENT   | Fast-track to assessment stage.                      |
| APPLIED       | INTERVIEW_INVITE         | INTERVIEW    | Fast-track to interview stage.                       |
| APPLIED       | REJECTION                | REJECTED     | Early screening rejection.                           |
| APPLIED       | TIMEOUT (14 days)        | NO_RESPONSE  | Auto-transition when no acknowledgement is received. |
| ACKNOWLEDGED  | ASSESSMENT_INVITE        | ASSESSMENT   | Assessment invitation received.                      |
| ACKNOWLEDGED  | INTERVIEW_INVITE         | INTERVIEW    | Interview invitation received.                       |
| ACKNOWLEDGED  | REJECTION                | REJECTED     | Rejection after acknowledgement.                     |
| ACKNOWLEDGED  | TIMEOUT (30 days)        | NO_RESPONSE  | Auto-transition after being ghosted.                 |
| ASSESSMENT    | INTERVIEW_INVITE         | INTERVIEW    | Assessment passed.                                   |
| ASSESSMENT    | REJECTION                | REJECTED     | Assessment failed.                                   |
| INTERVIEW     | OFFER                    | OFFER        | Job offer received.                                  |
| INTERVIEW     | REJECTION                | REJECTED     | Rejected after interview.                            |
| NO_RESPONSE   | REJECTION                | REJECTED     | Late rejection processed.                            |
| NO_RESPONSE   | INTERVIEW_INVITE         | INTERVIEW    | Late recovery of process.                            |
| NO_RESPONSE   | APPLICATION_ACK          | ACKNOWLEDGED | Late acknowledgement received.                       |
| NO_RESPONSE   | TIMEOUT (long-term)      | ARCHIVED     | Auto-archival of inactive applications.              |
| ANY           | MANUAL_OVERRIDE          | WITHDRAWN    | User explicitly withdraws application.               |
| ANY           | OTHER                    | No Change    | Email logged only, no state transition.              |

---

## 5. FAILURE SCENARIOS:

* **Duplicate Email Detected**: If an email with the same `message_id` already exists, the workflow stops after logging a duplicate detection event.
* **Low Confidence Classification**: If classification confidence is below threshold, no state transition occurs and a `MANUAL_REVIEW_REQUIRED` event is logged.
* **Multiple Application Match**: If an email maps to multiple applications, no automatic transition is performed; the event is logged for manual resolution.
* **Invalid State Transition**: If the transition is not allowed by the transition table, the state remains unchanged and an error event is logged.
* **Database Write Failure**: Workflow retries according to policy; on failure, execution is sent to dead-letter handling.
* **Missing Company or Application Link**: Email is stored, event logged, but no state transition attempted until linkage is resolved.

**Rule**: Classification alone never changes state. Only validated transitions result in state changes.

