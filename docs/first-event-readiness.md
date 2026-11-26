# First-event rehearsal and restore evidence

This is a runbook and evidence template. It does **not** certify staging,
Mercado Pago, mail, a printer, a scanner, or El Taller staff. A paid event is
blocked until the critical rows in the dated evidence sheet are observed and
signed by their owners.

## Isolated backup and restore rehearsal

The script `scripts/rehearse_restore.py` takes a consistent PostgreSQL
snapshot, hashes and counts the order, ticket, admission, payment, outbox, and
cash tables that exist, restores a custom-format dump into a **new random
database**, compares the same hashes and counts, writes a JSON report, and
deletes only the database it created. It never restores into an existing
database. The dump is held in an owner-only temporary directory and removed
after the run. No row values, connection strings, passwords, buyer details, or
ticket tokens enter the evidence JSON.

Prerequisites for a real staging rehearsal:

1. Choose a read-only source connection and a separate **isolated** target
   PostgreSQL cluster. The target account needs `CREATEDB` on its maintenance
   database named `postgres`. Keep both DSNs in a secret store and pass them
   as `TICKETERA_REHEARSAL_SOURCE_DSN` and
   `TICKETERA_REHEARSAL_ADMIN_DSN` environment variables. Do not put them in
   a command line, evidence file, shell history, or repository file. Set
   `TICKETERA_REHEARSAL_SOURCE_LABEL` to a non-sensitive environment label.
2. Install compatible `pg_dump` and `pg_restore` clients on the runner.
   Run `src/backend/.venv/bin/python scripts/rehearse_restore.py --evidence
   <new-private-evidence-path>.json`. The evidence path must not already
   exist. A nonzero exit or `result != passed` blocks readiness.
3. Inspect the JSON: every required table must have matching count and
   SHA-256, `cleanup` must say `created-database-dropped`, and elapsed time
   must be recorded against the agreed recovery time objective. Independently
   verify the hosting provider's managed backup retention and restoration
   procedure. This harness does not replace a managed snapshot rehearsal.

For a **local synthetic smoke test only**, set
`TICKETERA_REHEARSAL_ADMIN_DSN` to the local test cluster's `postgres`
maintenance database and run with `--synthetic-local --local-container
ticketera-popular-postgres-1 --evidence <new-path>.json`. It creates a
synthetic source database with fake IDs, restores to another random database,
then deletes both. This proves the harness mechanics locally, not recovery of
the real application or staging data. Never use these flags on production.

If the script exits before a report is written, inspect its exit code and
runner logs for an error class only; do not paste a DSN or raw `pg_dump`
stderr into a ticket. If `cleanup=manual-cleanup-required`, an operator must
identify the generated `ticketera_rehearsal_restore_*` database and remove it
after verifying it was created by that run. Do not drop any other database.

## Rehearsal sequence for El Taller

Record the source commit and environment first. Use a dedicated staging
tenant, named test accounts, test buyer addresses, and test payment mode. Do
not mix paper and digital admission on the same performance; use separate
performances for each branch. Capture request IDs and order/performance IDs,
not secrets or raw QR tokens.

1. Configure a venue, event, performance, sale stages, capacity, admin, artist,
   and assigned door worker. Confirm wrong-venue access is denied.
2. Quote and reserve a paid order, return from Checkout Pro **before** the
   signed webhook, and observe pending status with no valid ticket. Deliver
   and redeliver a signed provider notification; observe one issued ticket
   set and one logical buyer outbox item. Repeat with an expired hold and
   record either safe reacquisition or `paid_unfulfilled` handling.
3. Confirm a full invitation and verify it issues once without payment. Fail
   and retry the mail worker, then recover existing QR/codes from the buyer
   order link and authorized staff lookup.
4. On a digital performance, scan a valid QR and use web lookup by short code
   and buyer name. Observe duplicate, wrong-performance, pending, timeout,
   offline, and revoked-worker outcomes. Measure latency at the expected
   connected load; record sample size, p95, maximum, device, and network.
5. On a separate paper performance, close online sales, print and inspect the
   list, process a pending-buyer decision, and backfill paper attendance.
   Verify late payment results do not silently rewrite the printed snapshot.
6. Record a connected cash sale and admission, then an offline cash sale
   backfill after reconnecting. Inspect actual local date, offline provenance,
   warning on historical over-capacity, idempotent retry, and shared venue/
   artist report and CSV totals. The software does not claim to have made the
   offline admission decision.
7. Reconcile all expected order, ticket, cash, and admission counts. Record
   each failure, owner, corrective action, and a repeat result. Keep launch
   status blocked while any critical chain or restore check fails.

## Launch gate

Use the [evidence template](../_bmad-output/initiative-ticketera-popular/evidence/first-event-rehearsal-template.md)
for actual observations. A row with no observed result is **pending**, not
passed. The decision requires El Taller and technical owners to record exact
event date, hosting provider, backup retention, RPO/RTO, SMTP and Mercado Pago
accounts, QR device/printer, offline capacity procedure, buyer exception
communication, refund authority, and recipient policy. The two-second scan
target and paper legibility require a measured in-person rehearsal. Until
then, `PAYMENTS_LIVE_ENABLED` stays disabled.
