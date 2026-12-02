---
status: complete
story: "4.1"
date: 2026-11-26
---

# Story 4.1 — Assign Read-Only Artist Access

## Goal

A venue administrator grants or revokes an existing artist account's read-only
access to one event. Artists see only currently assigned events and may inspect
their saved configuration without gaining any mutation capability.

## Acceptance criteria

- **Given** an event in an administrator's active venue and an artist account,
  **when** the administrator grants or revokes event access, **then** the
  artist's list reflects the change on the next request.
- **Given** an artist assigned to one event, **when** they read its configuration
  or attempt an admin command, **then** the read succeeds but edits to event,
  performance, stage, coupon, and price data are denied. Unknown and unassigned
  event links reveal no protected details.
- **Given** no assignment or a denied request, **when** the artist workspace
  loads, **then** it shows an explicit empty/access state without another
  venue's data.

## Files and design

- New `backend/artist_access/` app with `ArtistAssignment` (UUID, event, user,
  grant/revoke timestamps and actor, unique event/user). A separate assignment
  record avoids conflating an artist's public event-credit/contact entry with
  their authenticated account. Domain services own grants, revocations, and
  scoped reads; REST adapters remain thin.
- Admin API nested under the event:
  `GET/POST /api/v1/venues/{venue}/events/{event}/artist-access/` and
  `POST /.../artist-access/{assignment}/revoke/`. The service first checks
  active venue administration. Grant takes an existing username.
- Artist API: `GET /api/v1/artists/events/` and
  `GET /api/v1/artists/events/{event}/`. The detail returns saved event,
  performance, stage, and coupon configuration; no artist mutation route is
  registered. It checks the active assignment in the Django service on every
  read, so revocation is immediate.
- Web: management assignment form/list on an event, artist event list and
  read-only detail, explicit empty/denied/retry states, and a route from the
  signed-in workspace. The artist pages make read-only status textual and use
  visible focus and semantic labels.

The full ticket-level sales route and report belong to story 4.2. This story
provides its `require_artist_event` authorization service and read-only event
workspace so the report can use the same boundary. This is an intentional
sequencing limit agreed during implementation.

## Verification

- Backend tests for grant/revoke, immediate read denial, no assignments,
  cross-venue admin denial, unknown/unassigned indistinguishability, and artist
  denial on existing event/performance/stage/coupon write routes.
- Web typecheck/build and review of text states and route links.

## Open questions

None blocking assignment. Sales data and artist filters are built in 4.2.

## Result and review

- Added `ArtistAssignment` and migration, scoped grant/revoke services, an artist
  event authorization guard, and admin/artist REST routes. The artist detail
  exposes only saved event, function, stage, and coupon configuration.
- Added management controls and an artist workspace with empty, denied, and
  retry states. The signed-in workspace links to the artist area.
- Verification: `TICKETERA_TEST_SQLITE=1 uv run python manage.py test
  artist_access --noinput` passed 5 tests; `manage.py check` passed; web
  `npm run typecheck` and `npm run build` passed; `git diff --check` passed.
- Review: event assignment is checked per request, and existing admin write
  routes still use venue-admin authorization. An unrelated and an unknown
  event produce the same denial. No ticket or buyer data is returned.
- Repository-wide `makemigrations --check --dry-run` currently reports
  concurrent, uncommitted payment model changes from story 3.6. The 4.1
  migration was generated and its tests passed; payment migrations are outside
  this story.
