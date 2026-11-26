---
status: complete
story: "2.3"
date: 2026-11-26
---

# Story 2.3 — Schedule Performance Sales Stages

## Goal

An administrator configures independent timed ticket allocations and prices
for each performance. Django server time determines the active stage and
availability, including carry-forward of unsold prior allocations.

## Acceptance criteria

- **Given** a performance, **when** its administrator saves stage opening
  times, prices, and allocations, **then** times are strictly increasing,
  allocations fit capacity, and another performance keeps its own schedule.
- **Given** an open stage with unsold allocation, **when** the next opening
  arrives, **then** remaining allocation carries forward at the new price and
  the old price is no longer offered.
- **Given** a sold-out current stage before the next opening, **when**
  availability is requested, **then** the offer is paused until that time and
  the next stage does not open early.

## Files and decisions

- `backend/catalog/`: add a sales-stage model and migration (coordinated with
  story 2.2), a service for replacing a schedule and evaluating availability,
  a thin REST adapter, route, and focused tests.
- Use integer ARS minor units for price and UTC instants for opening times.
  Schedule replacement is atomic and locks the parent performance. The service
  validates all stages before replacing any rows.
- Availability is computed from Django server time. Carry-forward means the
  active stage's available allocation equals all opened allocations minus
  quantities already claimed in those stages. Future allocations never become
  available early. Once no future stage exists, a fully claimed allocation is
  exhausted.
- Authenticated configuration uses the active venue scope and event ownership;
  unauthorized IDs must not reveal protected records.
- The public availability route returns only a performance whose event and
  performance are both public, and responds generically for a draft. Story 2.4
  will make scheduled publication effective by Django server time.
- The web editor takes opening times in the venue timezone and preserves
  entered values and field errors. Django rejects ambiguous or nonexistent
  local hours.

## Verification

- Django catalog tests for valid/invalid schedules, independent performances,
  exact opening boundary, carry-forward, sold-out pause, and venue scope.
- Django system check and migration check.

Results on 2026-11-26: 5 focused stage tests and all 18 catalog tests passed
with `UV_CACHE_DIR=/private/tmp/ticketera-uv-cache TICKETERA_TEST_SQLITE=1
DJANGO_DEBUG=1`; `makemigrations --check --dry-run` found no changes and
`git diff --check` passed. The focused tests exercise the exact opening time,
rollover, pause, schedule validation, atomic preservation of an earlier valid
schedule, venue scope, local timezone conversion, and draft visibility. The
full `access` and `catalog` suite passed 28 tests. `npm run build` passed for
the web editor. PostgreSQL and an interactive browser were not exercised.

## Open questions

- Story 2.2 supplies `Performance(event, starts_at, capacity,
  base_price_minor)` and the nested route. Stage configuration uses
  `GET/PUT .../performances/{id}/sales-stages/`.
- Story 3.3 will own the atomic update of claimed allocation when holding or
  releasing an order. The field or query contract must be agreed before coding.
- Story 2.5 will use the same availability service in venue and event pages.
