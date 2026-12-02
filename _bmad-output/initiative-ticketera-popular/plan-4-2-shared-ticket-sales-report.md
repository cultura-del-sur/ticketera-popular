---
status: complete
story: "4.2"
date: 2026-11-26
---

# Story 4.2 — Shared ticket-level sales report

## Goal and acceptance

- Given issued paid and invitation tickets, when a venue administrator or
  assigned artist opens an event or performance report, then both see the same
  ticket ledger, sale date, channel, original base, discount, service fee,
  total, payment outcome, and event/performance totals.
- Given filters for performance and channel, when an artist applies them, then
  only authorized rows change; the complete event totals remain available.
- Given an empty, stale, adjusted, or failed report, when it renders, then it
  displays an explicit state and a dated snapshot or retry instruction.

## Design and affected files

- `backend/artist_access/reporting.py`: one read-only domain service. Resolve
  venue-admin or event-artist authority first. Query issued `Ticket` rows and
  their immutable `Order` sale-time snapshots; include payment observations
  separately. Split each order's integer minor-unit totals deterministically
  across its tickets, preserving exact sums. Filter only after computing event
  totals. Never expose QR or access tokens.
- `backend/artist_access/report_rest.py`, `urls.py`: admin and artist GET routes
  using the same report service and serialization. Query `performance_id` and
  `channel` (`online` or `invitation`).
- `web/app/workspace/artist/events/[eventId]/sales/` and
  `web/app/workspace/venues/[id]/events/[eventId]/sales/`: common report UI with
  filters, totals, ticket rows, dated freshness and error states; link from
  the respective event pages.
- No new tables. Cash sales and financial adjustments have no persisted
  domain model at story start. Story 3.7 subsequently added
  `ProviderAdjustment` and `PaymentException`; the report reads those facts
  separately from ticket totals. Cash sales remain unavailable. Original
  sale-time amounts remain separate from mutable payment observations.

## Verification

- SQLite tests: shared artist/admin facts, authorization and revocation,
  integer-cent allocation and totals, filters that preserve event totals,
  invitation and online outcome, later price edits, empty and stale state.
- Django check, web typecheck/build, review against AC and `git diff --check`.

## Open operational question

Cash-sale capture and the accounting treatment of refunds/chargebacks remain
pending El Taller policy (PRD OQ-5). Report shows provider adjustments without
changing original sale values or calculating an unsupported net payout.

## Result and review

- Added shared admin/artist GET report routes, a single read-only domain
  service, exact minor-unit allocation per ticket, event and performance
  totals, performance/channel filters, and buyer fields already collected.
- Added artist and venue report pages with a common UI. Empty, stale, denied,
  unavailable, adjustment, and paid-unfulfilled states are explicit; the
  report carries its generated timestamp and venue timezone.
- `ProviderAdjustment` records and `PaymentException` cases from committed
  story 3.7 are displayed separately. Paid-unfulfilled orders have no issued
  ticket and are excluded from sold-ticket totals. The unverified Mercado Pago
  marketplace fee is not presented as a processor deduction.
- Verification: `TICKETERA_TEST_SQLITE=1 uv run python manage.py test
  artist_access --noinput` passed 12 tests; `npm run build` passed (including
  TypeScript); `git diff --check` passed. No PostgreSQL tests were run while
  payment reconciliation tests used that database.
- Review: both roles use the same reporting function after authorization;
  revocation denies the next request; unknown and unrelated event denial
  matches; filters do not alter event/performance totals; QR and access tokens
  are absent. Inconsistent ticket counts return a retryable error rather than
  inaccurate totals.
