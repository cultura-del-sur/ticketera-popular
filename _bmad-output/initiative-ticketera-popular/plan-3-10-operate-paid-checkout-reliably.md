---
status: implemented-pending-external-gates
story: "3.10"
date: 2026-11-26
---

# Story 3.10 — Operate paid checkout reliably

## Goal and acceptance

- Given distinct staging/production environments, when API, web, and durable
  worker are deployed, then each has separate database, credentials, secrets,
  backups, media, and payment destination configuration.
- Given a payment, fulfillment, or worker failure, when operators inspect
  logs, then a correlation ID and safe state can support retry/reconciliation
  without buyer identity or secrets in logs.
- Given a staging rehearsal, when webhook and mail retries occur, then one
  ticket set and one logical notification per recipient remain. Production
  payment enablement requires resolved provider path, paid-unfulfilled,
  refund/chargeback, recipients, and buyer-data retention decisions.

## Implementable work in this repository

- Add reproducible API/web container builds and a deploy Compose template
  driven only by external environment/secret files and an external managed
  PostgreSQL connection. No real credentials or persistent DB/media service
  will be bundled into the app deployment template.
- Add API liveness/readiness probes and a request correlation middleware that
  emits structured, minimal request events (route pattern, method, status,
  duration, request ID; no body, query, raw path, buyer fields, tokens, or
  secret values). The request ID is returned to clients and bounded/validated.
- Harden non-debug configuration with explicit `DATABASE_URL`/TLS requirements,
  trusted HTTPS origin/cookie settings, and payment environment gates while
  preserving local SQLite and Compose development behavior. Add a deployment
  preflight command that checks configuration without printing secret values.
- Add an operator runbook in `docs/` covering migrations, health, database
  backup/restore responsibility, separate secret stores and payment destination
  records, replay/reconcile paths, and the staging rehearsal evidence to collect.
  Update README with a short link and local verification commands.
- Add focused tests for health endpoints, request ID/log redaction, and
  preflight refusal of unsafe production configuration. Check container
  builds if available. No edits to payments/outbox/mail while story 3.9 runs.

## Dependencies and gates

The durable mail worker command and its retry behavior arrived from story 3.9;
the deployment template runs `python manage.py deliver_notifications` as a
separate process. Managed PostgreSQL, durable media, backups, secret stores,
staging/prod accounts, real webhooks, and the provider rehearsal are external
infrastructure, unavailable in this repository. Do not mark these AC as
verified locally or enable production payments. El Taller must decide the
operational policy items listed in the story before live checkout.

## Implemented and reviewed

- Added API/web Dockerfiles, pinned API process server, static-asset serving,
  separate worker process in `deploy/compose.yaml`, example environment field
  lists, and `.dockerignore` rules. API/web ports bind to loopback for an
  external HTTPS ingress; the database is external and must use
  `sslmode=verify-full`. Images carry no environment secrets.
- Added liveness/readiness endpoints, a UUID request correlation header,
  structured safe request logs, and configured story 3.9 worker logs. Request
  logs omit body, query, headers, buyer fields, access tokens, and credentials;
  known UUID resource IDs and a webhook provider-ID hash aid reconciliation.
  Removed Gunicorn's raw access log to prevent query-string leakage.
- Added startup restrictions and `deploy_preflight` for environment, secret,
  TLS, payment, and mail configuration. A separate runbook describes deploy,
  backup/restore responsibilities, recovery, and production gates.
- Verification: 6 `config` SQLite tests passed; Django `check` passed; API
  and web Docker builds passed; Compose configuration parsed with example
  field lists; staging preflight passed with synthetic safe values; API
  container returned HTTP 200 from `/health/live/` with `X-Request-ID` and
  logged only the route pattern when given a private query string; web
  container served `/` through its login redirect; `git diff --check` passed.

## External acceptance evidence still required

- No managed staging/production PostgreSQL, backup/restore job, secret store,
  durable media service, HTTPS ingress, or SMTP account was provisioned here.
- No staging Mercado Pago Orders payment/webhook replay or mail retry was run
  against a real provider and SMTP transport. Story 3.9 supplies a durable
  worker and tests; this does not replace the rehearsal.
- El Taller/architecture have not recorded the operating decisions for
  paid-unfulfilled cases, refunds/chargebacks/deductions, notification
  recipients, and buyer-data retention. `PAYMENTS_LIVE_ENABLED` must remain
  off until those decisions and the rehearsal are accepted.
