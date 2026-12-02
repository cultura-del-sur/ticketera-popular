---
status: pending-mail-validation
story: "3.9"
date: 2026-11-26
---

# Story 3.9 — Deliver and Retry Ticket Notifications

## Goal and acceptance criteria

- Given an issued order, the durable worker sends the buyer a confirmation
  with one QR and readable code for each ticket and the original price,
  discount, service fee, and total. Venue and artist sale notices follow a
  launch-approved recipient rule.
- Given a delivery failure, staff can inspect state and retry the same outbox
  item. Retrying never creates another order or ticket.
- Given a buyer who missed the email, the token-scoped order page exposes
  existing tickets; staff recovery by reference requires venue authority.

## Design and affected files

- Extend `payments.NotificationOutbox` with attempts, claimed/next-attempt
  timestamps, sent timestamp, and sanitized error class. A worker command
  claims pending rows under PostgreSQL locks, builds content from immutable
  issued-order snapshots, and sends via a configured SMTP backend. A retry
  command requeues failed rows without touching checkout issuance.
- Render an HTML and plain-text buyer message. Generate each QR from the
  existing opaque ticket token, embedded as an image attachment, and show its
  human code beside it. Do not put order access tokens in outgoing logs.
- Expose authorized venue delivery status and resend actions, scoped by active
  venue. Existing buyer order status shows tickets only after issuance; add a
  safe recovery link and staff lookup if needed.
- Keep venue/artist sale notices held until the launch recipient rule is
  approved. The worker must never dispatch those held items by default.

## Verification

- Use Django's in-memory mail backend and forced delivery failures to verify
  ticket count/QR contents, price breakdown, retries, no new tickets, and
  authorization boundaries. Check concurrent worker claims on PostgreSQL.
- Run Django migration/check and relevant API tests; web typecheck/build.

## Open decisions and live gate

- El Taller has not configured SMTP or another mail provider. Real delivery
  and recipient approval cannot be evidenced yet. This implementation will
  remain pending mail-provider and recipient validation until a manual test.
- Email transport has at-least-once delivery semantics after a crash between
  send and acknowledgment; the outbox guarantees one logical notification
  per order/kind/recipient and makes retries inspectable.

## Implemented evidence

- `python manage.py deliver_notifications` continuously claims due buyer
  confirmations; `--once` drains due work and exits. PostgreSQL `SKIP LOCKED`
  and a UUID claim token prevent simultaneous workers from owning one row.
  A stale sending claim can be reclaimed after 15 minutes. Five automatic
  attempts use exponential backoff; authorized staff can requeue a failed
  buyer row. Every attempt logs only outbox/order IDs, state, attempt count,
  next time, and sanitized error class.
- `TICKETERA_MAIL_ENABLED=1` plus `EMAIL_HOST` and valid
  `DEFAULT_FROM_EMAIL` are required before any claim. Django SMTP is
  configured through environment variables. The actual host and credentials
  are absent here; no real email was sent. Venue and artist rows remain
  `held_for_policy` and cannot be retried through the buyer endpoint.
- Buyer email contains one inline PNG QR and human code per existing ticket,
  plus original price, discount, service fee, and total. The token-scoped
  order page now also renders the existing QR codes for missed-email recovery.
  Venue staff can look up a referenced order and inspect/retry delivery at
  `/api/v1/venues/{venue_id}/orders/{order_id}/delivery/` and
  `/api/v1/venues/{venue_id}/orders/{order_id}/delivery/{item_id}/retry/`.
- SQLite `payments.test_delivery` passed 5 tests with one PostgreSQL-only
  skip. PostgreSQL `payments.test_delivery` passed 5 tests including its
  concurrent-claim test; an earlier combined payments/checkout run passed 53.
  Web typecheck and production build passed. Migration check found no pending
  changes. Live SMTP and recipient-policy verification remain release gates.
