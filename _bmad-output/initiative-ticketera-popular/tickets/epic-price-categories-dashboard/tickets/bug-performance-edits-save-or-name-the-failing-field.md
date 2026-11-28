---
id: 1
type: bug
title: "Performance edits save or name the failing field"
parent: epic-price-categories-dashboard
covers: [R1]
after: []
assignee: ""
refined: true
hitl: false
risk: medium
severity: P1
---

# Performance edits save or name the failing field

## Description

A venue administrator who edits an existing performance's date, capacity or price and presses «Guardar cambios» always gets «Revisá los campos indicados.». No field is marked and nothing is saved, so a performance cannot be edited from the workspace at all. The save should succeed and show the saved values, and a real validation error should appear on its own field. This story covers the date, capacity and price part of R1; story 5 covers category edits.

## Reproduction

Environment: local backend (Django test client) and the web workspace, commit `86b5028`, on 2026-11-28.

1. As a venue administrator, create an event and a performance (2026-12-20 21:00, capacity 80, base price 500000).
2. Open the performance in the workspace (`/workspace/venues/<venue>/events/<event>/performances/<performance>`).
3. In «Editar datos», change the capacity to 90 and press «Guardar cambios».

Actual: the API answers `400` with:

```
{"code": "invalid_request", "message": "Revisá los campos indicados.",
 "fields": {"id": "Campo desconocido.", "event_id": "Campo desconocido.", "starts_at": "Campo desconocido.",
            "status": "Campo desconocido.", "venue_timezone": "Campo desconocido.", "publication_status": "Campo desconocido."}}
```

The editor shows only the general message, because none of those keys is a field of the form.

Expected: `200`, the capacity reads 90 after the reload, and no error is shown.

Control: the same PATCH with only `starts_at_local`, `capacity` and `base_price_minor` returns `200` with capacity 90.

## Cause Hypothesis

The edit page passes the full performance as read from the API to the form as its initial value. The form then sends that whole object as the PATCH body, including the read-only keys the API returns. The performance service accepts only `starts_at_local`, `capacity` and `base_price_minor`, and it rejects every other key as an unknown field. The web action shows `fields` only for the three form inputs. So the rejection arrives as a generic failure with no visible cause.

## Acceptance Criteria

1. **An edit from the workspace saves** (R1)
   **Given** an existing performance open in the workspace editor
   **When** the administrator changes its date, capacity or price, alone or together, and saves
   **Then** the save succeeds and the editor shows the saved values after reload
   **And** the performance's publication state and the other performances of the event are unchanged.
2. **A validation error appears on its field** (R1)
   **Given** an existing performance open in the workspace editor
   **When** the administrator saves an invalid value: a capacity of zero, a capacity below the event's per-order maximum, a nonpositive price, or an empty or malformed date
   **Then** nothing is saved, and the error appears on that field, whether the browser's own validation or the API stops it
   **And** when the API stops it, the field is marked invalid with the API's text
   **And** the values the administrator typed stay in the form for correction.
3. **No failure without a cause** (R1)
   **Given** the API rejects a save for a reason that has no field in the form
   **When** the editor receives that rejection
   **Then** the editor states that cause in its message, never only «Revisá los campos indicados.».
4. **Tests cover the condition found and fixed**
   **Given** the backend suite and the web checks
   **When** they run
   **Then** a test fails on the reproduction above and passes on the fix, at API level and for the web save action
   **And** an API-level test covers each invalid case in criterion 2, including the ones the browser normally stops first.
5. **Or: no change is needed, with proof**
   **Given** the reproduction
   **When** it is run on the current code
   **Then** the save already succeeds, with the evidence recorded in Notes. This supersedes 1–4.

## Boundaries

- Must not change: creating a performance from «Nueva función», which already sends only the three form fields.
- Must not change: performance publication, door mode, paper and cash pages, which are separate actions.
- Out: price categories (story 5) and removing `base_price_minor` or the per-order maximum (stories 5 and 8). This fix works on the current fields.

## References

- parent — _bmad-output/initiative-ticketera-popular/tickets/epic-price-categories-dashboard/epic-price-categories-dashboard.md, Requirements R1
- change — _bmad-output/planning-artifacts/sprint-change-proposal-2026-11-27.md, §4.1 Story 6.1
- design — _bmad-output/initiative-ticketera-popular/ux-ticketera-popular/EXPERIENCE.md, Accessibility Floor (every form error is associated with its field and preserved values)
- tracker — https://github.com/cultura-del-sur/ticketera-popular/issues/69

## Notes

- Decision (2026-11-28, Nico): Criterion 2 holds when the browser's own validation stops a case on its field; an API-level test still proves every case.
- Finding (2026-11-28): The proposal's candidate causes were checked. The `capacity < max_tickets_per_order` rule is a valid field error that the form already shows on «Capacidad». `starts_at_local` round-trips correctly. Neither causes the failure.
- Reproduced on 2026-11-28 with a throwaway Django test, deleted afterwards. The output above is verbatim.
