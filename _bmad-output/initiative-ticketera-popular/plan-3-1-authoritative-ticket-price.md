---
status: complete
story: "3.1"
date: 2026-11-26
---

# Story 3.1 — Review an Authoritative Ticket Price

## Goal

Buyers request a server-calculated ARS quote for one public performance and
quantity. The quote lists original ticket amount, zero discount, service fee,
and total in integer centavos. Checkout can revalidate the signed quote before
creating a reservation; a changed or closed offer requires new review.

## Acceptance criteria

- **Given** an available stage and valid per-order quantity, **when** a buyer
  requests a quote, **then** Django returns original unit price, quantity,
  original subtotal, zero discount, fee, and total in ARS; fixed and percentage
  per-ticket fees use integer minor units.
- **Given** a quote, **when** quantity changes, **then** the checkout view
  requests a new server quote and announces the changed total without moving
  focus on phone or desktop.
- **Given** a changed stage, closed sale, or insufficient remaining quantity,
  **when** checkout validates an older quote, **then** it receives `quote_changed`
  and must request and display a new quote before payment.

## Files and decisions

- New `backend/pricing/` app with quote calculation service, thin REST adapter,
  routes, and tests. There is no new business table in this story.
- `backend/config/settings.py` and `urls.py` register the app and routes.
- `backend/catalog/publication_rest.py` exposes the event per-order maximum in
  public event detail for the quantity control.
- `web/`: public checkout price-breakdown UI owned by the web implementation.

API: `POST /api/v1/public/performances/{id}/quote/` with `{quantity}` returns
`currency`, `performance_id`, `stage_id`, `quantity`,
`unit_original_price_minor`, `original_price_minor`, `discount_minor`,
`service_fee_minor`, `total_minor`, `fee_kind`, `fee_value`, and a signed
`quote_token`. `POST .../quote/validate/` accepts `{quote_token}` and returns
`{valid:true,quote}` if the public offer, stage, fee, and quantity are still
valid. A changed quote is HTTP 409 with a machine code; an unpublished or
unknown offer is HTTP 404 on initial quote. Quote tokens expire after 15
minutes and confer no capacity hold. Story 3.3 must call validation inside its
locked reservation transaction and still check availability under the lock.

The event's fixed fee is centavos per ticket. A percentage fee is stored in
basis points and rounded half up per ticket using integer arithmetic, then
multiplied by quantity. The fee uses the undiscounted stage price. Coupons are
introduced in story 3.2. All quote responses are `no-store`.

## Verification

- `cd backend && TICKETERA_TEST_SQLITE=1 DJANGO_DEBUG=1 .venv/bin/python manage.py test pricing`
- `cd backend && TICKETERA_TEST_SQLITE=1 DJANGO_DEBUG=1 .venv/bin/python manage.py test access catalog pricing`
- `cd backend && TICKETERA_TEST_SQLITE=1 DJANGO_DEBUG=1 .venv/bin/python manage.py check`
- Web typecheck/build after UI integration.

## Open questions and deviations

The quote is intentionally advisory until story 3.3 atomically reserves a
hold. It does not promise inventory. The 15-minute token lifetime matches the
later reservation hold but does not itself reserve capacity.

## Results

Pricing tests: 8 passed. Full backend suite: 46 passed. Django check passed;
no model changes remain to migrate. `npm run build` and a subsequent
`npm run typecheck` passed for the price breakdown. A browser and PostgreSQL
were not exercised locally. Story 3.3 will add the actual reservation action.
