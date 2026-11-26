---
status: pending-printer-validation
story: "5.5"
date: 2026-11-26
---

# Story 5.5 — Close Online Sales and Prepare Paper Admission

## Goal and acceptance

- Given a performance without a digital admission lock, the venue administrator inspects unresolved payment attempts and explicitly confirms closure for the named performance. New quotes, reservations and first payment attempts stop; existing attempts, holds and provider reconciliation remain recorded.
- Given closure, an explicit print confirmation creates one immutable paper snapshot and locks paper mode. It records event, venue, performance start, generation time and snapshot status. Issued tickets and unresolved payment attempts are separate labeled sections with room for handwritten marks.
- A digital admission after paper selection and a paper lock after digital admission are denied. Existing admission/payment facts are preserved.
- Actual printer legibility and control-free output require the agreed manual rehearsal.

## Design

- Extend `door_access.DoorControl` with `online_sales_closed_at` and `closed_by`. Default remains digital but unlocked. Closing sales is idempotent and does not select an admission mode. Confirming print later selects and locks paper atomically, unless a digital admission occurred in between.
- Add `PaperSnapshot` one-to-one with Performance. Its JSON payload freezes minimal buyer names, short codes, order/attempt references and snapshot metadata. Reprints use the same record; live payment changes never silently rewrite it.
- Services provide pending preview, close, create/get snapshot under Performance lock and venue admin scope. REST adapters require confirmation body with the performance UUID. Next workspace has an inspect/close/print flow and print-only page without interactive controls.
- Pricing and public availability return closed, checkout reservation rejects under Performance lock, and payment start rejects creating a new attempt after closure while allowing an already created attempt to continue. Provider reconciliation remains unchanged.

## Verification

- Service/API tests for venue scope, preview, close, quote/availability/reservation/payment-start gates, existing attempt preservation, digital/paper mode conflicts, immutable snapshot and separation of sections.
- PostgreSQL race for closure against reservation or admission if needed; print CSS inspection and web build/typecheck.
- Hardware print rehearsal remains pending. No re-open command is added: reopening after a paper decision requires an explicit future operational policy.

Completed: PostgreSQL `manage.py test door_access pricing checkout payments catalog` passed 114/114, including print-versus-digital-admission and reservation races from earlier stories; `makemigrations --check --dry-run` found no changes; `npm run typecheck` and `npm run build` passed. A final assertion that public availability reports `closed` was added after the broad suite and is covered by the focused paper test. Physical printer legibility remains pending.
