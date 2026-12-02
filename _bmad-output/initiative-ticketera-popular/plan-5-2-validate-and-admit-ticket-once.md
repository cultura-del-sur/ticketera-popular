---
status: implemented
story: "5.2"
date: 2026-11-26
---

# Story 5.2 — Validate and Admit a Ticket Once

## Goal and acceptance

- Given a worker assigned to a digital performance and an issued valid ticket, accepting its QR token or human code creates one durable admission, with time and performance. The first mark locks digital mode.
- Repeated or concurrent attempts return `already_admitted` and the first admission time, purchaser and order quantity to the assigned worker. One admission row exists.
- Unknown, malformed, wrong-performance, pending-order and paper-mode tickets never create an admission; the result says why. An unassigned worker gets a generic access denial before ticket lookup.
- No correction command is exposed. El Taller must settle correction authority and audit rules before one is built.

## Design

- Add `DoorControl` one-to-one with Performance, with default `digital` mode and `locked_at`. Story 5.5 may select paper before lock. The first digital admission sets `locked_at`; future mode changes must respect it.
- Add `Admission` with unique Ticket FK, Performance FK, actor and immutable admission time. The service checks assignment, then locks Performance, DoorControl, and Ticket in one transaction. It rechecks assignment under the performance lock, validates ticket/order state, then creates admission. The unique constraint is a final guard.
- Add one thin `POST /api/v1/door/performances/{performance}/admissions/` adapter accepting `code` (human code or QR token). It does no search, preview, or correction; 5.3 and 5.4 will call the shared service.
- Keep buyer details solely in the authorized duplicate response. Unknown/wrong/pending/paper states return no buyer fields.

## Verification

- Service/API tests for both identifiers, duplicates, invalid/unknown/wrong-performance/pending/paper, scope denial and revocation, and digital lock.
- PostgreSQL race test with two independent connections to prove exactly one admission row and one admitted result.
- Django check, migration check, and web typecheck/build if the shared door page changes.

Completed: `POSTGRES_PASSWORD=ticketera-local DJANGO_DEBUG=1 ... uv run --offline python manage.py test door_access` (9/9 pass, including the two-connection race); isolated SQLite suite (8 pass, one PostgreSQL race skipped); `makemigrations --check --dry-run` (no changes). No web page changed in this story; the shared REST command is ready for the web desk and phone scanner stories.

## Operating decision

Admission correction authority and audit rules remain open with El Taller. This implementation has no correction operation.
