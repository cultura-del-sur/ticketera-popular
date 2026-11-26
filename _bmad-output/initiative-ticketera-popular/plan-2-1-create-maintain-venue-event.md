---
status: complete
story: "2.1"
date: 2026-11-26
---

# Story 2.1 — Create and Maintain a Venue Event

## Goal

Venue administrators create, edit, deactivate, and privately read events only in
their assigned venue. An event contains artists and their optional notification
email, description, ordered image references with alternative text, and a fee
rule separate from later performance prices.

## Acceptance criteria

- **Given** an assigned administrator, **when** they save title, artists,
  description, and images, **then** the event is tied to the venue as a private
  draft; invalid fields return field-specific errors and entered form values stay
  available for correction.
- **Given** a saved event, **when** its administrator edits or deactivates it,
  **then** authorized reads reflect the change, while another venue's
  administrator cannot read or mutate it through service or API.
- **Given** an event, **when** its administrator chooses fixed or percentage
  service fee, **then** the rule is stored in integer minor units or basis points,
  distinct from a performance's future ticket price.
- **Given** an image load failure, **when** authorized detail is rendered,
  **then** title and other essential text remain readable and the image has a
  nonblocking fallback.

## Files and design decisions

- `backend/catalog/`: event, artist, and image models, migration, service-owned
  reads and writes, thin REST routes, read-only Admin inspection, and tests.
- `backend/config/`: register catalog and nest its versioned routes under venue.
- `web/`: venue event list, editor, and detail owned by the web implementation.

API routes: `GET/POST /api/v1/venues/{venueId}/events/` and
`GET/PATCH /api/v1/venues/{venueId}/events/{eventId}/`. Event payload uses
`title`, `description`, `is_active`, `fee_kind` (`fixed` or `percent`),
`fee_value` (ARS centavos for fixed; basis points for percent), `artists` as
`[{name,email}]`, and `images` as `[{url,alt}]`. Artist email is optional.
All new events have `status=draft`; status cannot be changed by this API. A
PATCH replaces an artist or image list only when supplied. Invalid input returns
`{code,message,fields}` and preserves the saved record. An unrelated and an
unknown event share the same denial response. Each service also requires the
session's active venue ID and denies a venue that is assigned but not active.
Image references are URLs; durable
media provisioning is part of the later operational envelope.

## Verification

- `cd backend && TICKETERA_TEST_SQLITE=1 DJANGO_DEBUG=1 .venv/bin/python manage.py test catalog`
- `cd backend && TICKETERA_TEST_SQLITE=1 DJANGO_DEBUG=1 .venv/bin/python manage.py check`
- `cd backend && TICKETERA_TEST_SQLITE=1 DJANGO_DEBUG=1 .venv/bin/python manage.py makemigrations --check --dry-run`
- Web typecheck and build after web implementation.

## Open questions and deviations

No product decision blocks this story. URL-based images require the hosting and
durable media decision before production; the UI must remain useful if a URL
fails. Story 2.4 will define the publication state transition; `draft` is fixed
here.

## Results

Backend access and catalog tests: 17 passed. Django system checks passed and no
model changes remain to migrate. `npm run build` and a subsequent
`npm run typecheck` passed. The first typecheck overlapped the build and failed
because Next.js was regenerating `.next/types`; the sequential rerun passed.
PostgreSQL deployment and live browser media failure were not exercised locally.
