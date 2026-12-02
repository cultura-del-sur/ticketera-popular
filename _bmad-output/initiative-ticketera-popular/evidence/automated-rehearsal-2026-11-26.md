---
status: local-automated-passed-external-pending
story: "5.10"
date: 2026-11-26
base_commit: 375ba30
---

# Local automated rehearsal — 2026-11-26

The backend PostgreSQL suite ran after collecting the admin static assets:
`python manage.py collectstatic --noinput --verbosity 0`, then
`python manage.py test --verbosity 1` with the documented local database
environment. Result: **188 tests passed**, 0 failures, 0 errors; Django system
check reported 0 issues. Runtime was 84.148 seconds. The suite includes quote,
reservation, coupon, invitation, payment reconciliation and mail worker,
digital and paper admission, pending-buyer decisions, connected and offline
cash sales, reports, export, access control, and PostgreSQL race cases.

The first full run found two admin tests lacking collected static assets and
one old assertion that expected `quote_changed` when a coupon's reserved uses
were exhausted. Static collection and the assertion correction addressed
those findings; the full rerun passed. The isolated local restore rehearsal
also passed: required order, ticket, and admission counts and SHA-256 hashes
matched, cash tables matched, and both temporary databases were deleted. See
`restore-synthetic-local-2026-11-26.json`.

These are local automated results. Paid provider approval, SMTP delivery,
managed staging backup restore, phone scan timing, printed-list legibility,
and the staffed El Taller door rehearsal have **no observed result** yet.
The [field evidence template](first-event-rehearsal-template.md) remains
pending and paid launch remains blocked.
