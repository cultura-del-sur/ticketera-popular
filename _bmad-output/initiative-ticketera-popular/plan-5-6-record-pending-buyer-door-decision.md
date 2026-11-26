---
status: implemented
story: "5.6"
date: 2026-11-26
---

# Story 5.6 — Record a Pending-Buyer Door Decision

## Goal and acceptance criteria

- Given a pending buyer on the immutable paper snapshot, an active venue
  administrator can request current provider status when connectivity allows.
  The screen shows both current status and snapshot time; the paper document
  is never silently rewritten.
- Given an explicit admit or deny decision, record actor, time, order,
  snapshot, observed payment state, reason, and actual in-person admission as
  separate audit facts. Later payment failure cannot delete either fact.
- A door worker without venue administration cannot write the exception and
  sees an escalation route. Pending payment never becomes a valid ticket.

## Design and files

- Add append-only `PendingBuyerDecision` linked to an order and paper
  snapshot, with unique client idempotency key. Add separate
  `PendingBuyerDoorAdmission` facts linked to decisions only when the
  administrator records actual entry. Multiple partial entries may sum to the
  order quantity, checked under the Performance and Order lock. Neither
  creates or validates a `Ticket`.
- A protected service checks the active venue, paper mode, snapshot inclusion
  and order/performance scope. It can call the existing authoritative payment
  reconciliation command on an explicit status refresh; provider failure
  returns a retry state while preserving the snapshot.
- Expose scoped admin read/refresh/decision routes and a paper-workflow UI
  that shows snapshot time, current checked time, context input, decision,
  recorded outcome, and a visible worker escalation instruction.

## Verification

- Test scope denial, immutable snapshot, pending/failed/approved transitions,
  idempotent retry, separate admission fact, and failure preservation.
  PostgreSQL tests cover concurrent decision requests.
- Run relevant Django checks and web typecheck/build.

Completed: PostgreSQL focused suite passed 7/7 including simultaneous
decision race; isolated SQLite 6/6 passed. `makemigrations --check --dry-run`, `npm run typecheck`,
and `npm run build` passed. A failed provider refresh leaves the prior state
visible and the immutable snapshot unchanged; approved/failed transitions
retain the historical manual admission. Actual El Taller door policy remains
an operating decision.

## Operational limit

El Taller's exact escalation and refund procedures remain undecided. This
story records what a manager actually did; it does not approve a payment,
issue a ticket, promise a refund, or retroactively change attendance.
