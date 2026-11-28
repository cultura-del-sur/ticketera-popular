---
id: 3
type: story
title: All amounts are ARS Decimal end to end
parent: epic-price-categories-dashboard
covers: [R3]
after: [1]
assignee: limonrojo-nm
status: in-progress
refined: true
hitl: false
risk: high
---

# All amounts are ARS Decimal end to end

[Issue #62](https://github.com/cultura-del-sur/ticketera-popular/issues/62)

## Description

Convert stored monetary amounts to ARS Decimal(12,2) and migrate existing minor units by dividing by 100. Use consistent ROUND_HALF_UP rounding, two-place decimal API strings, and Argentine formatting in web and mobile.

## Verification

- The API returns "10000.00" and the web displays «$ 10.000» for a 10,000 ARS ticket.
- Demo report and CSV totals match before and after migration.
- A Mercado Pago sandbox preference for an order with a 33% coupon matches the stored total to the cent.
- The backend suite, PostgreSQL race suite, web typecheck and build pass.
