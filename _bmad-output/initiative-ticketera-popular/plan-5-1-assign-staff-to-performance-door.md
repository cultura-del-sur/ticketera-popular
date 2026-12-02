---
status: implemented
story: "5.1"
date: 2026-11-26
---

# Story 5.1 — Assign Staff to a Performance Door

## Goal

Venue administrators assign or revoke a user account for one performance. Assigned workers see only their door performances with the venue and local start time, and can open a protected detail page. Door access contains no buyer information.

## Acceptance criteria

- Given a performance in an active administered venue and an active staff account, when the administrator assigns the account, then the worker's door workspace lists that performance, venue, and local start time without unrelated performances or buyer details.
- Given a revoked assignment or a direct link to another performance, when a worker requests a protected route, then the service denies access with a generic error and the client offers a route back to assigned work.

## Design and files

- A `door_access` app owns a unique `(user, performance)` assignment with grant and revoke audit fields. Revocation is reversible and removes access immediately.
- Service functions own administrator scope checks, account lookup, assignment mutation, worker listing, and protected performance detail. They serialize only venue name, event title, performance ID, local start time and timezone. They do not join orders or tickets.
- DRF views are thin adapters. Venue administrators use `/api/v1/venues/{venue}/events/{event}/performances/{performance}/door-assignments/` and its user-specific delete route. Workers use `/api/v1/door/performances/` and `/api/v1/door/performances/{performance}/`.
- Next.js pages add an assignment form to the administrator's performance page and a worker door workspace/detail with explicit denial and return route. No admission or cash-sale command is added in this story.

## Verification

- Django tests: manager can assign/revoke only within selected venue; inactive or nonexistent staff cannot be assigned; worker sees only own performances; direct links and API calls after revocation return no record; no buyer fields in payloads.
- Django check and migration check; web typecheck and build.

Completed: `TICKETERA_TEST_SQLITE=1 DJANGO_DEBUG=1 ... uv run --offline python manage.py test door_access` (4 tests pass), `makemigrations --check --dry-run` (no changes), `npm run typecheck` and `npm run build` (pass). The direct-route, revocation, venue-scope, local-time, and no-buyer-data cases are covered. PostgreSQL-specific concurrency is not needed for this assignment-only story; 5.2 will verify admission races.

## Open questions

- No buyer-data fields are exposed by the 5.1 endpoints. Admission and cash-sale operations are later stories and must use the same scope guard.
