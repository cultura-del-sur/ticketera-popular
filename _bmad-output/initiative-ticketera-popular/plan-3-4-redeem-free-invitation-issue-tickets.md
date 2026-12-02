---
status: complete
story: "3.4"
date: 2026-11-26
---

# Story 3.4 — Redeem a Free Invitation and Issue Tickets

## Goal

A buyer holding a reserved 100% invitation confirms it without a payment
attempt. The system atomically moves one reserved coupon use per admission to
redeemed, creates exactly one valid ticket per admission, and returns the same
tickets on retries.

## Acceptance criteria

- **Given** a valid 100% coupon and held order, **when** the buyer confirms,
  **then** the order issues one ticket per quantity, moves that many coupon uses
  from reserved to redeemed, and creates no payment attempt.
- **Given** a retry or concurrent limit pressure, **when** the command runs,
  **then** at most one ticket set exists for the order and failed commands leave
  neither valid tickets nor consumed coupon uses.
- **Given** each ticket, **when** identifiers are generated, **then** its human
  code is random, globally unique, eight uppercase unambiguous characters;
  its separate opaque QR token is random and unique, with database constraints
  and retry on collision. Neither contains buyer data.

## Proposed files and contracts

- Extend `checkout.Order.Status` with `issued`, add `issued_at`, and create
  `Ticket(id UUID, order FK, position, human_code, qr_token, status='valid',
  issued_at)` plus migration. Unique constraints cover `human_code`, `qr_token`,
  and `(order, position)` globally. Code alphabet excludes `I`, `L`, `O`, `0`,
  and `1`; QR token uses `secrets.token_urlsafe(32)`.
- `checkout/issuance.py` owns an internal `issue_tickets_locked(order, now)`
  path usable by invitation confirmation now and authoritative paid
  reconciliation in story 3.6. It requires a locked order inside a transaction,
  checks status and expiry, creates all tickets, and then commits the order and
  coupon-counter transition together. A repeated issued order returns its
  existing tickets. Each identifier insert retries collisions inside a database
  savepoint; exhausting attempts raises and rolls the entire issuance back.
- `confirm_invitation(order_id, access_token)` is the only public entry point.
  It verifies the order's opaque access token, 100% percentage coupon snapshot,
  `payment_required=false`, zero total and fee, a live hold, and matching
  reserved coupon uses. Lock order: Performance, Order, then Coupon, consistent
  with story 3.3 expiry. No Mercado Pago adapter is called.
- Suggested endpoint:
  `POST /api/v1/public/orders/{order_id}/confirm-invitation/` with body
  `{access_token}`. Return order status and the existing or newly issued
  `[{id,human_code,qr_token,status}]` to the token holder. Unknown ID and bad
  token have the same nonrevealing error; expired hold has explicit outcome.

The buyer confirmation notification outbox must be integrated with this shared
issuance transaction before delivery is introduced; story 3.6/3.9 will add the
worker and notification policy. Ticket issuance itself remains one service so
paid and free paths cannot diverge.

## Verification

- Confirm quantity 1 and 3, check coupon counters and no payment attempt.
- Retry sequentially and concurrently for one order; verify one ticket per
  position and one coupon transition. An expired or non-invitation order issues
  nothing and consumes no coupon use.
- Force a human-code collision and a QR-token collision, verify retry creates
  new unique identifiers. Force exhaustion of collision retries and verify
  transaction rollback leaves zero tickets and original counters.
- Verify uppercase alphabet/length, global uniqueness across orders/events,
  QR token independent of buyer name/email, and token-scoped response.

Results on 2026-11-26: the full backend suite passed **67 tests on PostgreSQL**;
the 3 PostgreSQL race tests passed against the local healthy PostgreSQL 18
container, including two
simultaneous confirmations of the same invitation. `makemigrations --check
--dry-run` found no changes and `git diff --check` passed. Focused tests force
human-code and QR-token collisions, verify retries, and force retry exhaustion
to confirm that the outer transaction rolls back every ticket and coupon
transition. `npm run build` and a subsequent `npm run typecheck` passed. The
buyer-facing screen confirms a free invitation and shows one selectable code
per issued ticket; QR rendering and email delivery are part of story 3.9.

## Open questions

- Notification recipient and delivery policy remain open (PRD OQ-5); this
  story must keep the shared issuance boundary ready for atomic outbox writes.
