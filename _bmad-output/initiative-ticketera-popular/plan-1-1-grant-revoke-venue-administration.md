---
status: complete
story: "1.1"
date: 2026-11-12
---

# Story 1.1 — Grant and Revoke Venue Administration

## Goal

A platform administrator grants or revokes a person's access to one venue. The
person signs in and sees only assigned venues in a minimal workspace. Every
protected venue read checks current membership in a Django service.

## Acceptance criteria

- **Given** a platform administrator, an existing user, and El Taller, **when**
  access is granted in Django Admin, **then** the user can sign in, see El Taller,
  and the assignment appears to the platform administrator.
- **Given** a user assigned only to El Taller, **when** they request another venue
  through the API or a direct workspace URL, **then** access is denied without
  revealing the other venue and the service performs the check.
- **Given** an active assignment, **when** it is revoked, **then** the next
  protected request is denied and the workspace displays a clear access state.
- **Given** a new installation, **when** this story is deployed, **then** pinned
  Django, DRF, PostgreSQL, Next.js, Tailwind, and shadcn/ui dependencies support
  the flow; only user, venue, and venue membership domain entities are added.
- **Given** a protected API operation, **when** it is called, **then** a versioned
  REST route uses an opaque ID and a consistent `{code, message}` error; a thin
  adapter delegates authorization and reads to a Django service.

## Files and decisions

1. `backend/`: Django project, PostgreSQL settings, access models and migration,
   grant/revoke/read services, Django Admin, DRF API, and authorization tests.
2. `web/`: Next.js sign-in, assigned-venue workspace, direct venue route, and
   explicit revoked and inaccessible states using Tailwind and shadcn/ui tokens.
3. Root documentation: local setup and environment variables.

Use Django's built-in user and session models. The Next.js server forwards the
HttpOnly session cookie to Django; no browser token storage or new domain entity
is needed. Django Admin calls the access services for assignment changes. Venue
IDs are UUIDs and unauthorized and unknown IDs have the same denial response.

## Verification

- Django checks and tests with a test database.
- Next.js typecheck and production build.
- Review the authorization and revocation paths against all acceptance criteria.

## Open questions

None required for this story. Event and performance roles remain for later stories.

## Implementation notes

The architecture names DRF 3.17.2, but that release imports a Django utility
removed in Django 6.1.3 and fails before application startup. DRF 3.18.3 is
the compatible patch set used here; it explicitly supports Django 6.1.

## Verification result

- `TICKETERA_TEST_SQLITE=1 DJANGO_DEBUG=1 uv run --offline python manage.py test access` passed with `UV_CACHE_DIR` under `/private/tmp`: 7 tests.
- `npm run typecheck` and `npm run build` passed.
- Review found that malformed login field types could reach Django authentication; the API now returns `invalid_request`, covered by the session test.
- PostgreSQL deployment and a browser session were not exercised in this local verification.
