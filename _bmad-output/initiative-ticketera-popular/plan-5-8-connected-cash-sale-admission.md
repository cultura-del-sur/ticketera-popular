---
status: complete
story: "5.8"
date: 2026-11-26
---

# Story 5.8 — Connected cash sales and admission

## Goal and acceptance

- Given a door assignment on the performance's local date, when a worker
  submits quantity and total cash collected, then one cash sale and one
  admission per entry are saved atomically, with cash provenance and no QR.
- Given an uncertain response, when the same idempotency key and payload are
  retried, then the same saved result is returned; a changed payload conflicts.
  The door form keeps its entered values and key until confirmation.
- Given another performance, revoked assignment, wrong date, exhausted
  physical capacity, or invalid amount, then the service denies or rejects
  without exposing another buyer's or sale's details.

## Design and files

- New `cash_sales` app: `CashSale` records performance, worker, quantity,
  total collected in ARS minor units, `connected` provenance, timestamp,
  idempotency key and payload fingerprint. `CashAdmission` has one row per
  sold entry and admission timestamp, with a unique sale/position constraint.
  No online `Order`/`Ticket`, QR, buyer email, or inferred payment fee is
  created. Cash collected is treated as the admission base amount, with zero
  separately charged service fee and discount; no breakdown beyond the
  entered amount is inferred.
- Service calls `require_door_performance`, locks `Performance`, rechecks
  assignment, then compares capacity against online claimed stage quantities,
  connected cash quantities, and any manual pending-buyer admissions not
  already held. It creates sale and admissions in one transaction and returns
  a narrow confirmation. Read/list endpoints are scoped to assigned function.
- `catalog.stages.stage_availability` caps new online reservations by remaining
  physical capacity after cash sales. Both online checkout and cash command
  lock Performance, preventing online/cash oversell races.
- Artist/venue report and CSV gain cash rows from the same ledger; cash rows
  have no buyer fields or QR. Filters and totals use the same monetary facts.
- Door workspace gets a cash form with a persistent retry key, explicit
  pending/failure/success states, and a saved result. No separate paper mark.

## Verification

- SQLite service/API/report tests for date, assignment, capacity, idempotency,
  transaction rollback, exact cent allocation, and cash filter/export.
- PostgreSQL race between online reservation and cash sale and between two
  cash sales for the final place, after coordinating the shared test database.
- Web typecheck/build and review of retained form details on an uncertain
  response; `git diff --check`.

## Coordination

Door story 5.6 owns `door_access` files and migration 0004 until its commit;
this story uses its guard and may read its pending-admission model afterward.
No `door_access` edits are planned. Door 5.9 later records explicitly offline
cash, including possible historical overage without connected capacity check.

## Result and review

- Added `CashSale`/`CashAdmission` with connected provenance, immutable cash
  total, per-entry admission, positive-value and unique-position constraints,
  and per-performance idempotency. The service checks local performance date,
  active door assignment, and remaining physical capacity under a
  `Performance` row lock; it saves sale and admissions in one transaction.
- Physical occupancy counts online stage claims, cash sales, and manual
  pending-buyer admissions. Stage availability limits subsequent online
  reservations; late approved payment reacquisition uses the same physical
  capacity gate and records `paid_unfulfilled/capacity_unavailable` rather
  than issuing into a cash-occupied seat.
- Door web form accepts quantity and ARS collected, persists its key and
  details in session storage, locks details after an uncertain response, and
  only claims success on a validated saved response. The saved result and
  recent sales appear without QR or paper mark.
- Artist/venue reports and CSV include cash admissions as `cash` rows with
  `connected` provenance, exact per-entry cent allocation, no buyer fields,
  and zero separately charged fee/discount. No cash payment provider attempt
  or QR ticket is fabricated.
- Verification: 32 SQLite tests across cash sales, artist reporting/export,
  and stage availability passed (two PostgreSQL-only races skipped there);
  2 PostgreSQL races passed (two cash commands for last seat, cash versus
  online reservation); web typecheck/build passed; Django migration check
  found no pending `cash_sales` changes; `git diff --check` passed.
- Review: revoked/unassigned workers receive the same narrow denial as an
  unknown performance; a replay with changed monetary terms conflicts;
  admission write failure rolls back the sale; cash and online cannot claim
  the same final seat. Story 5.9 owns offline backfill and explicit historical
  overage, outside this connected-sale command.
