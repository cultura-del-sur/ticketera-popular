---
status: implemented
story: "4.4"
date: 2026-11-26
---

# Story 4.4 — Mark a Performance Rendered

## Goal and acceptance criteria

- Given an active venue administrator reviewing a performance report, a
  deliberate confirmation records one rendered state and timestamp for that
  performance, visible to its venue and assigned artists.
- Given an artist or another venue's administrator, the write is denied and
  the prior state remains visible.
- Given a save failure, the report keeps the prior server state and offers a
  retry. Rendering a performance does not record a transfer or receipt.

## Design and files

- Add nullable `rendered_at` and `rendered_by` to `catalog.Performance` with a
  migration. A catalog service validates the active venue and target event,
  then makes a monotonic, idempotent rendered transition under a row lock.
- Expose a protected command scoped to venue/event/performance. The shared
  sales report from 4.2 includes rendered state and timestamp per performance
  for both admin and artist viewers.
- Add an explicit report control for administrators with a confirmation step,
  success/error return state, and no finance or receipt terminology.

## Verification

- Test admin scope, artist and other-venue denial, idempotency, and shared
  report visibility. Check failure leaves the previous state. Run migrations,
  Django checks, web typecheck/build.

## Dependency

Implement after the 4.2 report contract is committed. Settlement is a human
decision outside this state flag; no money movement is implemented here.

## Result and review

- Added a nullable rendered timestamp and actor on each performance, with a
  protected idempotent command requiring the same performance ID in the
  confirmation body. Future performances cannot be marked. Artists and
  other-venue administrators cannot call it.
- The shared report exposes rendered timestamps to both authorized roles; the
  venue report offers an explicit confirmation control. A failed save keeps
  the prior report state and shows a retry message.
- SQLite `catalog.test_rendition artist_access`: 21 tests passed. Django
  migration check found no changes; Next.js production build and TypeScript
  passed. The UI makes clear that this marker records neither payment nor
  receipt verification.
