---
status: complete
story: "3.2"
date: 2026-11-26
---

# Story 3.2 — Create and Limit Coupons and Invitations

## Goal

Venue administrators create event-scoped percentage or fixed-amount coupons
with a maximum number of discounted ticket uses. Pricing keeps original ticket
price, discount, service fee, and total separate; a 100% percentage coupon is
an invitation with no payment step.

## Acceptance criteria

- **Given** an administered event, **when** its administrator creates a coupon
  with terms and maximum ticket uses, **then** it applies to every performance
  of that event; administrators of other venues cannot read or change it.
- **Given** a fixed discount larger than one ticket's base price, **when** the
  server quotes it, **then** discount is capped at that ticket price and the
  non-waived service fee remains based on the original price.
- **Given** a partial percentage discount and percentage service fee, **when**
  the server quotes it, **then** fee uses the undiscounted price and each amount
  has its own row.
- **Given** a 100% percentage coupon, **when** quoted, **then** both ticket price
  and fee are zero and the quote names the invitation/no-payment path.

## Proposed files and contracts

- `backend/coupons/models.py` and migration: `Coupon(id UUID, event FK,
  code normalized uppercase, kind percent|fixed, value basis points|ARS minor
  units, max_ticket_uses, reserved_uses, redeemed_uses, is_active)`. Unique
  `(event, code)`, positive limit/value and nonnegative counters. A percentage
  value is at most 10000 basis points. The two counters permit story 3.3 to
  reserve each ticket use and story 3.4 to redeem or release it exactly once.
- `backend/coupons/services.py` and thin REST adapter: list, read, create,
  update/deactivate under `catalog.services.get_event(actor, venue_id,
  event_id, active_venue_id)`. Suggested routes:
  `GET/POST /api/v1/venues/{venue}/events/{event}/coupons/` and
  `GET/PATCH /api/v1/venues/{venue}/events/{event}/coupons/{coupon}/`.
- Extend `backend/pricing/services.py` `quote` and `validate_quote` with optional
  `coupon_code`. Resolve the coupon only within the performance's event. Return
  the existing signed quote fields plus `coupon_id`, `coupon_code`,
  `coupon_kind`, `coupon_value`, `discount_minor`, `service_fee_minor`,
  `total_minor`, and `payment_required`. Keep event fee snapshots and stage ID.
  Invalid/exhausted coupons yield a field-specific error without exposing
  unrelated event coupons.
- Workspace coupon terms display the kind, value, maximum, redeemed, reserved,
  remaining ticket uses and active state. The buyer checkout shows original
  price, discount, fee, and total from the server quote.

Use integer minor units throughout. Percentage discount per ticket rounds to
nearest minor unit, half up, then caps at the original unit price. Multiply the
per-ticket discount by quantity so each ticket consumes one use and receives
the same terms. A fixed discount likewise caps per ticket. A 100% invitation
means `kind=percent,value=10000`; a large fixed discount may make admission
price zero but does not waive the service fee. A partial coupon never reduces
the fee, including when that fee is a percentage. The quote reports
`payment_required=false` only for a true 100% invitation.

Story 3.3 must lock performance/stage and coupon together, check
`reserved_uses + redeemed_uses + quantity <= max_ticket_uses`, and snapshot
the quoted coupon and monetary terms. Story 3.4 converts reserved uses to
redeemed only when ticket issuance commits; expiry releases reserved uses.
Repeated commands must be idempotent by order, not by coupon code alone.

## Verification

- Service/API tests for active-venue and event scope, code normalization and
  uniqueness, invalid terms, edit restrictions after use, and limit per ticket.
- Pricing tests for fixed discount floor, partial percentage with original
  percentage fee, 100% invitation, multi-ticket totals, exhausted limit,
  stale quote after terms/use count changes, and no cross-event code leakage.
- Checkout integration tests in story 3.3 for simultaneous last uses and
  expiry release.

Results on 2026-11-26: all 52 backend tests passed, including six coupon tests
and the existing pricing suite. `makemigrations --check --dry-run` found no
changes, and `git diff --check` passed. The coupon tests cover venue scope,
unique normalized codes, invalid terms, fixed-discount floor, percentage-fee
calculation, 100% invitation, multi-ticket limit, stale quote, and immutable
terms after a use. The workspace coupon editor and buyer coupon input are
implemented. `npm run build` and a subsequent `npm run typecheck` passed.
Checkout reservation races belong to story 3.3; PostgreSQL and an interactive
browser were not exercised locally.

## Open questions

- PRD OQ-4 asks El Taller to confirm a multi-ticket coupon case and whether
  any future performance-specific restriction is needed. Current first-release
  rule is event scope and one use per discounted ticket, so the implementation
  and tests can proceed with that rule.
- Coordinate with story 3.1's actual quote schema and story 3.3's hold model
  before changing shared pricing files.
