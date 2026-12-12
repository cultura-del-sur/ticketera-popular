---
type: initiative
title: Ticketera Popular
parent: none
---

# Ticketera Popular

## Description

Ticketera Popular lets community-run, independent cultural spaces publish events, sell and issue tickets, share sales evidence with artists, and admit attendees at the door. Product intent is in the PRD; Epics 1–5 are delivered as written in `planning-artifacts/epics.md`, and Epic 6 carries the change approved in the sprint change proposal of 2026-11-27.

## References

- prd — _bmad-output/planning-artifacts/prds/prd-ticketera-popular-2026-11-10/prd.md
- brief — _bmad-output/planning-artifacts/briefs/brief-ticketera-popular-2026-11-09/brief.md
- epics — _bmad-output/planning-artifacts/epics.md, Epics 1–5 (delivered)
- change — _bmad-output/planning-artifacts/sprint-change-proposal-2026-11-27.md
- architecture — _bmad-output/initiative-ticketera-popular/architecture-ticketera-popular/architecture-ticketera-popular.md
- design — _bmad-output/initiative-ticketera-popular/ux-ticketera-popular/

## Notes

- Decision (2026-11-28, Nico): Epics 1–5 stay in `planning-artifacts/epics.md` (v6 format, delivered); the v7 ticket tree starts with Epic 6 (`tickets/epic-price-categories-dashboard/`). The tracker is GitHub Project #3; the ticket store is the repo.
- Decision (2026-11-28, Nico): The UI review change (sprint change proposal 2026-11-27, D1–D7) is replanned as Epic 6; delivered work changes forward through migrations, and Story 2.3 is superseded.
- Decision (2026-11-28, Nico): Local and staging data are test data only; there is no real data before production, so data migrations need no release note for existing records.
- Decision (2026-11-30, Nico): The product is named CPIKA (slang for "this is going to be great", and it evokes punching tickets). The code still says Ticketera Popular until a rename is requested.
- Decision (2026-12-12, Nico): The Claude/Codex coordination protocol (`coordinacion.md`, `division-tareas-claude-codex.md`, locks and log) is retired; it served one unsupervised parallel session. Story status and assignee live in the ticket tree and GitHub Project #3.
- Decision (2026-12-12, Nico): Railway was never chosen as an infrastructure provider; references that named it were removed. Hosting and the S3-compatible storage provider remain open until launch (PRD OQ-8, architecture «Before launch commitment»).
- Open question: The initiative's Requirements are not yet derived from the PRD into this file; until then Epic 6 cites source sections directly.
