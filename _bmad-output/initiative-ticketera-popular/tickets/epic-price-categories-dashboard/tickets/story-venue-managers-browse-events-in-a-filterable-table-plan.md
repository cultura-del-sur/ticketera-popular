---
title: 'Venue managers browse events in a filterable table'
type: feature
ticket: 12
assignee: "limonrojo-nm"
created: '2026-11-30'
status: built
baseline_revision: 'de880e0a26d4e8db0d27cd683fa34f8515b28b64'
route: full
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context: []
warnings: [oversized]
deferred: []
---

GitHub #59 · branch `feat/6-12-events-filterable-table` (stacked on #84, `feat/dashboard-hud-redesign`) · covers R16 (scp 6.12). Unblocked 2026-11-30: Nico approved the `event-table` sketch of PR #83 (branch `origin/docs/6-12-6-13-design-sketches`, `DESIGN.md` § `event-table` and `mockups/event-table.html`) and its 14 assumptions.

<intent-contract>

## Intent

**Problem:** The workspace event list is a card list with a raw status and no summary; venue managers cannot see the next performance, how many performances, or sold over capacity, nor narrow the list.

**Approach:** The venue's event list endpoint adds per-event summary fields (performance count, next and last start, sold, capacity) computed with subqueries, and accepts `q`, `status` and `period` filters; the web page renders the approved `event-table` (table ≥ 640 px, labeled `ul`/`dl` summaries below) with filters kept in the URL as `q`, `estado`, `periodo`, styled with the HUD tokens.

## Boundaries & Constraints

**Always:** Access stays `access.services.selected_venue` (active Superadmin or venue-admin membership, active venue in session); counts come from querysets with `Subquery`/`Count`, never one query per event; «Vendidas» = tickets of `issued` orders (online and invitations) + cash admissions, over the sum of every performance's capacity; «Próximos» = an event with a performance whose `starts_at` is after now, or with no performances; «Pasados» = performances exist and all have started; fixed order: upcoming by next start ascending, then without performances (newest created first), then past by last start descending; search ignores case and accents; Rioplatense Spanish copy with accents; no horizontal scroll at 375 px; filters work as a plain GET form.

**Never:** Migrations anywhere (Codex holds the `catalog`/`pricing`/`checkout`/`payments`/`coupons` lock); edits to `event_data`, `event-form.tsx`, `event-payload.ts` or `new/page.tsx` (#82 edits them); edits to Codex branches #81/#82; changes to `hud.css` rules owned by #84 (new rules live in a component CSS using its tokens); column sorting or pagination; showing money.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| No filters | `GET …/events/` | All venue events in fixed order, each with summary fields; header `X-Total-Count` = venue total | — |
| Combined filters | `?status=public&period=upcoming&q=gran` | Only public, upcoming events whose title contains «gran» ignoring case/accents | — |
| Bad filter value | `?status=publicado` or `?period=soon` | 400 `invalid_request` with `fields.status` / `fields.period` | Web shows filter error alert and keeps values |
| Unknown URL value in web | `?estado=xyz` | Treated as «Todos» (no API param) | — |
| Event without performances | 0 performances | «Sin funciones», `0 / 0`, counts as upcoming | — |
| All performances started | last start in past | «Sin próximas · última vie 14 nov», period past | — |
| Artist / door / other venue / anonymous | not venue admin or superuser | 403 (anonymous 403/401) | Web: «No tenés acceso a estos eventos.» + «Mis espacios» |
| Zero events in venue | total 0 | «Todavía no hay eventos en este espacio.» + «Crear evento», no filters | — |
| Filters hide all | total > 0, result 0 | «Ningún evento coincide con estos filtros.» + «Limpiar filtros» | — |

</intent-contract>

## Code Map

- Approved sketch (not on this branch): `git show origin/docs/6-12-6-13-design-sketches:_bmad-output/initiative-ticketera-popular/ux-ticketera-popular/DESIGN.md` § `event-table` (anatomy, columns, filters, states, narrow screens, a11y, copy) and the same ref for `…/ux-ticketera-popular/mockups/event-table.html`. Follow its copy verbatim; the accepted assumptions are in the Intent above. Context line «<Espacio> · <rol>» uses `roleText`. The «Cargando» state goes in a `loading.tsx` next to `page.tsx`.
- HUD look: mono uppercase labels (`var(--hud-mono)`, 11px, `.12em`, uppercase) for `th`, `dt`, filter labels and the count; «Vendidas» shows a segmented bar (`repeating-linear-gradient` with `--accent`, decorative, `aria-hidden`); bracket corners on the table frame and filter bar like the `.sales-filters` rule in `hud.css`; status tag reuses `publication-status-badge` with `data-state`.
- `src/backend/catalog/rest.py` -- `EventViewSet.list` (only method to touch): read query params, call the new table service, merge `event_data(event)` with the summary, add `X-Total-Count`. `event_data` stays untouched (#82 edits it).
- `src/backend/catalog/services.py:117` `list_events` -- reuse for scope; `_scoped_venue` → `access_services.selected_venue`.
- `src/backend/catalog/publication.py` `event_publication(event, now=)` -- state `draft|scheduled|public|hidden` used by the status filter.
- `src/backend/checkout/models.py` `Order` (`performance`, `status`=`issued`), `Ticket` (`order`); `src/backend/cash_sales/models.py` `CashSale` (`performance`), `CashAdmission` (`sale`) -- the sold count matches `artist_access/reporting.py::_ledger`.
- `src/web/app/workspace/venues/[id]/events/page.tsx` -- current card list; replace body with the table, keep it short.
- `src/web/app/workspace/roles.ts` `roleText`; `src/web/lib/api.ts` `apiGet`, `WorkspaceState` (`/workspace/` gives `activeVenue.name`, `.timezone`, `.roles`).
- `src/web/app/workspace/hud.css` -- tokens only (`--hud-line`, `--hud-corner`, `--hud-mono`, `--hud-zebra`, `--accent`, `--text-soft`, `--surface-raised`); `.publication-status-badge[data-state]` already styled.
- `src/web/tests/*.test.mjs` -- `node --experimental-strip-types --test`; test modules must use relative imports only.

## Tasks & Acceptance

**Execution:**
- [x] `src/backend/catalog/event_table.py` -- new: `TableFilters` parsing/validation (`q` ≤ 200 chars, `status`, `period`), `event_period()`, `list_event_rows(actor, venue_id, active_venue_id, query, now)` returning `(rows, total)` with annotated summaries, filtered and ordered -- keeps logic out of files #82 edits.
- [x] `src/backend/catalog/rest.py` -- `list` uses `list_event_rows`; 400 on invalid filters via existing `_run`.
- [x] `src/backend/catalog/test_event_table.py` -- new tests: summary counts (issued online + invitation + cash; held/expired excluded; capacity sum), period logic incl. no-performance and boundary, status filter incl. scheduled, accent/case search, combined filters, order, invalid params, total header, access (superuser, venue admin, artist, door, other venue admin, anonymous), query count bounded.
- [x] `src/web/app/workspace/venues/[id]/events/event-table-model.ts` -- new pure module: URL ↔ API filter mapping (`estado`: borrador|programado|publicado|oculto, `periodo`: proximos|pasados), date formatting in venue timezone («Vie 4 dic · 20:00», «1 dic, 10:00»), status labels, sold text/ratio, count text.
- [x] `src/web/app/workspace/venues/[id]/events/event-table.tsx` + `event-filters.tsx` (client: apply selects on change, search on debounce/Enter, `router.replace`) + `event-table.css` (HUD tokens, mono uppercase labels, segmented «Vendidas» bar, bracket corners, < 640 px list).
- [x] `src/web/app/workspace/venues/[id]/events/page.tsx` -- fetch `/workspace/` and the filtered list, render states.
- [x] `src/web/tests/event-table.test.mjs` -- filters mapping, period/date formatting, sold text, count text.

**Acceptance Criteria:**
- Given a venue admin on «Eventos», when they pick Estado «Publicado» and Período «Próximos» and reload, then the URL keeps `estado=publicado&periodo=proximos`, the selects keep those values and only public upcoming events show with «N / capacidad».
- Given a 375 px viewport, when the page renders, then each event is a labeled summary (Próxima función, Funciones, Estado, Vendidas) and the page has no horizontal scroll.
- Given an artist or door user, when they open the page or call the endpoint, then they get «No tenés acceso a estos eventos.» / 403 and no event data.

## Implementation Notes

- Implemented by a subagent from this plan; backend logic lives in the new `catalog/event_table.py`, and `rest.py` changes only `EventViewSet.list`.
- Search folds accents in Python over the venue's titles (one query), because Postgres `unaccent` would need a migration under Codex's lock.
- `services.list_events` stays (no longer used by the list endpoint) to keep the diff away from #82.
- The «Cargando» state is not a route `loading.tsx`: in the App Router a segment `loading.tsx` also covers `new/` and `[eventId]/`, and it remounts the filters on every search-param navigation. Filter changes run in `useTransition`; the results region stays mounted, dims and carries `aria-busy`. The first load uses the existing `workspace/loading.tsx`.
- Backend test fixtures build `Order` with `stage_id_snapshot`/`fee_kind`; #81/#82 remove those fields, so whichever lands second updates `catalog/test_event_table.py::order`.

## Plan Change Log

## Review Triage Log

### 2026-11-30 — Review pass
- verdicts: 7 findings — high 0, medium 1, low 3, false 2, maybe-false 0
- findings:
  - `[medium]` `[patch]` Segment `loading.tsx` remounts filters on each search-param navigation (focus and keystrokes lost, live count re-inserted) — removed `loading.tsx` and the `(list)` group; `EventFilterArea` wraps filters + results, navigates in `useTransition`, results keep `aria-busy`; selects made controlled so they keep focus.
  - `[low]` `[patch]` `.event-filters-actions:empty` never matches because of `<noscript>` — `noscript` is now a direct grid child and the actions div renders only with active filters.
  - `[low]` `[patch]` Column headers 10 px instead of 11 px — dropped the overriding `font-size: 10px`.
  - `[low]` `[reject]` Status filter and returned `status` use two `now` instants — window is microseconds against fixtures days away; fixing needs `event_data` changes that #82 owns.
  - `[low]` `[reject]` Search loads every venue title — accepted pilot trade-off; `unaccent` needs a migration blocked by the lock; query count stays constant.
  - `[false]` `[reject]` Coordination log and issue not updated — START is on `feat/ticketera-popular-mvp` and issue #59; READY-FOR-REVIEW is posted with the PR, outside this diff.
  - `[false]` `[reject]` `(list)` route group not recorded in plan — the group was removed with the first patch; files are at the plan's paths.

## Design Notes

API params stay English codes (`status=public`, `period=upcoming|past`) like the rest of the API; the Spanish slugs live only in the web URL, mapped in `event-table-model.ts`. `X-Total-Count` carries the unfiltered venue total so «3 de 12 eventos» needs one request. Sold uses the report's definition so the table never disagrees with «Ventas».

## Verification

**Commands:**
- `cd src/backend && uv run python manage.py test` -- expected: all tests pass (`src/backend/.env` is already in place, git-ignored)
- `cd src/web && npm ci` (if `node_modules` is missing), then `npm run typecheck && npm test && npm run build` -- expected: success

**Manual checks:**
- Render the page markup at 375 px and 1280 px (e.g. dev server or reading the CSS): no horizontal scroll; only one of table / list exposed at a time (`display: none` on the other).

Do not commit; the orchestrator commits.

## Auto Run Result

- Summary: the venue event list is now the approved `event-table`: per-event summaries and `q`/`status`/`period` filters on `GET /venues/<id>/events/` (subqueries, no migrations, `X-Total-Count`), and a HUD-styled table / labeled list with filters in the URL (`q`, `estado`, `periodo`).
- Files: `src/backend/catalog/event_table.py` (filters, summaries, order), `src/backend/catalog/rest.py` (list endpoint), `src/backend/catalog/test_event_table.py` (9 tests), `src/web/app/workspace/venues/[id]/events/{page.tsx,event-table.tsx,event-filters.tsx,event-table-model.ts,event-table.css}`, `src/web/tests/event-table.test.mjs` (7 tests).
- Review: quick lens; 3 patches (1 medium, 2 low), 0 deferred, 4 rejected (reasons in the triage log).
- Follow-up review recommended: false (one medium patch, no high).
- Verification: backend `manage.py test` 246 OK (after `collectstatic` for admin tests); web typecheck OK, `npm test` 21/21, `npm run build` OK.
- Residual risks: React rendering of the states has no automated test (no component test harness in the repo); test fixtures need an update when #81/#82 land.

