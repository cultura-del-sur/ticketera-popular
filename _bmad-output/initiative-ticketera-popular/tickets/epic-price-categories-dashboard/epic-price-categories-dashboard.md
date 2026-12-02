---
type: epic
title: "Venues price performances by category with a fixed ARS charge and manage events from a dashboard"
parent: initiative-ticketera-popular
covers: []
sources:
  - _bmad-output/planning-artifacts/sprint-change-proposal-2026-11-27.md
  - _bmad-output/initiative-ticketera-popular/change-request-ui-review-2026-11-27.md
  - _bmad-output/planning-artifacts/prds/prd-ticketera-popular-2026-11-10/prd.md
companions:
  - _bmad-output/initiative-ticketera-popular/architecture-ticketera-popular/architecture-ticketera-popular.md
  - _bmad-output/initiative-ticketera-popular/ux-ticketera-popular/DESIGN.md
  - _bmad-output/initiative-ticketera-popular/ux-ticketera-popular/EXPERIENCE.md
after: []
refined: true
risk: high
---

# Venues price performances by category with a fixed ARS charge and manage events from a dashboard

## Description

Epic 6 of Ticketera Popular moves the delivered Epics 1–5 forward to the pricing and operating model approved in the UI review of 2026-11-27: named price categories sharing each performance's capacity, a fixed ARS service charge with a platform default, ARS Decimal amounts, an optional sales opening instead of sales stages, platform-wide configuration, superuser reach, a dashboard-style management UI, a public event grid, single-image upload, and one bug fix. Built work changes through forward migrations only; presales are redesigned later.

## Outcome

El Taller's administrators price and sell a performance in General and Jubilados categories with a fixed «Cargo de servicio», and the success criteria of the sprint change proposal §5 hold on the deployed product.

## Requirements

R1 (scp 6.1; widened 2026-11-28): Editing an existing event's fields or a performance's date, capacity, or categories saves and shows the saved values; an invalid edit returns field errors, each shown on its field, never a generic failure.
R2 (prd FR-20 new; scp D6): Superusers maintain typed key/value settings with unique UPPER_SNAKE_CASE keys in Django Admin; no other account can view or change them and there is no REST write; services read `DEFAULT_SERVICE_CHARGE` and `MAX_TICKETS_PER_ORDER` through one typed accessor that falls back to a documented code default with a logged warning when a key is missing.
R3 (scp 6.3): Every monetary amount is stored, serialized, entered and shown as ARS with two decimals (decimal strings in the API, Argentine separators in web and mobile); one ROUND_HALF_UP helper quantizes every calculation; amounts sent to Mercado Pago equal stored totals; existing values convert with report and CSV totals unchanged.
R4 (prd FR-4 rev., FR-7; scp D4): Sales stages no longer exist anywhere in the product; a performance may have an optional sales opening time, and its availability is not yet open, available, exhausted, or closed — never paused; presale copy is gone.
R5 (arch AD-3, AD-5 rev.; scp D1): Checkout and late payment approval lock only performance capacity and coupon uses, and concurrent checkout never exceeds capacity.
R6 (prd FR-2, FR-4 rev.; scp D1): A performance has one or more price categories, each with a non-empty name unique within it, an ARS amount above zero and a display order, all sharing its capacity; saving none is refused with a field error; a category with sold tickets can be renamed or repriced for future sales but not deleted, and sold lines keep their snapshot.
R7 (prd FR-2 rev.): An event's default price configuration (category names and amounts) generates the categories of each new performance; changing it never rewrites existing performances.
R8 (prd FR-5 rev., FR-7, FR-8, FR-9; scp D3): An order may combine categories of one performance; its total quantity is between 1 and `MAX_TICKETS_PER_ORDER` and within remaining capacity; each order line keeps the category name, unit price, quantity, discount and fee as sold; each ticket belongs to its line.
R9 (prd pricing policy, FR-10): A coupon discounts each ticket on its own category price; a fixed discount floors at zero per ticket; a partial coupon never reduces the service charge; a 100% invitation waives price and charge and skips payment.
R10 (prd FR-7, FR-9, FR-12): The price breakdown, confirmation email, order status, sales report and CSV export show one line per category, then discount, then service charge, then total, consistent with each other.
R11 (prd pricing policy rev.; scp D2): Each event has a fixed ARS per-ticket service charge, prefilled from `DEFAULT_SERVICE_CHARGE` and editable; there is no percentage option; a later default change leaves existing events and sold orders unchanged; offers and checkout show it right after the ticket price as «Cargo de servicio».
R12 (prd FR-5 rev.; scp D6): The per-order ticket limit comes only from `MAX_TICKETS_PER_ORDER`; no event carries its own; the buyer sees the platform maximum and an over-limit request names it.
R13 (prd FR-1 rev.; arch AD-9 rev.): An event has at most one image, uploaded from the editor (JPEG, PNG or WebP, size-limited, alt text required); replacing it deletes the previous file; staging and production store it in an S3-compatible bucket and development on the local filesystem, chosen by environment; public pages show it with its alt text and keep a non-blocking fallback.
R14 (prd FR-19 rev.; scp D7): A superuser sees and manages every venue and its events without a membership; venue admins, artists and door staff stay scoped as before.
R15 (scp 6.11): The workspace and venue selection state the user's role per venue in text (Superadmin, Administración del espacio, Artista, Puerta).
R16 (scp 6.12): A venue's event list is a table of title, next performance, number of performances, publication state, and tickets sold over capacity, filterable by title, publication state and upcoming or past, with filters kept in the URL and labeled row summaries on narrow screens.
R17 (scp 6.13): The event editor has the dashboard layout: title and publication status as header, section tabs directly beneath, with UX-DR18 unsaved-change and field-error behavior kept.
R18 (scp 6.14): The public venue page lists events as a responsive card grid (one column on narrow phones, more on wider screens) with image, title and next performance, in the existing provisional order.
R19 (scp 6.15): An artist row being added can be cancelled without saving, and the hide actions for events and performances read «Despublicar».

## Constraints

- C1 (scp §3): Delivered work changes through forward migrations, never git reverts; migrations are tested on demo fixtures, and historical sales need not be preserved (scp D5).
- C2 (arch AD-9): Bucket credentials and every secret stay outside source, in the deploy environment.
- C3 (scp §5): No reference to `SalesStage`, `*_minor`, `fee_kind`, or `max_tickets_per_order` remains in `src/` outside migrations.
- C4 (scp §3): The PostgreSQL race suite stays green in every story that touches checkout or reconciliation.

## Done when

- The success criteria in scp §5 hold: an order mixing two categories quotes, reserves, pays or redeems, issues tickets, emails, reports and exports with consistent line amounts.
- A superuser changes `DEFAULT_SERVICE_CHARGE` and `MAX_TICKETS_PER_ORDER` in Django Admin and new events and orders reflect them; non-superusers cannot reach them.
- An event image uploads to the bucket in staging and to the filesystem locally.
- The full backend suite, `npm run typecheck`, and `npm run build` pass, and the story 5.10 automated rehearsal passes again.

## Boundaries

- Out: timed presales (Backlog 6.B1, GitHub Project card «POSPUESTO: Preventas / etapas de venta»).
- Out: artist profile assignable to users (Backlog 6.B2, card «POSPUESTO: Perfil Artist asignable a users»; open questions in `forge-artist-profile/.memlog.md`).
- Out: multiple zones and numbered seating (prd OQ-3 stays open for them).
- Touch point: PRD, architecture and UX documents — the edits in scp §4.2–§4.4; owners: John / Winston / Sally, not stories of this epic.
- Touch point: `AGENTS.md` refresh — owner: `bmad-project-context`.
- Must not change: admission logic of Epic 5 (validate and admit once, paper and cash flows) beyond amount types.

## References

- parent — _bmad-output/initiative-ticketera-popular/initiative-ticketera-popular.md
- change — _bmad-output/planning-artifacts/sprint-change-proposal-2026-11-27.md, §1 decisions D1–D7, §4.1, §5
- prd — _bmad-output/planning-artifacts/prds/prd-ticketera-popular-2026-11-10/prd.md, FR-1, FR-2, FR-4, FR-5, FR-7, FR-19, pricing policy (edits pending per scp §4.2)
- architecture — _bmad-output/initiative-ticketera-popular/architecture-ticketera-popular/architecture-ticketera-popular.md, AD-2, AD-3, AD-5, AD-6, AD-9 (edits and AD-12 pending per scp §4.3)
- design — _bmad-output/initiative-ticketera-popular/ux-ticketera-popular/DESIGN.md, `offer-card`, `price-breakdown` (edits pending per scp §4.4)
- design — _bmad-output/initiative-ticketera-popular/ux-ticketera-popular/EXPERIENCE.md, surfaces and states (edits pending per scp §4.4)
- epics — _bmad-output/planning-artifacts/epics.md, Epics 1–5 as delivered; Story 2.3 superseded

## Notes

- Decision (2026-11-28, Nico): Epics 1–5 stay in `planning-artifacts/epics.md` (v6 format, delivered); the v7 ticket tree starts at Epic 6, with id 6 kept from the proposal.
- Decision (2026-11-28, Nico): Story 6.5 splits in two — categories per performance (5) and the event default price configuration (16) — one per GitHub card.
- Decision (2026-11-28, Nico): Story 6.15 splits in two — cancel an artist row (15) and «Despublicar» (17) — and the performance action is renamed too.
- Decision (2026-11-28, Nico): Stories 6.2 and 6.8 stay separate; the 6.8 card title is corrected from «Django settings» to the global configuration.
- Decision (2026-11-28): Build order follows scp §5. Tracer bullet is story 1 (performance PATCH fix, API and web action); the slicing rule would open with a thin category sale end to end, but the approved order converts amounts to Decimal before categories so migrations are written once.
- Decision (2026-11-28): The dashboard editor (13) comes after every story that adds or removes editor fields, so the layout is rebuilt once on the final fields.
- Decision (2026-11-28): Story 2.3 *Schedule Performance Sales Stages* is superseded by 4, 5 and Backlog 6.B1.
- Decision (2026-11-28): Stories 15 and 17 wait on 9 because they edit the same editor files as the field stories; they still land before 13.
- Decision (2026-11-28): Story 12 waits on 10 because both change venue-scoped event listing.
- Decision (2026-11-28): The rehearsal rerun (19) runs right after the pricing core (6), as scp §5 asks; the refactor sweep (18) runs it again.
- Decision (2026-11-28, Nico): Stories 12 and 13 wait until Sally adds the event-table and dashboard editor header sketches to DESIGN.md (scp §5); each entry carries that as its `unknown`.
- Decision (2026-11-28, Nico): Deploying to staging and production is outside this epic; Done when holds on the built product, and production delivery is scheduled separately.
- Assumption: The event image size limit is 5 MB until the user sets another (story 9).
- Decision (2026-11-28, Nico): R1 widens to event edits; bug 20 covers that part, found while building story 1.
- Decision (2026-11-28, Nico): Bug 20 builds right after story 1, before stories 16, 7, 8 and 9 change the event editor's fields.
- Finding (2026-11-28): Story 1 reproduced the performance PATCH failure and found its cause: the edit form sends the performance's read-only keys and the API rejects them as unknown fields. The proposal's candidate causes were ruled out.
