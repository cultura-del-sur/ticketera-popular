---
status: pending-operational-policy
story: "3.7"
date: 2026-11-26
---

# Story 3.7 — Resolve a Late Payment Approval Safely

## Goal

An approved payment arriving after its 15-minute hold expired never creates an
oversold ticket. Reconciliation either reacquires current capacity, stage
allocation, and coupon uses atomically at the order's original sale-time
amounts, or records a paid-unfulfilled exception for authorized staff.
Provider adjustments remain distinct from the original sale and do not
silently alter ticket validity.

## Acceptance criteria

- **Given** approval after hold expiry, **when** reconciliation processes it,
  **then** it locks and checks current capacity, applicable open stage, and
  coupon uses together; it issues tickets at the order's snapshotted price,
  discount, and fee only if all are available.
- **Given** reacquisition cannot succeed, **when** approval is recorded,
  **then** the order is paid-unfulfilled, no valid ticket exists, and an
  authorized venue administrator sees an unresolved exception.
- **Given** later refund, cancellation, chargeback, or processor deduction,
  **when** a verified provider outcome is imported, **then** the adjustment is
  retained separately from original sale amounts and payment outcome; ticket
  validity stays explicit and unchanged without a documented authorized
  operation.

## Proposed service and data design

Extend story 3.6's reconciliation service for approved expired orders. Under
its established lock order, assess the current stage by Django server time;
do not reopen a future stage early. Lock Performance, all stage rows, and
Coupon before increasing counters. Verify both physical online capacity and
available current-stage allocation for the order quantity, and
`coupon.reserved_uses + coupon.redeemed_uses + quantity <= max_ticket_uses`
when a coupon was snapshotted. A deactivated or unavailable coupon cannot be
silently ignored. On success, claim the currently applicable stage and coupon
uses, then call the internal shared issuance path in the same transaction.
Retain `stage_id_snapshot` and all original amounts; a separate allocation
stage reference may change to the reacquired stage. Record
`late_reacquired_at` without overwriting the original expiry/release time.

If a business condition prevents reacquisition, persist an idempotent
`paid_unfulfilled` order state and a unique unresolved payment exception with
reason such as `capacity_unavailable`, `stage_unavailable`,
`coupon_unavailable`, or `sales_closed`. The approved provider fact remains
recorded. Do not issue a ticket or consume any newly claimed allocation.
The staff read service checks active venue membership and returns this
exception without exposing unrelated buyers. Repeated webhooks or refreshes
must return the same exception; they must not reattempt fulfillment
automatically after an operator has begun resolution.

Add append-only provider-adjustment facts keyed by provider resource/event ID:
kind (`refund`, `cancellation`, `chargeback`, `processor_deduction`), amount
and currency when the provider supplies them, observed time, and source.
Store provider deductions away from `Order.original_price_minor`, discount,
fee, and total. A refund or chargeback does not alter `Ticket.status` through
this import path. The official
[Checkout Pro Orders status reference](https://www.mercadopago.com.ar/developers/es/docs/checkout-pro-orders/payment-management/status/order-status?scope=prod)
distinguishes accredited, partially refunded, refunded, and canceled outcomes;
the provider adapter must preserve those distinctions. Adjustment records
must not infer a monetary value that the provider did not supply.

## Proposed files and routes

- `backend/payments/reconciliation.py` and provider observation/adjustment
  models/migration, building on the final 3.5/3.6 schemas.
- `backend/checkout/issuance.py`: a controlled internal late-reacquisition
  entry to the existing issuance path. Public invitation confirmation must
  never gain that privilege.
- Protected staff read such as
  `GET /api/v1/venues/{venue_id}/payment-exceptions/`, with optional order
  filter. No refund or validity-change command is exposed yet.

## Verification

- PostgreSQL races: two late approvals for final capacity or coupon use,
  and late approval versus a new reservation. At most one gets tickets.
- Expired hold with open capacity and next stage issues at original amount,
  retaining original stage ID/price while claiming the new stage's allocation.
  Closed, paused, exhausted, or coupon-limited cases become one
  paid-unfulfilled exception without new tickets or claims.
- Repeated webhook/refresh leaves one exception or one ticket set.
- Refund, cancellation, chargeback, and deduction imports preserve original
  amounts and ticket status; duplicate provider events do not add duplicate
  adjustments. Cross-venue staff reads are denied.

## Operational decisions still required

Core safe handling can be implemented without El Taller's refund policy:
record paid-unfulfilled, prohibit oversell, show an unresolved staff case, and
retain immutable provider adjustments. Before real payments, El Taller and
architecture must decide who contacts the buyer, time target and wording,
whether to refund or offer another performance, who may execute and approve a
refund, how processor fees/chargebacks appear in settlement exports, and when
an already issued ticket may be invalidated. No automatic refund, ticket
revocation, or resolution command should be added before those decisions.

Story 3.6's final attempt/outbox schema and reconciliation lock order are
prerequisites to implementation. Story 3.8 can present the safe buyer-facing
paid-unfulfilled status, with final resolution wording tied to the operating
policy.

## Implemented evidence

- Expired holds are released under the performance lock before late
  reacquisition. The current published sale, physical capacity, open stage,
  and active coupon are checked under the same transaction. The new allocation
  stage is stored in `Order.stage`; `stage_id_snapshot`, expiry, release time,
  and original sale amounts remain intact.
- Failed reacquisition creates one `paid_unfulfilled` order and one unresolved
  `PaymentException`. Repeated reconciliation leaves that case unchanged,
  even when capacity later frees. The active venue administrator can read it
  through `GET /api/v1/venues/{venue_id}/payment-exceptions/`.
- Provider refunds, chargebacks, and cancellations are retained as unique
  `ProviderAdjustment` facts. A refund state with no resource ID creates a
  stable order-state observation with null amount. No adjustment changes an
  issued ticket's validity. The Orders GET API does not provide a trustworthy
  processor deduction amount, so `processor_deduction_minor` remains null
  until a verified settlement-report source is configured.
- PostgreSQL: `POSTGRES_PASSWORD=ticketera-local DJANGO_DEBUG=1 .venv/bin/python
  manage.py test payments checkout` passed 47/47, including two late approvals
  racing for one seat and a late approval racing a new reservation. Migration
  consistency check reported no pending changes.
