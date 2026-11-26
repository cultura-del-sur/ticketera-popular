---
status: implemented
story: "5.3"
date: 2026-11-26
---

# Story 5.3 — Search and Admit at the Web Door Desk

## Goal and acceptance

- An assigned worker can search one digital performance by buyer name or short code. Results show that performance, each matching ticket's current admission state, and only records in their assignment.
- The worker explicitly confirms a result; the desk calls the shared 5.2 admission command and shows its definitive admitted/duplicate response with selectable short code and authorized duplicate evidence.
- Empty results, unavailable search, failed or timed-out admission, and lost connectivity have explicit unconfirmed states. The entered query and selected ticket remain visible for retry; the client never infers success from an error.

## Files and design

- `backend/door_access/search.py`: scoped service starts with `require_door_performance`, checks digital mode, filters Ticket by the assigned performance, matches buyer name or human code, and returns bounded results with admission state. It returns no buyer email, QR token, or unrelated records.
- `backend/door_access/rest.py` and `urls.py`: thin GET search route under `/api/v1/door/performances/{id}/tickets/`.
- `web/app/workspace/door/[performanceId]/`: server-side search form and result list; server action for admission; client component holds result and selected ticket across failed saves.

## Verification

- Service/API tests for name/code matches, performance isolation, revoked access, digital/paper state, admission status and bounded output.
- Web typecheck/build; test the shared admission command from 5.2 remains green. No new database race is introduced in search; 5.2 already proves atomic admission.

Completed: PostgreSQL `manage.py test door_access` 12/12, including the existing admission race; isolated SQLite 11 pass and one PostgreSQL race skip. `npm run typecheck` and `npm run build` passed. A subsequent button-label change affects only the text displayed for already-admitted tickets. Search requests and admission saves have eight-second timeouts; the desk preserves the query and ticket row on an unconfirmed save.
