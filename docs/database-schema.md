# Database Schema

## Table: companies
| Column Name | Type | Description |
|---|---|---|
| company_id | Primary Key | Unique identifier for the company |
| name | String | Name of the company |
| domain | String | Company domain (e.g., company.com) |
| careers_url | String | URL to the company's careers page |

## Table: job_applications
| Column Name | Type | Description |
|---|---|---|
| application_id | Primary Key | Unique identifier for the application |
| company_id | Foreign Key | Reference to companies.company_id |
| role_title | String | Title of the job role |
| current_state | String | Current state of the application |
| applied_date | Timestamp | Date when the application was submitted |
| last_state_change | Timestamp | Date of the last state transition |

## Table: emails
*Stores immutable email data.*
| Column Name | Type | Description |
|---|---|---|
| email_id | Primary Key | Unique identifier for the email |
| message_id | String | Gmail Message ID |
| sender | String | Email address of the sender |
| subject | String | Subject line of the email |
| body | Text | Content of the email |
| received_at | Timestamp | When the email was received |
| company_id | Foreign Key | Reference to companies.company_id (nullable) |
| application_id | Foreign Key | Reference to job_applications.application_id (nullable) |

## Table: events
*Audit log of system and user actions.*
| Column Name | Type | Description |
|---|---|---|
| event_id | Primary Key | Unique identifier for the event |
| event_type | Enum | EMAIL_RECEIVED, STATE_TRANSITIONED, MANUAL_OVERRIDE, etc. |
| application_id | Foreign Key | Reference to job_applications.application_id (nullable) |
| email_id | Foreign Key | Reference to emails.email_id (nullable) |
| previous_state | String | State before the event |
| new_state | String | State after the event |
| triggered_by | Enum | system / user |
| created_at | Timestamp | When the event occurred |
| metadata | JSON | Additional event-specific data |

## Table: reminders
| Column Name | Type | Description |
|---|---|---|
| reminder_id | Primary Key | Unique identifier for the reminder |
| application_id | Foreign Key | Reference to job_applications.application_id |
| type | Enum | follow-up, interview, deadline |
| scheduled_for | Timestamp | When the reminder is set to trigger |
| status | Enum | pending, sent, cancelled |
| created_by | String | Entity that created the reminder |
