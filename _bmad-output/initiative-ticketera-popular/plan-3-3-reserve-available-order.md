---
status: complete
story: "3.3"
date: 2026-11-26
---

# Story 3.3 — Reserve an Available Order

## Goal

A buyer turns a current signed quote into one 15-minute order hold. A single
PostgreSQL transaction serializes performance capacity, current sales-stage
allocation, and coupon uses. It stores sale-time terms before any payment.

## Acceptance criteria

- **Given** an available stage, capacity, valid quantity and optional coupon,
  **when** checkout begins, **then** one transaction locks the relevant rows,
  reserves stage and coupon capacity, and creates an order that snapshots the
  stage, base price, discount, fee, and total.
- **Given** simultaneous requests for the last tickets or coupon uses, **when**
  reservations race, **then** only available capacity is held and rejected
  buyers receive a specific quantity or coupon error without oversell.
- **Given** an over-limit quantity, **when** reservation is requested, **then**
  the event's per-order maximum is named; later separate orders remain possible.
- **Given** an unpaid hold aged 15 minutes, **when** expiry runs or availability
  is requested, **then** its stage claim and coupon reservation release exactly
  once, and the expired order cannot be paid on that hold.

## Files and design decisions

- New checkout domain model and service in `backend/checkout/`: `Order` with
  UUID ID, unique idempotency key, opaque status access token, buyer contact,
  Performance/Stage/Coupon FKs, `held`/`expired` status, timestamps, and
  immutable pricing/coupon snapshots. Add migration, thin public REST adapter,
  and tests.
- Integrate `backend/pricing/services.py` quote validation and 3.2 Coupon
  fields, and trigger expiry from public availability/quote reads. Preserve
  no-store responses and hide protected buyer data behind the access token.
- The web checkout collects minimum buyer contact, submits one client-generated
  idempotency key, retains entered values on failure, and renders the held
  amount and expiry. Web integration is coordinated separately.

The reservation lock order is Event, Performance, all Performance stages, then
Coupon. The event lock serializes concurrent reservations against one coupon
across distinct performances; the performance lock serializes capacity and
stage changes. Expiry locks Performance, then expired Orders, Stage, and Coupon.
Revalidate signed quote and current availability while locked. Coupon
remaining uses must count `reserved_uses + redeemed_uses`; increment reserved
on hold, decrement it only when a held order transitions to expired, and move
reserved to redeemed only during later issuance. `SalesStage.claimed_quantity`
increments on the active stage and decrements on expiry; rollover at the next
opening remains available at the new price. A repeated idempotency key returns
the same order, including after an uncertain network response, and never
reserves twice.

API proposal: `POST /api/v1/public/performances/{id}/orders/` with
`{quote_token,buyer_name,buyer_email,idempotency_key}`. Return order reference,
opaque access token, status, expiry, and the locked price breakdown. Errors
remain `{code,message,fields?}` with specific quantity/coupon/quote codes.

## Verification

- Django service and HTTP tests for snapshots, per-order limit, stage rollover,
  coupon quota, repeat idempotency, expiry, and revoked/hidden offers.
- PostgreSQL `TransactionTestCase` or equivalent concurrent connections for
  last-ticket and last-coupon races. SQLite's `select_for_update` is inert and
  cannot establish this acceptance criterion.
- Django checks and migrations; web typecheck/build after integration.

## Results and limits

The PostgreSQL 18.6 container was started locally. The full `access catalog
pricing coupons checkout` suite passed **61 tests**, including two
`TransactionTestCase` races using separate PostgreSQL connections for the last
ticket and last coupon use. `npm run typecheck` and `npm run build` passed for
the reservation form. The reserve API returns an opaque order access token;
Next.js stores it in an HttpOnly cookie and shows the saved hold and expiry.
Idempotent retries return the same held or expired order without another claim.

Story 3.4 will add invitation fulfillment and story 3.5 will add payment;
neither action is exposed for an expired hold. The first browser exercise of
the end-to-end flow is still pending.
