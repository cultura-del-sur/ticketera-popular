---
status: complete
story: "1.2"
date: 2026-11-26
---

# Story 1.2 — Select an Assigned Venue

## Goal

An administrator sees only assigned venues, chooses one active venue, and has
subsequent protected reads scoped to that selection. Revocation clears access
on the next request.

## Acceptance criteria

- **Given** two assignments, **when** the user signs in or changes venue,
  **then** only assigned venues and the active selection appear, and a protected
  venue read requires that current selection.
- **Given** no active assignment, **when** the workspace opens, **then** it
  shows a no-assignment state and a route explaining how to request access,
  without loading other venues.
- **Given** a failed selection or revoked access, **when** the workspace
  receives the result, **then** it offers retry or return to the venue list and
  hides stale protected content.
- **Given** keyboard or screen-reader use, **when** the selection changes,
  **then** controls state the venue and current scope in text and have visible
  focus.

## Files and decisions

- `backend/access/services.py`, `rest.py`, `session.py`, and `urls.py`: service
  validation, session selection, and versioned routes.
- `backend/access/tests.py`: selection, revocation, no-assignment, and scope
  checks.
- `web/app/actions.ts`, `web/app/workspace/`, and `web/lib/api.ts`: server-side
  selection, accessible scope display, and failure states.

The active venue ID lives in Django's existing server-side session, not a new
domain model. Login chooses the first assigned venue by stable name/ID order.
Each protected venue read validates both current membership and the selected
ID; session state alone grants no access. The selection endpoint never reveals
whether an inaccessible venue exists. The access-help route provides a way to
seek platform-admin assistance without inventing a contact address or request
workflow.

## Verification

- `TICKETERA_TEST_SQLITE=1 DJANGO_DEBUG=1 uv run python manage.py test access`
- `npm run typecheck`
- `npm run build`

Results on 2026-11-26: 10 access tests passed, Next.js typecheck passed,
production build passed, and `git diff --check` passed. The backend test used
`UV_CACHE_DIR=/private/tmp/ticketera-uv-cache` because the default uv cache is
outside the writable workspace. The first typecheck ran concurrently with the
build and saw missing generated `.next/types` files; it passed after the build.

The sign-in server action now persists Django's post-login CSRF token, which
rotates on login. This is needed for the selection form's protected POST.

## Open questions

None required for this story.
