## 1. CORE IDEA:
This system models a job application as a finite state machine, where each application exists in exactly one state at any point in time. Transitions between states are triggered by events such as incoming emails, timeouts, or manual user actions. All events are stored immutably to preserve traceability and enable auditability. Automated decisions are explainable and can be overridden manually when necessary.

## 2. Application States:
DISCOVERED
APPLIED
ACKNOWLEDGED
ASSESSMENT
INTERVIEW
OFFER
REJECTED
WITHDRAWN
ARCHIVED
NO_RESPONSE

# Rules:
Only one active state at a time
State must always be explainable
States must map to real Emails

## 3. VALID TRANSACTIONS:
DISCOVERED → APPLIED
APPLIED → ACKNOWLEDGED | NO_RESPONSE
ACKNOWLEDGED → ASSESSMENT | INTERVIEW | REJECTED | NO_RESPONSE
ASSESSMENT → INTERVIEW | REJECTED
INTERVIEW → OFFER | REJECTED
NO_RESPONSE → ARCHIVED | REJECTED
ANY → WITHDRAWN


## 4. Events:
SOMETHING THAT HAPPENS AND IS IMMUTABLE:
EMAIL RECIEVED
STATUS UPDATED
REMAINDER SENT
MANUAL OVERRIDE

## 5. MANUAL OVERRIDE POLICY:
FOR EMAILS IN THE SYSTEM THAT ARE NOT RESPONDED FOR MORE THAN 4 WEEK TIME. 
FOR EMAILS THAT ARE PAST THE DEADLINE
(MORE TO BE DECIDED LATER)

## 6. SOURCE OF TRUTH:
DATABASE : TRUTH
n8n: AUTOMATION COORDINATOR
UI : READ ONLY REFLECTION

