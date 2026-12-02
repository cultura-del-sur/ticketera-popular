---
status: complete
story: "2.4"
date: 2026-11-26
---

# Story 2.4 — Preview and Publish Events and Performances

## Goal

An administrator previews a private event and its performances, then publishes
or schedules event and performance visibility independently. Django decides
effective state from server time on each read. Public APIs never return drafts.

## Acceptance criteria

- **Given** a draft event, **when** its administrator previews the grid or
  detail, **then** current saved content is labeled private; anonymous visitors
  and other venues cannot open the preview or public direct link.
- **Given** configured performances, **when** the administrator publishes now
  or schedules the event and each performance, **then** server time determines
  `draft`, `scheduled`, `public`, or `hidden` independently and returns the
  effective time.
- **Given** a public performance before its sale stage opens, **when** the
  public detail loads, **then** it remains visible with `not_yet_open`
  availability and no premature checkout action.
- **Given** a schedule that has passed, **when** the administrator checks the
  event, **then** the effective state is recomputed, including a blocked
  performance whose event is not public; public responses have `no-store`.

## Files and decisions

- `backend/catalog/models.py`, migration `0004`: `publication_at` and
  `hidden_at` on events and performances. Stored `status` is intent
  (`draft`, `public`, `hidden`); effective `scheduled` is computed from time.
- `backend/catalog/publication.py`: publication commands and public reads.
- `backend/catalog/publication_rest.py`, `rest.py`, `performances.py`, `urls.py`,
  `backend/config/urls.py`: private preview and commands, public event routes,
  effective status serialization.
- `backend/catalog/stages_rest.py`: public availability uses the same
  publication gate as public event detail.
- `backend/catalog/test_publication.py`: privacy, timing, stage, and scope tests.
- `web/`: publication controls and preview UI owned by the web implementation.

Protected API: `GET .../events/{id}/preview/`, `POST
.../events/{id}/publication/`, `POST
.../events/{id}/performances/{id}/publication/`. Command body has
`action=publish|hide`. Publish without a date is immediate; a future
`publish_at_local` is interpreted in the venue timezone, or `publish_at` must
include an explicit offset. An ambiguous/nonexistent local time is rejected.
The response includes `status` and
`publication_status={state,effective_at,effective_at_local,blocked_by}`. An
independently published performance is `hidden` with `blocked_by=event` until
the event is public. A performance needs at least one sale stage before
publication. Event publication may have no public performance; that product
decision remains provisional.

Public API: `GET /api/v1/public/venues/{venueId}/events/` and
`GET /api/v1/public/venues/{venueId}/events/{eventId}/`. Detail includes only
effective public performances and their availability. Public artist data has
names only, not notification emails. Unpublished and unknown direct links
return the same 404. Public and private catalog responses are `no-store`.

## Verification

- `cd backend && TICKETERA_TEST_SQLITE=1 DJANGO_DEBUG=1 .venv/bin/python manage.py test catalog`
- `cd backend && TICKETERA_TEST_SQLITE=1 DJANGO_DEBUG=1 .venv/bin/python manage.py check`
- `cd backend && TICKETERA_TEST_SQLITE=1 DJANGO_DEBUG=1 .venv/bin/python manage.py makemigrations --check --dry-run`
- Web typecheck/build after UI integration.

## Open questions and deviations

El Taller still needs to confirm whether an event may be public with no public
performance and the venue grid ordering before public release. The backend
allows an empty public event and protects its draft performances. Publication
does not open checkout; sale-stage timing remains authoritative.

## Results

Backend access and catalog suite: 34 passed. Django system check passed and no
uncommitted model changes remain to migrate. `npm run build` and a subsequent
`npm run typecheck` passed. The web renders the private preview and publication
controls, plus a public event detail with no checkout action before opening.
PostgreSQL and an interactive browser were not exercised locally.
