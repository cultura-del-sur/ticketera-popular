---
status: implemented
story: "5.7"
date: 2026-11-26
---

# Story 5.7 — Backfill Paper Attendance

## Goal and acceptance criteria

- Given a paper-locked performance and its immutable printed snapshot, an
  active venue administrator records the ticket rows marked at the door as
  audited paper admissions with the actual entry time. Payment and original
  sale terms do not change.
- Given a duplicate or invalid row, reject the affected mark without erasing
  any previously saved admission. A repeated request is safe to retry.
- Given network or save failure, preserve unsaved selections in the browser
  and never present them as recorded before server confirmation.

## Design and files

- Extend admission facts with explicit `source=paper` and a link to the
  `PaperSnapshot`, or add a dedicated `PaperAdmission` when that preserves the
  existing digital admission semantics more clearly. Ticket ID must be one of
  the snapshot's confirmed-ticket rows; the server validates venue, mode,
  snapshot, and ticket under the Performance lock.
- A protected service accepts a bounded batch of ticket IDs, an actual
  admission time and client idempotency key, and returns saved/duplicate/invalid
  row outcomes. The operation cannot mutate Ticket, Order, or PaymentAttempt.
- The web form lists printable short codes and checkboxes, holds selected
  marks in client state across retry, and distinguishes confirmed saves from
  unsaved marks. Pending buyers from 5.6 remain separate audit records.

## Verification

- Test cross-venue/artist/door-worker denial, snapshot membership, paper mode,
  duplicate and repeated submissions, partial prior saves, and failed save
  recovery. PostgreSQL race verifies one admission per ticket.
- Run Django migration/check, web typecheck/build, and inspect print-to-form
  code mapping. Actual printer markings await the El Taller rehearsal.

## Implementation record

- `PaperAdmission` is a separate paper-source fact linked to one confirmed
  ticket, the immutable snapshot, and an audited `PaperBackfillBatch`. It does
  not alter the digital `Admission`, `Ticket`, `Order`, or payment tables.
- Venue-admin scope and active membership are checked again under the
  performance lock. The locked paper mode and snapshot membership are checked
  server-side. Up to 100 marks per batch receive individual saved, already
  recorded, repeated-in-batch, or invalid outcomes. The batch response is
  stored for idempotent retry.
- The attendance page uses the same `human_code` frozen in the printable
  snapshot. Unsaved selections remain selected after a failed request; only
  confirmed server outcomes are shown as recorded.
- SQLite service/API tests: 5 passed. PostgreSQL concurrent backfill race:
  1 passed, with exactly one admission. Migration check, web typecheck, web
  production build, and `git diff --check` passed. The printed marks and
  browser retry behavior still need the planned manual rehearsal.
