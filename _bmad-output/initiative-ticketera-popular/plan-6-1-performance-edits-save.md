# Plan 6.1 — Performance edits save or name the failing field

Source: `tickets/epic-price-categories-dashboard/tickets/bug-performance-edits-save-or-name-the-failing-field.md` (Epic 6, entry 1, R1; GitHub #69).

## Goal

Editing an existing performance's date, capacity or price from the workspace saves and shows the saved values; an invalid value shows its error on its field; a rejection with no form field states its cause.

## Acceptance criteria

1. Given an existing performance open in the editor, when the administrator changes date, capacity or price (alone or together) and saves, then it saves, the editor shows the saved values after reload, and publication state and sibling performances are unchanged.
2. Given the editor, when the administrator saves capacity 0, capacity below the event's per-order maximum, a nonpositive price, or an empty/malformed date, then nothing is saved, the error appears on that field (browser or API), API errors mark the field invalid with the API's text, and typed values stay.
3. Given an API rejection for a key with no form field, when the editor receives it, then its message states that cause, never only «Revisá los campos indicados.».
4. Tests fail on the reproduction and pass on the fix at API level and for the web save action; an API test covers each invalid case of criterion 2.

## Root cause

`[performanceId]/page.tsx` passes the full API `Performance` as the form's `initial`; the form keeps it as state and `savePerformance` serializes it whole, so the PATCH carries `id`, `event_id`, `starts_at`, `status`, `venue_timezone`, `publication_status`. `catalog.performances.save_performance` rejects unknown keys; the form only renders errors for its three inputs.

## Design decisions

- Keep the API strict. Rejecting unknown keys is the contract used by every catalog write; the defect is the web client sending read-only keys. No backend change.
- New pure module `performances/performance-payload.ts` (no Next imports, so Node can test it): `performanceInput()` picks only `starts_at_local`, `capacity`, `base_price_minor`; `performanceFailure()` keeps form-field errors on their fields and folds any other field error into the message with its text.
- `savePerformance` builds its body with `performanceInput()` (defense at the action boundary) and its failure with `performanceFailure()`; the form also seeds its state from `performanceInput(initial)`.
- Web tests use Node's test runner with type stripping, as `src/mobile` already does; add `npm test` to `src/web`.

## Affected files

- `src/web/app/workspace/venues/[id]/events/[eventId]/performances/performance-payload.ts` (new)
- `src/web/app/workspace/venues/[id]/events/[eventId]/performances/actions.ts`
- `src/web/app/workspace/venues/[id]/events/[eventId]/performances/performance-form.tsx`
- `src/web/tests/performance-payload.test.mjs` (new), `src/web/package.json` (test script)
- `src/backend/catalog/test_performances.py`

## Verification

- `cd src/backend && DJANGO_DEBUG=1 uv run python manage.py test catalog` (then the full suite)
- `cd src/web && npm test && npm run typecheck && npm run build`

## Open questions

None blocking.

## Deviations and results

- Deviation: no backend code change. The API-level tests pin the strict contract (echoing the read body is refused with every read-only key named; the editable body saves each change alone and together; each invalid case is a single field error that saves nothing). The test that fails on the reproduction and passes on the fix is the web one; a mutation run restoring the old whole-object body made `an edit sends only the editable fields…` fail.
- Deviation: the web save action is tested through its pure helpers (`performanceInput`, `performanceFailure`), since `savePerformance` itself depends on `next/headers` cookies. The action uses both helpers for its body and its failure.
- Also: `README.md` lists `npm test` under the web checks.
- Results (2026-11-28): `manage.py test catalog.test_performances` 9 OK; full backend suite 198 OK; web `npm test` 4 pass; `npm run typecheck` OK; `npm run build` OK.
- Limitation: not exercised in a live browser; the browser-stopped cases (empty date, capacity 0, price ≤ 0 via `required`/`min`) rely on the existing input attributes. Capacity below the per-order maximum is stopped by the API and shown on «Capacidad» because the edit page passes no `minimumCapacity`.
- Finding (out of scope): the event editor follows the same pattern — `EventForm` seeds state from the full `VenueEvent` (`id`, `status`, `publication_status`) and `saveEvent` sends it whole, while `catalog.services._validate` rejects unknown keys. Event edits likely fail the same way; worth a ticket.
