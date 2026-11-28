---
title: "The workspace names the user's role per venue"
type: feature
ticket: 11
assignee: "limonrojo-nm"
created: '2026-11-28'
status: in-review
baseline_revision: '1f644cd487fa0206773375d552619f21953740a1'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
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

### 2026-11-28 — Review pass
- verdicts: 5 findings — high 0, medium 0, low 4, false 1, maybe-false 0
- findings:
  - `[low]` `[patch]` `roleLabels` used `role in ROLE_LABELS`, so prototype keys (`constructor`, `toString`) rendered as text — now `Object.hasOwn`; test added for those codes.
  - `[low]` `[patch]` Venue list and role map are separate reads, so a grant landing between them could put an admin venue in `otherVenues`, and a revoke could leave an admin card with empty roles — `otherVenues` now excludes any venue whose roles include `superadmin`/`venue_admin`, and the admin card hides «Tu rol» when the label is empty.
  - `[low]` `[patch]` The empty-state alert only pointed to the links above while artist/door venues now list below it — the copy adds «o los espacios de abajo» when that section exists.
  - `[low]` `[patch]` `WorkspaceVenue.roles` typed as `string[]` — now `VenueRole[]` from `app/workspace/roles.ts`.
  - `[false]` `[reject]` No READY-FOR-REVIEW entry in `coordinacion.md` — the orchestrator keeps `coordinacion.md` and the issue log and told this build not to edit them.

## Auto Run Result

- **Summary:** `GET /api/v1/workspace/` names the user's roles at each venue (`superadmin`, `venue_admin`, `artist`, `door`) on `venues` and `activeVenue`, and adds `otherVenues` for venues reached only as artist or door staff. The web workspace shows them as text: «Tu rol: Administración del espacio» on each card, «Superadmin» for superusers, and «Otros espacios donde trabajás» with links to the artist and door areas.
- **Files changed:**
  - `src/backend/access/services.py` — `ROLE_ORDER`, `venue_roles`, `workspace_venues` returns roles and artist/door-only venues.
  - `src/backend/access/rest.py` — workspace payload with `roles` and `otherVenues`.
  - `src/backend/access/tests.py` — `WorkspaceRoleTests` (3 tests); exact-payload assertions gain `otherVenues: []`.
  - `src/web/app/workspace/roles.ts` — role code → Spanish label helper.
  - `src/web/app/workspace/page.tsx`, `workspace.css` — role labels on cards and the active-venue line, new section.
  - `src/web/lib/api.ts` — `WorkspaceVenue` type.
  - `src/web/tests/workspace-roles.test.mjs` — label helper tests (3).
- **Review:** 4 patches applied (all low), 0 deferred, 1 rejected (coordination log is the orchestrator's job).
- **Follow-up review recommended:** false — only low entries were patched.
- **Verification (2026-11-28, PostgreSQL from `compose.yaml`, after merging `origin/feat/ticketera-popular-mvp` with 6.3):** full backend suite 237 tests OK; `makemigrations --check --dry-run` no changes; `npm run typecheck` OK; `npm test` 14 OK; `npm run build` OK.
- **Residual risks:** the venue workspace page (`/workspace/venues/<id>`) still reads `/venues/<id>/` without roles; the role is shown on the workspace and the venue selection, as R15 asks.

## Verification

**Commands:**
- `cd src/backend && uv run python manage.py test` (PostgreSQL) -- expected: all tests OK.
- `cd src/backend && uv run python manage.py makemigrations --check --dry-run` -- expected: no changes.
- `cd src/web && npm run typecheck && npm run build && npm test` -- expected: all succeed.
