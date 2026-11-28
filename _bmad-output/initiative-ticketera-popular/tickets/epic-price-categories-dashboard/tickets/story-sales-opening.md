---
id: 4
type: story
title: Performances sell without stages, from an optional opening time
parent: epic-price-categories-dashboard
covers: [R4, R5]
after: [3]
assignee: limonrojo-nm
status: in-progress
refined: true
hitl: false
risk: high
---

# Performances sell without stages, from an optional opening time

[Issue #61](https://github.com/cultura-del-sur/ticketera-popular/issues/61)

## Description

Remove SalesStage, its API and editor, and stage references in orders through forward migrations. A performance may open for sales at an optional time entered in venue-local time. Checkout and late approval protect shared performance capacity and coupon usage.

## Verification

- Sales are available immediately without an opening time. A future opening displays «aún no está a la venta» and the time.
- No stages or presale links and copy remain in the product.
- The PostgreSQL race suite passes twice, including a one-seat contest with one winning order.
- The backend suite, web typecheck and build pass.
