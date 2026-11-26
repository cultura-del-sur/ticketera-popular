---
status: implemented
story: "3.8"
date: 2026-11-26
---

# Story 3.8 — Check Order and Ticket Status

## Goal and acceptance criteria

- Given an order link, when the buyer opens it, show distinct approved, pending,
  failed, and paid-unfulfilled states in plain Argentine Spanish, with an
  actionable next step. Display ticket identifiers only after authoritative
  server issuance.
- Given an early browser return or a network failure, show pending or retry;
  refreshing the status page must never run a payment transition or duplicate
  fulfillment.
- Given a changed sales stage or exhausted coupon, discard the stale quote and
  total, explain the specific reason, and offer a safe path to request a new
  quote or remove the coupon.

## Design and files

- Extend `payments.services.order_status` as a read-only, token-scoped status
  view over order, payment attempt, and issued tickets. It may expire an old
  hold through the existing checkout service, but never infer approval from
  URL parameters. Expose only buyer-safe identifiers and a stable status code.
- Extend `web/app/orders/[id]/page.tsx` with a status banner and state-specific
  next steps; preserve the current server-side access-token cookie boundary.
  Add a refresh link and a route back to the performance for a new quote.
- Update the quote form to retain a server error code and show coupon/stage
  recovery controls. Clear a stale quote and total before requesting another.
  The existing signed quote validation remains the price authority.

## Verification

- Backend tests cover token scoping, distinct outcomes, and absence of ticket
  data before issuance. Web typecheck/build and a user-flow review cover
  status text, coupon recovery, and the early-return/network states.
- Check that every refresh is a read and cannot issue another ticket.

## Dependencies and open questions

- Implement after 3.6 and 3.7 settle the authoritative status and exceptional
  paid-unfulfilled model. El Taller has not yet configured Mercado Pago or
  staging, so real provider-return timing needs later manual verification.
- Buyer wording for paid-unfulfilled must avoid promising an automatic refund
  until El Taller decides its operational resolution policy.

## Implemented evidence

- The token-scoped GET now includes the event and venue IDs for a safe route
  back to the function and reports invitations as `payment.status=not_required`.
  It never uses browser return parameters as proof; tickets are serialized
  only for issued orders.
- The order page distinguishes approved, pending, failed, expired, and
  paid-unfulfilled states. A held order can resume its existing payment or
  confirm its invitation using the established token-scoped server actions.
  Refreshing the page is a GET only. Network and malformed responses display
  a retry state without claiming confirmation.
- Quote validation preserves `coupon_exhausted` and `invalid_coupon` reasons.
  Changed quotes clear the previous total; the form offers a fresh quote and
  a remove-coupon path. A paused/closed quote page links back to current
  function availability instead of showing a payable amount.
- Verification: SQLite `manage.py test pricing payments checkout` passed
  57 tests with 6 PostgreSQL-only skips. Web `npm run typecheck` and
  `npm run build` passed. Real Mercado Pago return timing remains a later
  staging check because credentials are not configured.
