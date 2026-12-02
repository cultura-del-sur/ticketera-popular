---
status: pending-provider-validation
story: "3.5"
date: 2026-11-26
---

# Story 3.5 — Start Payment to the Venue Account

## Goal

A venue administrator sees a safe payment-destination readiness state. Only a
verified venue account can start paid checkout. A live reserved order creates
one Mercado Pago Checkout Pro payment attempt for its sale-time ARS total and
returns a provider redirect. Browser return never confirms payment or issues
tickets.

## Acceptance criteria

- **Given** provisioned Mercado Pago credentials, **when** the venue
  administrator checks setup, **then** the workspace reports whether the
  expected venue seller account was verified, without returning secrets, and
  paid checkout remains disabled until ready.
- **Given** a live paid hold and ready destination, **when** the buyer starts
  payment, **then** Django creates a Checkout Pro order using that venue's
  credential, stores a payment attempt with local order reference and locked
  amount, and returns `checkout_url` without issuing tickets.
- **Given** a browser return, **when** the buyer opens the order page, **then**
  query parameters are treated as navigation only; the page shows the current
  server-known pending/other state and no ticket is issued from the return.

## Files and design decisions

- `backend/payments/`: `PaymentDestination` keyed by venue and environment,
  with expected seller user ID, credential reference, verification timestamp
  and credential fingerprint; `PaymentAttempt` keyed by local order with
  provider idempotency UUID, provider order ID, sale-time amount, redirect URL,
  and creation state. No access token is stored in source or returned by API.
- `backend/payments/provider.py`: replaceable provider interface and a real
  Mercado Pago Orders API adapter. Tests inject a fake. The adapter sends the
  venue's private Access Token from a deployment secret reference, never from
  Next.js. It sends `POST /v1/orders`, `type=online`, `processing_mode=manual`,
  ARS `total_amount` formatted from integer centavos without floats,
  `external_reference=<local order UUID>`, buyer email, one item whose amount
  equals the total, a stable provider `X-Idempotency-Key`, and return URLs.
  The response must provide provider order ID and `checkout_url`.
- Django services own destination verification, readiness, and attempt
  creation. A platform operator provisions the credential reference and
  expected seller ID; an authorized venue administrator checks or verifies
  readiness. Readiness requires environment match, secret present, seller ID
  match, and verification for the current credential fingerprint.
- The payment service checks `Order.status=held`, `expires_at>now`,
  `payment_required=True`, and `total_minor>0` before provider creation and
  before returning a redirect. A failed or uncertain provider call keeps the
  same attempt/idempotency key so retry cannot make a second provider order.
  No ticket is created here; 3.6 owns authoritative reconciliation.
- `web/`: setup status for authorized venue admins, payment start for buyers,
  and return page that reads current server state. Browser return parameters
  never call an approval transition.

The official [Checkout Pro Orders overview](https://www.mercadopago.com.ar/developers/en/reference/online-payments/checkout-pro-orders/overview)
calls the Orders API the current recommended path. Its
[create-order guide](https://www.mercadopago.com.ar/developers/en/docs/checkout-pro-orders/create-order?scope=prod)
requires a unique `X-Idempotency-Key` and returns a `checkout_url`; the
[API reference](https://www.mercadopago.com.ar/developers/en/reference/online-payments/checkout-pro/create-order/post)
requires `total_amount` to match the items. The
[credential guide](https://www.mercadopago.com.ar/developers/en/docs/checkout-pro-orders/resources/credentials)
separates test and production tokens and says the Access Token is private.
The [back-URL guide](https://www.mercadopago.com.ar/developers/en/docs/checkout-pro-orders/web-integration/configure-back-urls?scope=prod)
shows that browser return status parameters may be present; they are not
authoritative payment proof in this design.

## Verification

- Service and API tests with a fake provider: absent/wrong venue credentials
  are not ready, destination reads never expose tokens, provider payload uses
  the venue account and exact centavos, repeated start reuses one attempt,
  provider timeout is safely retryable, expired/invitation orders are rejected,
  and browser return cannot issue a ticket.
- Django check and migration check; web typecheck/build after UI integration.
- Real staging verification with El Taller's test seller account and a returned
  Checkout Pro URL is required before the destination can be marked ready for
  an actual payment flow.

## Open questions and current state

The user reports that El Taller's account, credentials, and staging are not yet
configured. Therefore real provider verification and end-to-end payment cannot
be evidenced now. Fail closed with `not_ready`; do not create a fake redirect
for buyers. Before production payments, the architecture also requires a
documented paid-unfulfilled resolution, refund/chargeback accounting,
notification recipients, and buyer-data retention decision. The exact provider
API path should be tested with El Taller's account before enabling live
checkout, despite the Orders API being the current recommended path.

## Implementation and verification results

- Added `payments` models, migration, domain services, provider adapter,
  protected destination routes, buyer payment-start route, and token-scoped
  order-status route. A payment attempt never creates a ticket.
- Paid reservation now checks destination readiness before claiming stage or
  coupon capacity; a free invitation is unaffected. Credential changes revoke
  readiness and attempts keep the fingerprint used at creation.
- The adapter rejects a checkout URL unless it uses HTTPS and a trusted Mercado
  Pago host. Uncertain provider outcomes retry with the same provider
  idempotency key. A hold expiring during the provider call stores the provider
  reference but returns no redirect.
- SQLite backend suite: 76 passed, 3 PostgreSQL-only tests skipped. PostgreSQL
  `payments checkout` suite: 24 passed, including row-lock race tests from
  earlier stories. Django check and migration check passed. Next.js typecheck
  and production build passed.
- Added the venue payment-status page, buyer payment action, and token-scoped
  order page. The page displays a server-known state and ignores browser
  return parameters.
- No El Taller credential or staging provider call was available. Destination
  status remains `not_configured` in an unprovisioned installation, so live
  payment is disabled and the real adapter remains unverified with that account.
