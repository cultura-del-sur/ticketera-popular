---
status: rehearsal-prepared-external-evidence-pending
story: "5.10"
date: 2026-11-26
---

# Story 5.10 — Rehearse First-Event Readiness

## Goal and acceptance criteria

- Rehearse the purchase and door chain: paid order, invitation, email recovery,
  QR, web search, paper list, pending-buyer decision, cash sale, and backfill.
  Record observed results and blockers; never label paid launch ready with a
  critical failure.
- Restore a backup into a staging copy, compare expected orders, tickets, and
  admissions, and record hosting and recovery objectives.
- With El Taller staff and equipment, measure the connected two-second scan
  target, print legibility, pending layout, offline capacity process, and access
  boundaries. Record event dates, owners, and gaps.

## Design and affected files

- Add an executable rehearsal harness that seeds isolated test data and runs
  safe API/service scenarios where practical. Keep evidence in a dated report
  with command output, commit, configuration scope, observed pass/fail, and
  unresolved blockers.
- Add backup/restore runbook and a staging rehearsal script that verifies
  order, ticket, and admission counts and hashes. Do not run a destructive
  restore against production or the developer's active database.
- Create an El Taller field checklist for device, printer, staff roles,
  expected load, and fallback decisions. It is an evidence template until
  staff and dates are available.

## Verification and external dependencies

- Run automated rehearsal against an isolated database and document failures.
  The full paid provider path needs El Taller's Mercado Pago account, webhook
  secret, configured mail, and staging environment, all currently absent.
- The user said a manual app test will happen when the app is ready, followed
  by a test with El Taller personnel. Thus phone/printer, staff, timing, and
  restore evidence cannot be claimed complete now. Keep readiness blocked until
  the dated field and staging evidence exists.

## Evidence recorded so far

- `scripts/rehearse_restore.py` and `docs/first-event-readiness.md` provide a
  safe restore command and the complete field sequence. The local synthetic
  restore on 2026-11-26 matched counts and hashes for order, ticket,
  admission, cash sale, and cash admission; both temporary databases were
  removed. See `evidence/restore-synthetic-local-2026-11-26.json`.
- The local synthetic result proves the restore tooling, not staging recovery.
  Staging, provider, email, devices, staff, event dates, and launch sign-off
  remain pending in the evidence template.
