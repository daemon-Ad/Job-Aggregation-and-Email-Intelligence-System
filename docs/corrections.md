# Design Corrections Log

This document serves as a historical log of important design corrections made during the development process. It provides context on why the architecture evolved to its current state.

---

## 1. Initial Design Flaws and Corrections

-   **Problem:** The classifier was initially designed to emit FSM intents directly (e.g., "transition to INTERVIEW").
-   **Correction:** An explicit normalization layer was introduced. The classifier now emits generic signals (`INTERVIEW_SIGNAL`), and the `FSM Decision Engine` is responsible for converting that signal into a formal FSM transition intent. This separates interpretation from FSM logic.

-   **Problem:** The FSM was allowed to guess intent or make speculative transitions.
-   **Correction:** All guessing was removed. The FSM is now purely deterministic. An `EMAIL_UNLINKED` event is emitted if an email's corresponding application cannot be determined unambiguously. Irrelevance is expressed by inaction, not by guessing.

-   **Problem:** The decision to transition and the act of mutation were in the same workflow.
-   **Correction:** The logic was split into two separate workflows: the `FSM Decision Engine` (which validates rules and emits an `FSM_TRANSITION_ELIGIBLE` event) and the `FSM Mutator` (which acts as the single authority to perform the state change). This prevents race conditions and ensures state changes are always re-validated.

-   **Problem:** The system was deleting `NON_JOB` emails, destroying a part of the factual record.
-   **Correction:** The principle of "never delete facts" was enforced. All emails are stored. `NON_JOB` was made an explicit classification, allowing these emails to be safely ignored by FSM workflows but retained for other potential uses (like opportunity extraction).

-   **Problem:** The initial `Message-ID` normalization was incomplete.
-   **Correction:** A canonical storage format for Message-IDs was enforced to prevent duplicates and ensure reliable email tracking.

-   **Problem:** FSM logic was becoming complex with edge cases like late email replies.
-   **Correction:** Explicit "late recovery" transitions were added to the FSM (e.g., `NO_RESPONSE` -> `INTERVIEW`), making the state machine more resilient and realistic.
