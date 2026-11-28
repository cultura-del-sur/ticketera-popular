---
title: 'Superusers reach and manage every venue'
type: feature
ticket: 10
assignee: "limonrojo-nm"
created: '2026-11-28'
status: done
baseline_revision: 'd1fa8b83544dbdee98da0c2418ac50030822b906'
route: oneshot
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: true
context: []
warnings: []
deferred: []
---

GitHub #54 · branch `feat/6-10-superuser-all-venues` · covers R14 (prd FR-19 rev.; scp D7).

<intent-contract>

## Intent

**Problem:** A superuser only reaches venues where they hold a `VenueMembership`, so platform staff cannot see or manage a venue and its events from the workspace without granting themselves access (R14).

**Approach:** Make the venue-scope helpers in `access/services.py` treat an active superuser as a venue administrator of every venue (list, select, scoped reads and writes), and let the two Epic 5 paper-door re-checks that query memberships under lock accept that reach too. Artist and door-staff scopes (`ArtistAssignment`, `DoorAssignment`) do not change, and memberships are never created implicitly.

Acceptance, at the REST surface:
- Given an active superuser with no membership, when they read `/api/v1/workspace/` and `/api/v1/venues/`, then every venue is listed (ordered by name), and they can select any venue as active and read it.
- Given that superuser with a venue selected, when they publish one of its events through `POST .../events/<id>/publication/`, then it succeeds; the event becomes public.
- Given an inactive superuser, or a superuser with another venue active, then access is denied as before.
- Given venue admins, artists and door staff, then the existing denial tests still pass unchanged.

</intent-contract>

## Implementation Notes

Oneshot: about 100 lines in four files; every venue-admin path already funnels through `access.services.assigned_venue`/`selected_venue`, so the change is central.

- `src/backend/access/services.py`: `is_platform_admin(user)` helper; `assigned_venues` returns all venues for a superuser; `assigned_venue` resolves any existing venue for a superuser (unknown ids stay indistinguishable). New `venue_access_locked(*, user, venue_id)` re-checks reach under `select_for_update` (`no_key=True` on the user row): membership row for regular users (identical query to before), the user row (`is_active` and `is_superuser`) for superusers.
- `src/backend/door_access/pending_decision.py`, `paper_attendance.py`: replace the inline membership lock query with `venue_access_locked`.
- Not changed: `payments/outbox.py` (venue sale contacts still come from memberships only, so superusers get no venue emails), artist and door-worker paths, web (it renders what the API returns; story 11 adds the role label).
- Tests: `src/backend/access/tests.py` new `SuperuserReachTests`.
- Surprise: a superuser who is demoted while their in-memory user still says superuser must fall back to the membership check, so `venue_access_locked` tries the user row first and then the membership row.
- Local setup, as in 6.2: Postgres from `compose.yaml`, a copy of the main checkout's gitignored `src/backend/.env`, and `collectstatic` for the admin tests (`staticfiles/` is gitignored).

## Plan Change Log

## Review Triage Log

### 2026-11-28 — Review pass
- verdicts: 4 findings — high 0, medium 2, low 1, false 1, maybe-false 0
- findings:
  - `[false]` `[reject]` No START/READY-FOR-REVIEW entry in `coordinacion.md` — the orchestrator that dispatched this run keeps `coordinacion.md` and the issue log and told the build not to edit them, so the missing entry is expected here.
  - `[medium]` `[patch]` The superuser branch of `venue_access_locked` used `FOR UPDATE` on the `auth_user` row, which also blocks FK inserts that reference the user (`granted_by`, `decided_by`…) until the door transaction commits — patched to `select_for_update(no_key=True)`, which still conflicts with the demotion `UPDATE`.
  - `[medium]` `[patch]` No superuser test exercised a changed paper-door path — added `test_superuser_without_membership_records_attendance` in `door_access/test_paper_attendance.py` (REST, no membership, 201).
  - `[low]` `[patch]` The inactive-superuser case was checked only at service level on an unsaved object — the test now deactivates the superuser in the database and checks `/workspace/`, `/venues/<id>/` and `active-venue` return 403.

### 2026-11-28 — PR #79 review (Codex, «Solicito cambios» on `edcddd5`)
- verdicts: 1 finding — P2 1, all valid
- findings:
  - `[P2]` `[patch]` `venue_access_locked` returned the same result for a deactivated superuser and for an active one that lost `is_superuser`, so both fell through to the membership query; a deactivated account (superuser or venue admin) with a live membership could still finish a paper backfill or a pending-payment decision — fixed in `7fa55c5`: the user row is always locked by PK (`FOR NO KEY UPDATE`) and its persisted state decides: inactive → denied, superuser → allowed, otherwise a live membership is required. Regression tests: `SuperuserReachTests.test_locked_recheck_denies_a_deactivated_account_despite_a_live_membership` (stale in-memory user, deactivation and loss of `is_superuser`) and three PostgreSQL race tests in `door_access/test_postgres_paper_attendance.py` that hold the account `UPDATE` open while a backfill runs (venue admin deactivated, superuser with membership deactivated, superuser demoted). The two deactivation race tests and the service test fail without the fix.
- also merged `origin/feat/ticketera-popular-mvp` (merge commit, no rebase).
- verification (PostgreSQL 18.6): full backend suite 211 tests OK (207 plus 4 new, race suites included, none skipped); `makemigrations --check --dry-run` no changes; `npm run typecheck` OK; `npm run build` OK.

## Auto Run Result

- **Summary:** an active superuser reaches every venue as its administrator without a membership: workspace and venue lists show all venues, any venue can be selected, and every venue-scoped read and write (events, publication, performances, payments, deliveries, reports, paper door) works through the existing `selected_venue` scope. Artists, door staff, plain staff accounts and venue admins keep their scope.
- **Files changed:**
  - `src/backend/access/services.py` — `is_platform_admin`, superuser branches in `assigned_venues`/`assigned_venue`, new `venue_access_locked`.
  - `src/backend/door_access/paper_attendance.py`, `src/backend/door_access/pending_decision.py` — lock re-check goes through `venue_access_locked`.
  - `src/backend/access/tests.py` — `SuperuserReachTests` (5 tests).
  - `src/backend/door_access/test_paper_attendance.py` — superuser records paper attendance.
- **Review:** 3 patches applied (2 medium, 1 low), 0 deferred, 1 rejected (coordination log is the orchestrator's job).
- **Follow-up review recommended:** true — two medium entries were patched; the unverified risk is the superuser lock path under real concurrency (no PostgreSQL race test runs a superuser demotion during a paper write).
- **Verification (2026-11-28, PostgreSQL 18.6 from `compose.yaml`):** full backend suite 207 tests OK (201 before plus 6 new); `makemigrations --check --dry-run` no changes; `npm run typecheck` OK; `npm run build` OK.
- **Residual risks:** superusers get no venue sale emails (`payments/outbox.py` still reads memberships), by design; the web shows superuser venues without a role label until story 11.

## Verification

**Commands:**
- `cd src/backend && uv run python manage.py test` (PostgreSQL) -- expected: all tests OK, including the PostgreSQL race suites.
- `cd src/backend && uv run python manage.py makemigrations --check --dry-run` -- expected: no changes.
- `cd src/web && npm run typecheck && npm run build` -- expected: both succeed.
