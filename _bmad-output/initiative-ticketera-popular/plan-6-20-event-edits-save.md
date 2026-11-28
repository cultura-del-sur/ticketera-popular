# Plan — Bug 6.20: Event edits save or name the failing field

Source: `_bmad-output/initiative-ticketera-popular/tickets/epic-price-categories-dashboard/tickets/bug-event-edits-save-or-name-the-failing-field.md` (issue #75). Sibling: story 6.1, `plan-6-1-performance-edits-save.md`.

## Goal

A venue administrator can edit an existing event from the workspace. The save succeeds, or each error appears on its own field (per row for artists and image lines), and a rejection with no form field states its cause.

## Acceptance criteria

1. **Given** an existing event open in the workspace editor, **when** the administrator changes editable fields alone or together and saves, **then** the save succeeds, the editor shows the saved values after reload, and publication state and performances are unchanged.
2. **Given** the editor, **when** an invalid value is saved (empty title or description, artist without a name or with a bad email, a bad image URL, a negative fee or a percentage above 100, a nonpositive default price, a per-order maximum of 0 or above a performance's capacity), **then** nothing is saved, the error appears on its field or row and the field is marked invalid with the API's text, and the typed values stay.
3. **Given** a rejection for a key the form does not show, **then** the message states that cause, never only «Revisá los campos indicados.».
4. A web test fails on the reproduction and passes on the fix; API tests cover every invalid case in criterion 2.

## Cause

`EventForm` seeds its state from the whole `VenueEvent` read from the preview endpoint (`id`, `status`, `venue_id`, `private`, `performances`, `publication_status`…), and `saveEvent` sends that object as the PATCH body. `catalog.services._validate` rejects every key outside its allowed set as «Campo desconocido.», and the form shows only its own fields, so the message is the generic one.

## Design

- New pure module `app/workspace/venues/[id]/events/event-payload.ts`, like `performance-payload.ts`:
  - `eventInput(value)` builds the body from the editable keys only (`title`, `description`, `fee_kind`, `fee_value`, `default_price_minor`, `max_tickets_per_order`, `artists` as `{name, email}`, `images` as `{url, alt}`, and `is_active` only when set). The create flow sends the same keys it sends today.
  - `eventFailure(data)` keeps the errors whose key belongs to the form (top-level fields, `artists[.n[.name|email]]`, `images[.n[.url|alt]]`) and puts every other rejected key into the message.
- `actions.ts` uses both helpers.
- `event-form.tsx`: every field with an API error gets `aria-invalid` and an associated error text (`aria-describedby`). Image errors name their line («Línea 2: …»), because the editor shows images as one URL per line. `fee_kind` and `is_active` errors appear next to their controls.
- No backend change. The API contract is already strict and correct; the tests pin it.

## Affected files

- `src/web/app/workspace/venues/[id]/events/event-payload.ts` (new)
- `src/web/app/workspace/venues/[id]/events/actions.ts`
- `src/web/app/workspace/venues/[id]/events/event-form.tsx`
- `src/web/tests/event-payload.test.mjs` (new)
- `src/backend/catalog/tests.py` (new `EventEditTests`)

## Verification

- `cd src/backend && DJANGO_DEBUG=1 uv run python manage.py test catalog`, then the full suite.
- `cd src/web && npm test && npm run typecheck && npm run build`.

## Open questions

None blocking.

## Deviations and results

- Deviation: no backend code change, as planned. API tests in `catalog.tests.EventEditTests` pin the contract: echoing the preview body is refused with only read-only keys named (`id`, `status`, `publication_status`, `performances`…) and nothing saved; the editable body saves each change alone and together, keeps publication state and leaves the performance untouched; each invalid case in criterion 2 (plus `artists: []` and a non-boolean `is_active`) is a single field error that saves nothing.
- Deviation: as in story 6.1, the web save action is tested through its pure helpers (`eventInput`, `eventFailure`, `imageErrors`), since `saveEvent` depends on `next/headers`.
- Mutation run: making `eventInput` return the whole object again makes `an edit sends only the editable fields…` fail; restoring it passes.
- Results (2026-11-28): `manage.py test catalog.tests` 10 OK; full backend suite 201 OK; web `npm test` 10 pass; `npm run typecheck` OK; `npm run build` OK.
- Limitation: not exercised in a live browser. Empty title or description, a negative fee and a price or maximum below 1 are also stopped by the inputs' `required`/`min`; a percentage above 100, a bad email or URL and a maximum above a performance's capacity reach the API and show on their field.
