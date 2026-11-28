---
id: 20
type: bug
title: "Event edits save or name the failing field"
parent: epic-price-categories-dashboard
covers: [R1]
after: []
assignee: ""
refined: true
hitl: false
risk: medium
severity: P1
---

# Event edits save or name the failing field

## Description

A venue administrator who edits an existing event in the workspace (title, description, artists, images, service charge, default price, per-order maximum or active flag) and presses save gets «Revisá los campos indicados.». No field is marked and nothing is saved, so an event cannot be edited from the workspace. The save should succeed and show the saved values, and a real validation error should appear on its own field. This is the event-editor twin of story 1.

## Reproduction

Environment: local backend (Django test client), commit `582c9fa`, on 2026-11-28.

1. As a venue administrator, create an event («Noche de música») and one performance.
2. Open the event in the workspace (`/workspace/venues/<venue>/events/<event>`). The page reads the event from its preview endpoint.
3. In «Editar información», change the title to «Noche de música II» and save.

Actual: sending the event as the edit page reads it, with the new title, the API answers `400` with:

```
{"code": "invalid_request", "message": "Revisá los campos indicados.",
 "fields": {"private": "Campo desconocido.", "status": "Campo desconocido.", "venue_id": "Campo desconocido.",
            "id": "Campo desconocido.", "performances": "Campo desconocido.", "publication_status": "Campo desconocido."}}
```

None of those keys is a field of the form, so the editor can only show the general message.

Expected: `200`, the title reads «Noche de música II» after the reload, and no error is shown.

Control: the same PATCH with only the editable keys (`title`, `description`, `fee_kind`, `fee_value`, `default_price_minor`, `max_tickets_per_order`, `artists`, `images`) returns `200` with the new title.

## Cause Hypothesis

Same shape as story 1. The edit page passes the whole event from the preview response to the form as its initial value, and the form sends that whole object as the PATCH body, read-only keys included. The event service rejects every key it does not accept as an unknown field, and the web action shows `fields` only for the form's inputs. Related: the API names artist and image errors per row (`artists.<n>.name`, `images.<n>.url`), while the editor marks only the whole list, so those errors may also reach the editor as a generic failure. Not checked in a browser; the request body was reconstructed from the form's code.

## Acceptance Criteria

1. **An edit from the workspace saves** (R1)
   **Given** an existing event open in the workspace editor
   **When** the administrator changes any of its editable fields, alone or together, and saves
   **Then** the save succeeds and the editor shows the saved values after reload
   **And** the event's publication state and its performances are unchanged.
2. **A validation error appears on its field** (R1)
   **Given** an existing event open in the workspace editor
   **When** the administrator saves an invalid value: an empty title or description, an artist with no name or an invalid email, an invalid image URL, a negative service charge or a percentage above 100, a nonpositive default price, or a per-order maximum of zero or above an existing performance's capacity
   **Then** nothing is saved, and the error appears on that field (for an artist or an image, on its own row), whether the browser's own validation or the API stops it
   **And** when the API stops it, the field is marked invalid with the API's text
   **And** the values the administrator typed stay in the form for correction.
3. **No failure without a cause** (R1)
   **Given** the API rejects a save for a reason that has no field in the form
   **When** the editor receives that rejection
   **Then** the editor states that cause in its message, never only «Revisá los campos indicados.».
4. **Tests cover the condition found and fixed**
   **Given** the backend suite and the web checks (`npm test`)
   **When** they run
   **Then** a test fails on the reproduction above and passes on the fix, for the web save action
   **And** an API-level test covers each invalid case in criterion 2, including the ones the browser normally stops first.
5. **Or: no change is needed, with proof**
   **Given** the reproduction
   **When** it is run on the current code from the workspace
   **Then** the save already succeeds, with the evidence recorded in Notes. This supersedes 1–4.

## Boundaries

- Must not change: creating an event from «Nuevo evento», which starts from an empty form with only editable fields.
- Must not change: event and performance publication, which are separate actions.
- Out: removing or replacing `fee_kind`, `default_price_minor`, `max_tickets_per_order` or the image list (stories 7, 16, 8 and 9). This fix works on the current fields.

## References

- parent — _bmad-output/initiative-ticketera-popular/tickets/epic-price-categories-dashboard/epic-price-categories-dashboard.md, Requirements R1
- sibling — _bmad-output/initiative-ticketera-popular/tickets/epic-price-categories-dashboard/tickets/bug-performance-edits-save-or-name-the-failing-field.md, the same defect on performances
- prd — _bmad-output/planning-artifacts/prds/prd-ticketera-popular-2026-11-10/prd.md, FR-1
- design — _bmad-output/initiative-ticketera-popular/ux-ticketera-popular/EXPERIENCE.md, Accessibility Floor (every form error is associated with its field and preserved values)
- tracker — https://github.com/cultura-del-sur/ticketera-popular/issues/75

## Notes

- Finding (2026-11-28): Found while building story 1 and reproduced with a throwaway Django test, deleted afterwards. The output above is verbatim.
- Decision (2026-11-28, Nico): It builds right after story 1, before stories 16, 7, 8 and 9 change the event editor's fields.
- Decision (2026-11-28, Nico): R1 widens to event edits and this bug covers that part.
