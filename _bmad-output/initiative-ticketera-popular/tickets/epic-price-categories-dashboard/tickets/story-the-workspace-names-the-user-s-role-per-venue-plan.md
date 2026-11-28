---
title: "The workspace names the user's role per venue"
type: feature
ticket: 11
assignee: "limonrojo-nm"
created: '2026-11-28'
status: in-progress
baseline_revision: '1f644cd487fa0206773375d552619f21953740a1'
route: oneshot
route_source: auto
risk: low
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
followup_review_recommended: false
context: []
warnings: []
deferred: []
---

GitHub #57 · branch `feat/6-11-workspace-role-label` · covers R15 (scp 6.11).

<intent-contract>

## Intent

**Problem:** The workspace lists only the venues a user administers and never says in what role, so a person who administers one venue and works the door at another cannot tell their roles apart, and a superuser (story 10) looks like a plain venue admin (R15).

**Approach:** `GET /api/v1/workspace/` returns, for every venue the user reaches, the user's roles there as codes (`superadmin`, `venue_admin`, `artist`, `door`); venues reached only as artist or door staff come in a separate `otherVenues` list (not selectable as admin). The web workspace shows each venue's roles as text — «Superadmin», «Administración del espacio», «Artista», «Puerta» — on the venue selection cards and on the active-venue line.

Acceptance, at the REST and web surfaces:
- Given a user who administers venue A and holds an active door assignment on a performance of venue B, when they read `/api/v1/workspace/`, then A is in `venues` with roles `["venue_admin"]` and B is in `otherVenues` with roles `["door"]`; the web selection shows «Administración del espacio» on A and «Puerta» on B, as text.
- Given an active superuser without memberships, then every venue in `venues` carries `["superadmin"]` (never `venue_admin`), and the web shows «Superadmin».
- Given revoked memberships or assignments, then their roles disappear; artist and door roles never make a venue selectable as admin.

</intent-contract>

## Implementation Notes

Oneshot: about 100 lines in five files. Roles are computed in `access/services.py` (`venue_roles`), next to `assigned_venues`; artist and door models are imported inside the function to avoid import cycles (`artist_access`/`door_access` import `access.services`).

- `src/backend/access/services.py`: `ROLE_ORDER`, `venue_roles(*, user)` → `{venue_id: [codes]}`; `workspace_venues` also returns the role map and the artist/door-only venues.
- `src/backend/access/rest.py`: workspace payload adds `roles` per venue (also on `activeVenue`) and `otherVenues`; `/venues/` list and detail are unchanged.
- `src/web/app/workspace/roles.ts`: pure `roleLabels` helper (unit-tested); `src/web/app/workspace/page.tsx` renders labels; `src/web/lib/api.ts` types.
- Tests: `src/backend/access/tests.py` new `WorkspaceRoleTests`; existing exact-payload assertions gain `otherVenues: []`; `src/web/tests/workspace-roles.test.mjs`.
- Superuser keeps also any artist/door roles at a venue; `superadmin` replaces `venue_admin` even if a membership exists (it supersedes it).

## Plan Change Log

## Review Triage Log

## Verification

**Commands:**
- `cd src/backend && uv run python manage.py test` (PostgreSQL) -- expected: all tests OK.
- `cd src/backend && uv run python manage.py makemigrations --check --dry-run` -- expected: no changes.
- `cd src/web && npm run typecheck && npm run build && npm test` -- expected: all succeed.
