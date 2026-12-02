---
status: complete
story: "2.2"
date: 2026-11-26
---

# Story 2.2 — Configure Independent Performances

## Goal

An administrator of the active venue sets the event's optional default ticket
price and per-order limit, and creates performances with independent local
date/time, capacity, and explicit base price. Each new performance is a private
draft even when its event is public.

## Acceptance criteria

- **Given** an event with an optional default price, **when** an administrator
  creates a performance without a price, **then** the default is copied into its
  stored price; later default changes leave existing prices unchanged.
- **Given** a published event, **when** an administrator adds a performance,
  **then** it starts as a separately configurable draft, and the editor states
  the venue timezone with the local time.
- **Given** one ticket type and an event per-order limit, **when** capacity or
  limit is invalid or the paid base price is not positive, **then** the affected
  field is identified, no invalid configuration is saved, and form input stays
  available for correction.

## Files and decisions

- `backend/catalog/models.py` and migration `0002`: event default price and
  per-order maximum, and `Performance` with UUID, event FK, UTC instant,
  capacity, explicit price, and draft status.
- `backend/catalog/services.py`: validate event settings against any existing
  performance capacity.
- `backend/catalog/performances.py`, `performances_rest.py`, `urls.py`,
  `test_performances.py`: venue-scoped service, thin API, and tests.
- `web/`: editor and performance list/detail owned by the web implementation.

API: `GET/POST /api/v1/venues/{venueId}/events/{eventId}/performances/` and
`GET/PATCH .../performances/{performanceId}/`. Input `starts_at_local` has
`YYYY-MM-DDTHH:mm` format and is interpreted by Django in the venue timezone;
ambiguous or nonexistent DST times are rejected. Response includes UTC
`starts_at`, local `starts_at_local`, and `venue_timezone`. The base price is in
ARS minor units. An omitted price on creation copies the event default; without
a default it is a field error. A per-order maximum cannot exceed the capacity
of any existing performance. A new performance's publication status is `draft`;
story 2.4 adds transitions. Service scope requires the selected active venue.

## Verification

- `cd backend && TICKETERA_TEST_SQLITE=1 DJANGO_DEBUG=1 .venv/bin/python manage.py test catalog.test_performances catalog.tests`
- `cd backend && TICKETERA_TEST_SQLITE=1 DJANGO_DEBUG=1 .venv/bin/python manage.py check`
- Web typecheck and build after web integration.

## Open questions and deviations

No decision blocks the one-ticket-type pilot. Story 2.3 introduces stage
allocations and must check capacity changes against configured allocations.
Story 2.4 controls publication. No ticket type entity is introduced yet because
the pilot has exactly one implicit type per performance.

## Results

Backend performance and event tests: 13 passed. Django system check passed.
The migration was generated before story 2.3 model work and contains only 2.2
fields and Performance.
The integrated `access` and `catalog` suite passed 26 tests, including concurrent
story 2.3 work. `npm run build` and a subsequent `npm run typecheck` passed.
PostgreSQL and a browser session were not exercised locally.
