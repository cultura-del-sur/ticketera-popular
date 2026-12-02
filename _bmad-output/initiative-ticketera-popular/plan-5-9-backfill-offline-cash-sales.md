---
status: implemented
story: "5.9"
date: 2026-11-26
depends_on: "5.8 connected cash sale committed"
---

# Story 5.9 — Backfill Offline Cash Sales

## Goal and acceptance

A venue administrator records cash already collected and admissions already
made while the door had no connection. Each saved fact retains distinct
`offline` provenance, the actual local performance date, the recorded amount,
and the later entry timestamp. The service warns about a configured-capacity
overage but saves the historical sale and admissions. An uncertain response can
be retried with the same key without duplicating any row. Only confirmed saves
appear in the shared venue/artist report and CSV.

## Dependency checkpoint after 5.8

Story 5.8 currently introduces `cash_sales.CashSale` with `connected|offline`
provenance, `(performance,idempotency_key)` uniqueness, integer ARS minor units,
`recorded_by/recorded_at`, plus one `CashAdmission` per sale position. Its
connected service locks `Performance`, checks a door assignment and current
capacity, and writes sale/admissions in one transaction. The shared report
already emits cash rows with provenance and zero inferred discount/fee.
Before implementation, re-read the committed 5.8 schema, service, report,
CSV, and door form; adapt field names and migration dependencies to that
commit. Do not share mutable files with 5.8 before it is committed.

## Data and provenance

- Keep the existing `CashSale` ledger and `CashAdmission` rows. An offline
  sale has `provenance=offline`; it never creates an online `Order`, `Ticket`,
  provider payment, QR, paper attendance mark, or stage claim. Quantity,
  amount, performance, key, and actual local sale/admission date are entered
  facts. `recorded_at` is the later server timestamp, not the sale time.
- Store an explicit local date (`occurred_on`) confirmed by the manager. It
  must match the selected performance's local date in the venue timezone.
  Do not invent a wall-clock sale or admission time. Preserve the distinction
  in the admission schema: connected rows retain actual `admitted_at` and
  `admitted_by`; offline rows use the recorded historical date and must not
  claim that the backfilling manager personally admitted the buyer. This
  likely requires nullable `CashAdmission.admitted_at/admitted_by` plus
  `admitted_on`, while `CashSale.recorded_by/recorded_at` audit the backfill.
- Persist a warning snapshot on the sale (`capacity_at_recording`,
  `occupied_before_recording`, `over_capacity_by`) so a repeated request and
  later audit show the same result even if other records change. This is a
  comparison with configured capacity and recorded occupancy at backfill,
  not a claim that software decided admission offline. Do not infer buyer
  identity, ticket price per unit, separate service fee, or discount.

## Transaction and API contract

- Add a venue-admin service in `cash_sales` and a nested route such as
  `POST/GET /api/v1/venues/{venue_id}/events/{event_id}/performances/{performance_id}/offline-cash-sales/`.
  Require active venue selection via the existing catalog/access service;
  assigned door access alone does not authorize historical backfill. The
  request contains `idempotency_key` UUID, positive `quantity`, positive
  `collected_minor`, and `occurred_on` (`YYYY-MM-DD`). No buyer fields.
- Under one PostgreSQL transaction lock `Performance`, recheck scope, and
  look up `(performance,idempotency_key)` before validating mutable
  conditions. Fingerprint includes `offline` provenance, date, quantity, and
  amount. Same key plus same payload returns the original sale and warning;
  same key plus changed payload returns a conflict. A key previously used by
  the connected command also conflicts. Unique constraints are the final
  duplicate guard.
- Compute configured capacity and recorded occupancy under the performance
  lock. Count online issued admissions/sales, cash admissions including prior
  offline backfills, and manual pending-buyer admissions without double
  counting a later issued ticket; paper attendance is a mark on an existing
  sale and is not an extra sold place. Avoid treating elapsed unpaid holds as
  historical attendance. If `occupied + quantity > capacity`, persist and
  return a structured `historical_over_capacity` warning with the overage;
  never reject the historical fact for that reason. Save one `CashSale` and
  `quantity` `CashAdmission` rows atomically. If any insert fails, neither
  sale nor admission appears in reports.
- GET lists the manager's recent offline entries for the selected function,
  including date, recorded timestamp, quantity, amount, warning, and stable
  reference. A confirmed POST returns that same shape with `201`; retries
  may return the saved result without another write. Cross-venue, wrong
  event/function, and revoked active-venue access reveal no financial data.

## Reporting and UI

- Feed offline rows through the existing shared cash ledger. Venue and artist
  views and CSV show `channel=cash`, `provenance=offline`, actual local sale
  date, later recording timestamp, amount split deterministically across
  admissions, and zero *separately recorded* discount/fee. Online orders,
  connected cash, offline cash, and paper attendance remain separate facts.
  Totals and filters must reconcile exactly; no unsaved draft enters them.
- Add a manager-only backfill page linked from the venue/performance workspace.
  It shows the selected function and local date, quantity, total cash amount,
  and clear text that these people were admitted offline by staff. Show the
  capacity warning on confirmed save without implying a new admission
  decision. Use a persistent draft with the same idempotency key across
  network failure, reload, and retry; keep entered date/quantity/amount until
  the server confirms. Only then clear the draft and show the saved reference
  and warning. A changed field after an uncertain save must require a new
  entry/key, not silently mutate the original retry.
- No delete, refund, admission reversal, or correction endpoint is included.
  Corrections and offline overcapacity procedure remain operational decisions
  for El Taller before the door rehearsal.

## Verification

- SQLite service/API tests: provenance and actual date vs `recorded_at`, one
  admission per quantity, exact cent allocation, positive amount/date
  validation, active venue authority, over-capacity saved with warning,
  idempotent repeated request and changed-payload conflict, transaction
  rollback, and no paper/online rows created.
- Shared report and CSV tests: offline rows are visible to authorized venue
  and artist readers, filtered cash totals match admission rows, actual date
  and offline provenance survive export, and failed saves never appear.
- PostgreSQL concurrency: two backfills with the same key return one sale;
  simultaneous backfills around capacity serialize and record accurate
  warning snapshots without rejecting either historical fact. Also test a
  connected sale/online reservation racing with a backfill so future online
  availability reflects the cash ledger without an online oversell.
- Web typecheck/build and a focused retry review: a dropped response retains
  form values/key and never displays success; server-confirmed retry shows the
  original sale ID. Run migration consistency and `git diff --check`.

## Open operating decisions

El Taller must define how staff document an intentional offline overage and
who may correct an erroneously entered historical sale (PRD OQ-1/OQ-6).
The application can preserve and warn about the fact without deciding it
retroactively. If overnight performances need sales dated after local
midnight, agree that date rule before implementation rather than inventing a
time or silently shifting the sale date.

## Implementation and verification — 2026-11-26

- `CashSale.occurred_on` stores the manager-confirmed local function date;
  `recorded_at` remains the server timestamp. Offline `CashAdmission` rows
  store `admitted_on` with null `admitted_at/admitted_by`, so the manager is
  audited as recorder without being represented as the door decision-maker.
- The venue-admin GET/POST API uses the active venue, a performance lock,
  idempotency fingerprint, and an atomic sale/admission write. It snapshots
  capacity, historical occupancy, and overage. Historical occupancy excludes
  unpaid holds and counts manual pending-buyer admission only once if that
  order later issues tickets.
- The shared venue/artist report and CSV retain offline provenance, actual
  date, recording timestamp, deterministic cent allocation, and zero separate
  discount/fee. Paper and pending-buyer attendance are separate zero-amount
  facts (`attendance` in JSON, `asistencia` in CSV), excluded from sale totals.
- The manager page persists an uncertain draft and retry key in local storage,
  then clears them only after a confirmed response. The overage warning is
  displayed with the saved reference.
- Verification: SQLite offline tests 5/5, PostgreSQL races 2/2, existing
  cash/report suite 27/27 (2 PG-only skips on SQLite), web typecheck/build,
  migration consistency, and `git diff --check` passed. Full-suite integration
  remains for the parent agent before committing.
