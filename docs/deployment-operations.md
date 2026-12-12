# Deployment and payment operations

This is a deployment template and runbook, not evidence that staging or
production infrastructure exists. Do not enable production payments until the
external gates below have signed evidence.

## Separate environments

Run `deploy/compose.yaml` independently for staging and production, with a
different image tag, host, managed PostgreSQL instance/database, secret store,
SMTP credentials, Mercado Pago credential references, and backup schedule for
each. The template contains API, web, and durable mail worker processes; it
does **not** create a database or persist uploaded media. Event images require
the configured durable S3-compatible bucket in staging and production, with a
tested backup/retention policy before use in a live event. Never use
container-local files as an event's media store.

Keep real environment files outside the repository with owner-only access.
Start from `deploy/api.env.example` and `deploy/web.env.example` as field
lists, never as live secrets. `DATABASE_URL` must use PostgreSQL and
`sslmode=verify-full`; percent-encode reserved characters in credentials and
provide the managed provider's trusted CA certificate where required. Web
receives only its public HTTPS `API_BASE_URL`. API and worker share backend
configuration, including SMTP and payment credential references. Venue
`PaymentDestination` rows must be provisioned and verified separately in each
database; staging uses `PAYMENT_ENV=test` and production uses
`PAYMENT_ENV=production`. A venue is not payment-ready until its configured
seller identity and credential fingerprint verify in that environment.

The Compose template binds API/web ports to `127.0.0.1`. Put a trusted HTTPS
ingress in front of both, forward the validated scheme as
`X-Forwarded-Proto: https`, restrict direct access to container ports, and set
`DJANGO_HTTPS_AT_INGRESS=1` only after that boundary is confirmed. The public
API must be reachable by the web server at `API_BASE_URL`, because server
actions use that origin for CSRF. Configure DNS/hosts and
`DJANGO_CSRF_TRUSTED_ORIGINS` for that public HTTPS API. The ingress must allow
Mercado Pago webhook POSTs to `/api/v1/public/payments/mercadopago/webhook/`.

## Deploy sequence

From the repository root, with `TICKETERA_API_ENV_FILE` and
`TICKETERA_WEB_ENV_FILE` set to absolute paths outside Git:

1. Build tagged images: `docker compose -f deploy/compose.yaml build`.
2. Check configuration without printing secrets:
   `docker compose -f deploy/compose.yaml run --rm api python manage.py deploy_preflight --check-db`.
   For the worker, include `--require-mail`. This checks configuration and
   connectivity, not the external backup or policy gates.
3. Take/verify a managed database snapshot. Apply migrations once with
   `docker compose -f deploy/compose.yaml run --rm api python manage.py migrate --noinput`.
4. Start services with `docker compose -f deploy/compose.yaml up -d` and
   inspect `/health/live/` (process) and `/health/ready/` (database). The
   worker uses `python manage.py deliver_notifications`; its outbox table is
the durable queue, so process restarts must retain database state.
5. Confirm ingress TLS, CSRF/session flows, seller verification, webhook
   delivery, and worker health before opening sales. Record image digest,
   migration level, environment, and rehearsal evidence.

Use a managed PostgreSQL backup schedule and retention policy outside this
repository. Periodically restore a snapshot into an isolated database and
verify ticket/order/outbox counts. No backup or restore is performed by
Compose. A failed restore test blocks production readiness.

## Event image recovery

Event images use the configured default Django storage: local media in development
and the private S3-compatible bucket in staging and production. Run
`python manage.py reconcile_event_images` every hour in each environment, with the scheduler of the chosen hosting
provider, using the API image and the same database and bucket variables. Monitor command failures and the count of
`catalog_pendingimagedeletion` rows. A failed post-commit deletion stays in that
table until the command succeeds. An upload whose database transaction rolls
back has no row to record it, so the command scans the `events/` prefix and
removes unreferenced objects older than 24 hours. Keep the grace period longer
than the longest image transaction; it can be changed with `--grace-hours`.
The command is safe to rerun. Configure this recurring job before accepting
uploads in staging or production, and verify both a rollback orphan and a
failed delete against the real bucket once its credentials are available.
If any individual object cannot be deleted, the command continues with the
remaining objects and exits unsuccessfully so the cron monitor can alert.

## Inspecting failures safely

API responses carry `X-Request-ID`. Structured request logs include that ID,
method, route pattern, status, duration, and UUID resource IDs for known order,
event, performance, and venue routes. The webhook log also includes a short
SHA-256 hash of its provider order ID for matching a known provider record.
Logs omit request body, query string, buyer name/email, QR/access tokens,
authorization headers, and credential values. Retain logs in an external
restricted store with a written retention period; do not add raw HTTP capture.

For a failed payment or fulfillment, use the order UUID to inspect the
authorized order/payment state and the venue's payment-exception list. Retry
through the existing idempotent reconciliation route, not a new order. For
notification failures, inspect the durable outbox item and its retry state;
story 3.9's worker/retry route owns delivery. A `paid_unfulfilled` order is an
operator case, never a ticket to admit automatically. A refund/chargeback is
recorded as a separate provider adjustment; it does not silently rewrite
original sale amounts or ticket validity.

## Gates before production payments

- Separate staging/production managed PostgreSQL, backups with successful
  restore, secret stores, SMTP accounts, payment credentials, and durable
  media policy are provisioned and recorded.
- Staging rehearsal uses the configured Mercado Pago **Orders** API and a
  verified test seller. Redeliver the same signed webhook and retry mail;
  observe one issued ticket set and one logical outbox item per recipient.
- Rehearse an expired hold that becomes `paid_unfulfilled` and its buyer and
  operator response. Rehearse refund and chargeback observations; verify
  original sale figures and ticket status stay unchanged.
- El Taller and architecture decide who handles/refunds paid-unfulfilled
  cases, refund/chargeback and processor-deduction accounting, notification
  recipients, and buyer-data retention before production credentials are
  enabled. Record decision owner/date and review at a real-event readiness
  meeting. Set `LIVE_PAYMENT_DECISIONS_APPROVED=1` only after these decisions
  and the staging evidence are accepted.

The repository can verify code paths and container builds. It cannot verify
the actual managed services, backups, secret separation, provider delivery,
or live rehearsal without those environments. Keep
`PAYMENTS_LIVE_ENABLED=0` until every gate is met.
