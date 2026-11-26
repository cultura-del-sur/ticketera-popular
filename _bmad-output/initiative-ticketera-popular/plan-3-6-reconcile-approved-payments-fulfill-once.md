---
status: pending-provider-validation
story: "3.6"
date: 2026-11-26
---

# Story 3.6 — Reconcile Approved Payments and Fulfill Once

## Goal

A signed Mercado Pago Orders webhook or an authorized staff refresh triggers
one reconciliation path. It fetches the provider order with the venue's
credentials, records its authoritative outcome, and issues paid tickets exactly
once only after confirmed accreditation. Ticket issuance and notification
outbox entries commit together.

## Acceptance criteria

- **Given** a webhook or staff refresh, **when** its origin/authority is checked
  and provider state is fetched, **then** pending, failed, or approved outcome
  is recorded idempotently. Pending and failed attempts issue no valid ticket.
- **Given** confirmed approval within a valid hold, **when** reconciliation
  runs, **then** the existing issuance path creates one ticket per admission at
  the stored sale-time terms. Repeated signals create no extra order, ticket,
  or coupon use.
- **Given** issuance succeeds, **when** the transaction commits, **then** buyer
  confirmation and authorized sale-notification outbox entries commit with the
  tickets. Provider deductions stay separate from original price and fee.

## Provider and service contract

Story 3.5 supplies `payments.PaymentDestination` per venue/environment,
`payments.PaymentAttempt` one-to-one with the held `Order`, and a Checkout Pro
Orders adapter. Extend the adapter with `get_order(provider_order_id, token)`.
The same `reconcile_attempt(attempt_id, source)` command serves webhook and
staff refresh. Resolve the attempt and venue credential, fetch provider state
outside the database lock, validate returned provider order ID, external
reference, venue seller identity, ARS currency, and exact sale-time amount,
then enter one transaction. Lock Performance, Order, PaymentAttempt, and Coupon
in the established order. Recheck local state and persist the provider status.

Map `processed/accredited` to approved; `created`, `processing`, or
`action_required` remain pending; `failed` or `canceled` are failed. A refunded
or partially refunded order must not be silently treated as a fresh approval;
story 3.7 records adjustment and validity policy. The official
[Checkout Pro Orders status reference](https://www.mercadopago.com.ar/developers/es/docs/checkout-pro-orders/payment-management/status/order-status?scope=prod)
distinguishes these states. Use the returned resource as authority, never the
browser return or the webhook body as payment proof.

The webhook route validates Mercado Pago's `x-signature` with the secret for
the matched venue application, `x-request-id`, and the query `data.id` before
fetching or writing. It accepts only the configured Orders topic and matches
the provider order ID to a known attempt. Invalid signatures yield 401;
unavailable provider fetches yield a retryable error. The official
[webhook documentation](https://www.mercadopago.com.ar/developers/es/docs/checkout-pro-orders/notifications?scope=prod)
documents those inputs and retries. Staff refresh is a protected POST scoped
to the active venue; it calls the same reconciliation service. A webhook's
acknowledgement is not itself an approval signal.

## Data and transaction design

- Add provider `status`, `status_detail`, confirmed amount, provider payment
  reference, checked timestamp, and processor deduction fields to
  `PaymentAttempt` or a linked immutable observation table. Never rewrite
  `Order.original_price_minor`, discount, service fee, or total from provider
  deductions. Keep provider fee/deduction separate and auditable.
- Extend `checkout.issuance.issue_tickets_locked` from story 3.4 only through
  its authorized internal call. Reconcile first verifies approval and a live
  hold; it then invokes that path under the same transaction. An expired hold
  is left for story 3.7's late-approval reacquisition, with no valid ticket.
- Add a durable notification outbox with unique `(order, kind, recipient)`
  keys. Insert buyer confirmation and sale-notification rows in the issuance
  transaction; retries find existing rows. The worker in story 3.9 sends them
  without creating tickets. Recipient policy for artist/venue sale notices
  must be fixed before real dispatch; candidate sources are the event's artist
  notification email and active venue administrators, with sale summaries that
  exclude unnecessary buyer details.
- Preserve a monotonic approved fact: later provider responses or adjustments
  do not erase issued tickets. Story 3.7 will represent refunds, chargebacks,
  late approvals, and any validity change explicitly.

## Proposed files and routes

- `backend/payments/provider.py`, reconciliation service, webhook/staff REST
  adapters, models/migration, and tests.
- `backend/checkout/issuance.py` adds outbox insertion to the shared issuance
  transaction so free invitations also receive buyer confirmation records.
- Public webhook `POST /api/v1/public/payments/mercadopago/webhook/` and protected
  staff refresh `POST /api/v1/venues/{venue_id}/orders/{order_id}/reconcile/`.
  Exact URLs follow story 3.5's route layout.

## Verification

- Signature valid/invalid, wrong topic/resource ID, provider timeout, and
  account/reference/amount mismatch do not issue tickets.
- Pending/failed/approved state mapping; approved within hold issues exact
  ticket count and moves coupon uses once. Webhook redelivery and staff refresh
  return the same order/ticket/outbox IDs. Run PostgreSQL concurrency tests for
  overlapping signals and expiry.
- Force an outbox insertion failure and verify issuance, counters, and attempt
  approval transition roll back together. Confirm provider fee is stored away
  from original sale fields.

## Open questions and dependencies

- The story 3.5 adapter and route contract are integrated. The public webhook
  uses the existing `public/` URL include; Orders uses `type=order` and
  `data.id`. Its HMAC timestamp is accepted within ten minutes.
- El Taller must settle sale-notification recipients and live payment account
  verification before live dispatch (PRD OQ-5). Implement a safe explicit
  recipient policy or leave sale notifications queued for review, never send
  buyer details to an unverified recipient.
- Story 3.7 owns late paid-unfulfilled outcomes and refund/chargeback policy;
  this story must preserve the necessary provider facts without inventing a
  resolution.

## Implemented evidence and remaining live gate

- `GET /v1/orders/{id}` fields and `processed/accredited` mapping were checked
  against the official Checkout Pro Orders API and status reference. The
  provider's `marketplace_fee` is stored separately; it is not treated as a
  processor deduction. Other deductions remain null until independently known.
- PostgreSQL: `POSTGRES_PASSWORD=ticketera-local DJANGO_DEBUG=1 .venv/bin/python
  manage.py test payments checkout` passed (39 tests), including two simultaneous
  reconciliation calls on separate connections that verified one ticket set,
  one coupon redemption, and one outbox set. SQLite app suite passed
  (89 tests, 3 PostgreSQL-only skips) before the final replay/coupon additions.
- Real Mercado Pago credentials, webhook secret, and production callback delivery
  are not configured, so live provider behavior remains an integration gate.
