---
status: complete
story: "4.3"
date: 2026-11-26
---

# Story 4.3 — Export the same sales evidence

## Goal and acceptance

- Given an authorized event and optional performance/channel filters, when an
  artist or venue administrator exports, then the CSV contains the same
  ticket-level sale date, performance, channel, original price, discount,
  service fee, total, payment outcome, and existing buyer fields as story 4.2.
- Given a narrow screen, the download remains reachable above report rows.
  Summary records reconcile to the shared reporting service's filtered,
  event, and performance totals.
- Given a denied or failed export, no protected data is returned; the web
  route returns to a retryable state. No mutation method or additional buyer
  fields are introduced.

## Design and files

- `backend/artist_access/export.py`: serialize the existing `artist_report`
  or `venue_report` dict to UTF-8 CSV with typed records: `ticket`,
  `total_filtered`, `total_event`, `total_performance`, `adjustment`,
  `payment_exception`, `channel_unavailable`. Amounts stay integer minor units
  to avoid floating point drift. Escape spreadsheet formula prefixes in buyer
  text. Do not include ticket QR or order access tokens.
- `backend/artist_access/export_rest.py` and `urls.py`: read-only export routes
  alongside existing report routes, with the same authorization and filters.
- New Next route handlers proxy authenticated downloads; the two existing
  sales pages add a visible filtered download link and retry message. Shared
  `reporting.py` and `sales-report.tsx` are being edited by story 4.4 and will
  not be changed for this story.
- Tests compare parsed CSV ticket rows and totals with JSON report facts,
  cover both roles, filters, denial, CSV injection, and missing data retry.

## Verification

`TICKETERA_TEST_SQLITE=1 uv run python manage.py test artist_access`,
`npm run build`, and `git diff --check`. Avoid PostgreSQL while other stories
use its test database.

## Result and review

- Added authenticated CSV routes for artist and venue report scopes. They
  call the same `reporting.artist_report` and `reporting.venue_report` as the
  JSON UI, with the same filters and error codes. Exports are GET-only,
  `no-store`, UTF-8 with BOM, and downloaded through same-origin web routes.
- CSV has explicit row types and integer-cent columns. Ticket rows reconcile
  exactly with filtered totals; unfiltered event/performance totals, provider
  adjustments, payment exceptions, and unavailable cash channel are marked
  separately so they are not counted as ticket sales. Buyer text is protected
  against spreadsheet formula interpretation.
- Both report pages show a download link above the rows and a retry message
  if the proxy cannot obtain the CSV. No changes were made to shared
  `reporting.py` or `sales-report.tsx` while story 4.4 edits them.
- Verification: all 17 `artist_access` SQLite tests passed, including 5 new
  export tests; `npm run typecheck` and `npm run build` passed; `git diff
  --check` passed. No PostgreSQL test run.
- Review: unknown and unrelated events return the same denial; a revoked
  artist cannot export; POST is rejected; inconsistent issued-ticket counts
  return a retryable 503; QR and order access tokens are absent from CSV.
