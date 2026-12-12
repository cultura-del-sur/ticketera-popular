---
type: sprint-change-proposal
date: 2026-11-27
trigger: ../initiative-ticketera-popular/change-request-ui-review-2026-11-27.md
mode: batch
scope: moderate
status: approved
approved: 2026-11-28 (Nico)
---

# Sprint Change Proposal — UI review, 2026-11-27

## 1. Issue Summary

**Trigger.** A review of the running UI on 2026-11-27 produced a change request ([change-request-ui-review-2026-11-27.md](../initiative-ticketera-popular/change-request-ui-review-2026-11-27.md)). No single story revealed the problem. The review touches stories already delivered in Epics 2, 3, 4, and 5.

**Problem statement.** The delivered pricing model, with timed per-performance sales stages, one price per performance, a fixed-or-percentage fee per event, an event-level order limit, and integer minor units, does not match how El Taller wants to price and operate events. Venues need **named price categories** (General, Jubilados…) on each performance, a **fixed ARS service charge** with a platform-wide default, and amounts entered and read in ARS rather than cents. Presales are removed now and redesigned later. The review also asks for a dashboard-style management UI, a public event grid, single-image upload with durable storage, global superuser visibility, and one bug fix.

**Issue types.** New stakeholder requirements, a strategic simplification (presales deferred), and a defect (performance PATCH).

**Evidence from the codebase (commit `9085c38`).**

- `catalog.SalesStage` is the only source of saleability. With no stages, `catalog/stages.py::stage_availability` returns `not_configured`, and the performance cannot sell. Removing stages requires a new availability rule.
- `checkout.Order` stores one `unit_original_price_minor` and a `stage_id_snapshot`. `payments/reconciliation.py` reacquires stage allocation on late approval (AD-5). Multi-category orders need order lines.
- `catalog.Event.fee_kind` supports `fixed` and `percent` (basis points). The PRD pricing policy and AD-6 define a percentage fee.
- Money is stored as integer minor units in `Event`, `Performance`, `SalesStage`, `Order`, `Coupon` (fixed value), and `CashSale`. The architecture convention mandates this.
- `Event.max_tickets_per_order` drives quote, reservation, and capacity validation.
- `catalog.EventImage` stores external URLs, and an event can have several of them. There is no upload or storage backend.
- `access/services.py` already treats `is_superuser` as platform admin for membership management, but the venue workspace is scoped to memberships only.
- Only local and demo data exist. Story 5.10 records local-only rehearsal results, and no paid or live data has been recorded.

**Decisions taken during this course correction (2026-11-27, Nico).**

| # | Question | Decision |
| --- | --- | --- |
| D1 | Capacity with price categories | Capacity stays per performance only. All categories share it. |
| D2 | Service charge expression | A fixed ARS amount per ticket only. Percentage fees are removed. The event value is prefilled from `DEFAULT_SERVICE_CHARGE`. |
| D3 | Category mix in one order | An order can mix categories, for example 2 General + 1 Jubilados. The per-order maximum counts the total quantity. |
| D4 | Sales opening without stages | A performance gets an optional `sales_open_at`. Without it, sales open as soon as the performance is public. |
| D5 | Data migration | Only local and demo data exist. Migrations must be correct and tested on fixtures, but historical sales do not need preserving. |
| D6 | Max tickets per order | `MAX_TICKETS_PER_ORDER` lives in the global configuration table, not in Django settings. |
| D7 | Super admin reach | A superuser can view **and manage** every venue and event in the workspace without a membership. |

## 2. Impact Analysis

### Checklist status

| Item | Status | Note |
| --- | --- | --- |
| 1.1 Trigger | [x] | UI review, not a single story |
| 1.2 Problem | [x] | New requirements, simplification, and one defect |
| 1.3 Evidence | [x] | Code references above |
| 2.1 Current epic | [x] | Epics 1–5 delivered; Epic 2's stage model is superseded |
| 2.2 Epic-level change | [x] | Add **Epic 6**; deferred items go to Backlog |
| 2.3 Remaining epics | [x] | No undelivered epics remain; Epics 3–5 need regression changes inside Epic 6 stories |
| 2.4 Obsolete or new epics | [x] | Story 2.3 is obsolete. Epic 6 is new. |
| 2.5 Resequencing | [x] | Order inside Epic 6 is set in §5 |
| 3.1 PRD | [!] | Glossary, UJ-1/UJ-2, pricing policy, FR-1/2/4/5/7/19, MVP scope, and new FR-20 need edits |
| 3.2 Architecture | [!] | AD-2/3/5/6/9 and conventions need edits, plus new AD-12, ER diagram, and Deferred |
| 3.3 UX | [!] | Surfaces, offer states, `offer-card`, `price-breakdown`, and the event editor and event list need edits |
| 3.4 Other artifacts | [!] | Deploy env (bucket credentials), `AGENTS.md` (stale "no application code"), and tests (188 cases with stage and minor-unit fixtures) |
| 4.1 Direct adjustment | Viable | Medium–High effort, Medium risk |
| 4.2 Rollback | Partial | Stages are removed by a forward migration, not by a git revert |
| 4.3 MVP review | Viable | Presales leave the first-release scope |
| 4.4 Path | [x] | Hybrid; see §3 |
| 6.4 sprint-status.yaml | [N/A] | Not used. The GitHub Project «Ticketera Popular MVP» is the tracker. |

### Epic impact

- **Epic 2 (delivered):** story 2.3 is superseded by the category model and `sales_open_at`. Stories 2.1, 2.2, 2.4, and 2.5 change behavior (fee, image, order limit, defaults, opening state, and grid).
- **Epic 3 (delivered):** stories 3.1, 3.2, 3.3, 3.6, 3.7, and 3.9 need regression changes for order lines, the fixed fee, Decimal amounts, and removing the stage lock and snapshot.
- **Epic 4 (delivered):** stories 4.2 and 4.3 report and export columns gain the category and lose the stage, with Decimal amounts.
- **Epic 5 (delivered):** stories 5.5, 5.8, and 5.9 move cash amounts and paper-list totals to Decimal. Admission logic is unaffected.
- **Epic 1 (delivered):** story 1.2's workspace gains superuser reach and a role label.
- **New Epic 6** holds all implementation work. Deferred items (presales redesign, Artist profile) go to the GitHub Project Backlog.

### Artifact conflicts

- **PRD:** the stages are described as "required for the first event". That conflicts with deferring presales. The percentage fee in the pricing policy conflicts with D2. "One ticket type per performance" conflicts with price categories. Platform admins are limited to granting access, which conflicts with D7.
- **Architecture:** AD-3 locks stage allocation, AD-5 reacquires stage allocation, AD-6 defines a percentage fee and a stage snapshot, the conventions use integer minor units, and the ER diagram contains `SALES_STAGE`.
- **UX:** the offer and checkout states include "sold-out pause until next stage". The event editor lists stages. `price-breakdown` assumes one price line. There is no event list dashboard and no role label.

### Technical impact

- Schema changes in `catalog`, `checkout`, `coupons`, `cash_sales`, and `payments`, plus a new `platform_config` app.
- API contract changes: amounts serialize as decimal strings, the stage endpoints are removed, category endpoints are added, quote and reserve take `lines[]`, and image upload is multipart.
- New dependency: `django-storages[s3]` plus `boto3`. The bucket credentials go in the production and staging env.
- Every affected test fixture moves from `*_minor` and stages to Decimal amounts and categories. The PostgreSQL race tests must keep proving no oversell under the capacity-only lock.

## 3. Recommended Approach

**Hybrid: Direct Adjustment + targeted removal + MVP scope review.**

- **Direct Adjustment:** add Epic 6 with stories that change the delivered code forward. No git reverts.
- **Targeted removal:** stages are deleted from the model, API, UI, and data through forward migrations. A git rollback of story 2.3 would not apply cleanly because Epics 3–5 build on it.
- **MVP review:** presales leave the first-release commitment, and price categories enter it. Multiple zones and numbered seating remain out.

**Rationale.** All decisions are already made (D1–D7), and only demo data exist. A forward migration is therefore cheap and low risk now, and it gets more expensive after live sales. The capacity-only lock simplifies AD-3 and AD-5, which lowers concurrency risk. The Decimal conversion is done once, before categories, so migrations don't have to be written twice.

**Effort:** High in total, roughly 15 stories. The pricing core (6.2–6.6) is the bulk.
**Risk:** Medium. The main risks are regressions in checkout, reconciliation, and reports across 188 tests, and decimal rounding at the Mercado Pago boundary. Mitigations: keep the PostgreSQL race suite green, use one `Decimal` quantization helper, and run a full rehearsal rerun after 6.5.
**Timeline:** the first-event date (2026-11-27) has passed without a live paid rehearsal. This change pushes any paid launch until Epic 6 is done and the story 5.10 rehearsal is rerun.

## 4. Detailed Change Proposals

### 4.1 Stories — new Epic 6

```
Epic 6: Price Categories, Global Configuration, and Management Dashboard

Venue administrators price each performance with named categories and a fixed ARS
service charge; superusers govern platform-wide defaults; managers work from a
dashboard-style event list and editor; visitors browse a public event grid.

FRs covered: FR-1, FR-2, FR-4 (revised), FR-5 (revised), FR-7, FR-19, FR-20 (new).
```

**Story 6.1: Fix performance update failure [bug]**
- **Given** an existing performance, **when** the administrator edits its date, capacity, or categories and saves, **then** the PATCH succeeds and the editor shows the saved values.
- **Given** an invalid edit, **when** saved, **then** the API returns field errors and the editor associates each error with its field. A save never ends in a generic failure without a cause.
- The root cause is diagnosed and covered by a regression test, at API level and in the web action. *(The cause is not yet reproduced in this analysis. Candidates are the `capacity < max_tickets_per_order` rule and `starts_at_local` round-tripping.)*

**Story 6.2: Global configuration table [FR-20]**
- **Given** a superuser in django-admin, **when** they create or edit an entry, **then** its key must be UPPER_SNAKE_CASE and unique, and its value is validated against the key's declared type.
- **Given** a non-superuser staff account, **when** it opens django-admin, **then** it cannot view or change configuration entries. There is no REST write endpoint.
- **Given** services that need a default, **when** they read `DEFAULT_SERVICE_CHARGE` (ARS Decimal) or `MAX_TICKETS_PER_ORDER` (positive integer), **then** they use one typed accessor. A data migration seeds both keys, and a missing key falls back to a documented code default and logs a warning.

**Story 6.3: Store and present all amounts as ARS Decimal**
- All monetary fields become `DecimalField(max_digits=12, decimal_places=2)` in ARS: event fee, coupon fixed value, order and line amounts, cash collected, and payment amounts. The `_minor` suffixes are dropped.
- The API serializes amounts as decimal strings, for example `"10000.00"`, and accepts decimal input. The web and mobile clients enter and display ARS with Argentine separators and never show cents as integers.
- One quantization helper (`ROUND_HALF_UP` to 0.01) is used by pricing, checkout, reconciliation, cash sales, reports, and export. Amounts sent to Mercado Pago match the stored totals exactly.
- A migration converts existing values (minor ÷ 100) and is tested on demo fixtures. Reports and the CSV export show the same totals before and after.

**Story 6.4: Remove sales stages and add an optional sales opening [FR-4 rev., FR-7]**
- The `SalesStage` model, stage service, REST endpoints, web stage pages and links, and order `stage`/`stage_id_snapshot` are removed through migrations. Existing demo stages are deleted.
- `Performance.sales_open_at` (optional, venue-local input, stored in UTC) is added. Availability is `not_yet_open` before it, `available` while the performance is public, unsold capacity remains, sales are not closed, and start time has not passed, then `exhausted` or `closed`. The `paused` state disappears.
- Checkout locks performance capacity and coupon uses only. Late approval (AD-5) reacquires capacity and coupon uses only. The PostgreSQL race tests prove there is no oversell.
- The UI copy about presales («preventa», «etapas») is removed. The event editor shows no presale panel.

**Story 6.5: Price categories per performance [FR-2, FR-4 rev.]**
- **Given** a performance, **when** the administrator saves its categories, **then** it has 1..N categories with a non-empty name that is unique within the performance, an ARS amount > 0, and a display order. Saving zero categories is rejected with a field error.
- **Given** an event, **when** the administrator creates it or configures its performances, **then** the editor asks for the default price configuration: a list of category name + amount. Each new performance gets its categories generated automatically from that configuration.
- Changing the event's default configuration does not rewrite categories of existing performances.
- A category that has sold tickets cannot be deleted, only renamed or repriced for future sales. Sold lines keep their snapshot.
- `Event.default_price_minor` and `Performance.base_price_minor` are replaced by the event default configuration and the performance categories.

**Story 6.6: Multi-category orders, quote, and tickets [FR-5, FR-7, FR-8, FR-9, FR-10, FR-12]**
- Quote and reserve accept `lines: [{category_id, quantity}]`. The total quantity must be ≥1 and ≤ `MAX_TICKETS_PER_ORDER`, and it must fit the remaining performance capacity.
- `Order` gets `OrderLine` rows. Each line snapshots the category name, unit price, quantity, discount, and fee. Each `Ticket` references its line.
- A coupon applies per ticket to that ticket's category price. A fixed discount floors at zero per ticket. A partial coupon never reduces the fee. A 100% invitation waives price and fee and skips payment.
- `price-breakdown`, the confirmation email, order status, the sales report, and the CSV export show each category line, the discount, the service charge after the ticket price, and the total.

**Story 6.7: Fixed ARS service charge with a global default [FR-7, pricing policy]**
- `Event.fee_kind` and the percentage option are removed. `Event.service_charge` (ARS Decimal ≥ 0) is prefilled from `DEFAULT_SERVICE_CHARGE` when the event is created and stays editable per event.
- Later changes to `DEFAULT_SERVICE_CHARGE` do not change existing events. The order snapshot keeps the charge applied at sale time.
- Public offers and checkout show the service charge immediately after the ticket price, labeled «Cargo de servicio».

**Story 6.8: Max tickets per order from global configuration [FR-5 rev.]**
- `Event.max_tickets_per_order` is removed from the model, API, and editor. Quote, reserve, and capacity validation read `MAX_TICKETS_PER_ORDER`.
- The buyer UI states the platform maximum, and an over-limit request names it.
- *(This could merge with 6.2 if Sofia prefers fewer cards.)*

**Story 6.9: Upload a single event image [FR-1]**
- Each event has at most one image, uploaded from the editor (JPEG, PNG, or WebP, with a maximum size, alt text required). Replacing it deletes the previous file. The `EventImage` URL list is removed.
- Storage is `django-storages` S3-compatible in staging and production, and the local filesystem in development, selected by environment. Credentials stay outside source (AD-9).
- Public pages render the image with its alt text and keep the nonblocking fallback when the image is missing or fails to load.

**Story 6.10: Superuser reach across venues [FR-19 rev.]**
- **Given** a superuser, **when** they open the workspace, **then** they see every venue and its events and can perform every venue-admin action without a membership.
- Venue admins, artists, and door staff remain strictly scoped, and the existing denial tests still pass.

**Story 6.11: Show the user's role in the workspace view**
- The workspace and venue selection show the current user's role for each venue (Superadmin, Administración del espacio, Artista, Puerta) as text, not only as color.

**Story 6.12: Event list dashboard with table and basic filters**
- The venue's event list is a table with title, next performance, number of performances, publication state, and tickets sold over capacity.
- Basic filters: text search by title, publication state, and upcoming or past. Filters persist in the URL. Narrow screens use labeled row summaries.

**Story 6.13: Dashboard-style event editor with tabs under the title**
- The event editor uses the dashboard layout. The event title and publication status form the header, and the section tabs sit directly beneath it.
- Unsaved changes and field errors keep the UX-DR18 behavior.

**Story 6.14: Public event grid**
- The public venue page lists events as a responsive card grid (1 column on narrow phones, more on wider screens) with image, title, and next performance. The ordering follows the existing provisional rule (EXPERIENCE.md, OQ-2).

**Story 6.15: Editor copy and artist-row fixes**
- An artist row being added can be cancelled, which removes the row without saving.
- «Ocultar evento» becomes «Despublicar». *(Recommendation: rename the equivalent performance action too, for consistency.)*

**Backlog (deferred)**
- **6.B1 Redesign presales.** Named, time-boxed presale offers on top of price categories (successor of the removed stages). Needs a new discovery pass.
- **6.B2 Artist profile assignable to users.** Its open questions are in `forge-artist-profile/.memlog.md`.

**Superseded:** Story 2.3 *Schedule Performance Sales Stages* is marked superseded by 6.4, 6.5, and 6.B1.

### 4.2 PRD (`prds/prd-ticketera-popular-2026-11-10/prd.md`)

**Glossary**
```
OLD: - **Ticket type:** a category or locality within a performance. The first release supports one ticket type per performance; multiple types are deferred.
     - **Sales stage:** a time-gated allocation of tickets for one performance at a stated price, such as a presale or final sale.
     - **Service fee:** an event-configured additional charge per ticket, paid by the buyer unless a 100% coupon is used.
NEW: - **Price category:** a named price within a performance, such as General or Jubilados. A performance has one or more categories, and all of them share the performance's capacity.
     - **Presale:** deferred. Timed presale offers will be redesigned on top of price categories after the first release.
     - **Service charge:** a fixed ARS amount per ticket, set per event and prefilled from the platform default, paid by the buyer unless a 100% coupon is used.
     - **Global configuration:** platform-wide key/value settings (UPPER_SNAKE_CASE keys) that only superusers edit from Django Admin.
```
Rationale: D1, D2, D6, and the deferral of presales.

**UJ-1, paragraphs on price and stages**
```
OLD: She sets ticket prices. An event-level price configuration may prefill … (and the paragraphs on successive sales stages, rollover, and sellout pause)
NEW: She sets the event's default price configuration — for example General ARS 10,000 and Jubilados ARS 7,000 — and each new performance gets those categories automatically. Lula can change a performance's categories without touching the others. She may set an optional sales opening time for a performance. Until then the performance can be visible without tickets on sale, and afterwards it sells while capacity remains. Timed presales are deferred to a later release.
```

**UJ-2**
```
OLD: … Javi sees the price of its currently open sales stage … capped by a limit configurable by an event administrator …
NEW: … Javi sees each price category of the performance and picks a quantity for one or more of them, for example 2 General and 1 Jubilados. The total number of tickets in one order is capped by a platform-wide limit …
```

**Pricing and fee policy**
```
OLD: Each event chooses how its per-ticket service fee is calculated: either a fixed amount or a percentage of the ticket price. … For a percentage-based fee, the percentage is calculated from the original, undiscounted ticket price. For example, an ARS 10,000 ticket with a 50% coupon and a 10% service fee costs ARS 5,000 for admission plus ARS 1,000 for service, or ARS 6,000 in total.
NEW: Each event has a fixed per-ticket service charge in ARS, prefilled from the platform default (DEFAULT_SERVICE_CHARGE) and editable per event. It is shown immediately after the ticket price. All amounts are ARS with up to two decimals. … For example, an ARS 10,000 ticket with a 50% coupon and an ARS 1,000 service charge costs ARS 5,000 for admission plus ARS 1,000 for service, or ARS 6,000 in total.
```

**FR-1:** "images" → "one uploaded image with alt text".
**FR-2:** "An event-level price setting prefills new performances" → "An event-level default price configuration (one or more named categories) generates each new performance's categories; changing it does not rewrite configured performances."
**FR-4 (rewrite):** "**Per-performance price categories.** Each performance has one or more named price categories with an ARS amount, sharing the performance capacity. A performance may have an optional sales opening time; online sales never exceed capacity. Timed presales are deferred."
**FR-5:** "one ticket type per performance and a maximum ticket quantity per order for an event" → "an order may combine categories of one performance; its total quantity is capped by the platform-wide `MAX_TICKETS_PER_ORDER`."
**FR-7:** the states become "available, not yet open, exhausted, closed". The "paused between sold-out stages" state is removed. Checkout shows each category line, discount, service charge, and total.
**FR-19:** add "Platform administrators can also view and manage every venue and its events."
**New FR-20 — Global configuration:** "Superusers maintain platform-wide key/value settings in Django Admin, including the default service charge and the maximum tickets per order. No other role can read or change them through the product."
**MVP scope:** remove "per-performance sales stages" and add "price categories". "It uses one ticket type; each performance can have its own sales stages" → "Each performance has one or more price categories sharing its capacity."
**OQ-3:** partially resolved. Categories share capacity. Zones and numbered seats are still open.

### 4.3 Architecture (`architecture-ticketera-popular.md`)

- **AD-2:** add "Superusers act as venue administrators for every venue; this is the only membership bypass."
- **AD-3 (rewrite):** "One checkout service owns a PostgreSQL transaction that locks performance capacity and coupon uses together. Server time and the optional `sales_open_at` decide whether sales are open. An unpaid hold expires after 15 minutes, releasing capacity and reserved coupon uses. Category choice affects price only, never allocation."
- **AD-5:** "Reacquire capacity, applicable stage allocation, and coupon uses" → "Reacquire capacity and coupon uses".
- **AD-6:** "calculates the event's fixed fee or percentage of the undiscounted ticket price" → "applies the event's fixed ARS service charge per ticket". "Persist sale-time price … stage …" → "Persist per order line the category name and unit price, plus discount, fee, total, coupon, payment outcome, source channel, and later adjustments."
- **AD-9:** "store media durably" → "store media in an S3-compatible bucket via django-storages in staging and production; local filesystem in development." The storage provider is not chosen: it is part of the hosting decision before launch (PRD OQ-8). Corrected 2026-12-12: an earlier version named Railway, which was never decided.
- **New AD-12 — Global configuration:** "A `platform_config` app owns a key/value table with UPPER_SNAKE_CASE keys and typed values, editable only by superusers in Django Admin. Services read it through one typed accessor with code defaults. It holds `DEFAULT_SERVICE_CHARGE` and `MAX_TICKETS_PER_ORDER`. Values are read at use time and snapshotted on orders where they affect money."
- **Conventions, Time and money:** "ARS amounts in integer minor units" → "ARS amounts as `Decimal` (12,2), serialized as decimal strings, quantized with one shared helper".
- **ER diagram:** remove `PERFORMANCE ||--o{ SALES_STAGE`. Add `PERFORMANCE ||--o{ PRICE_CATEGORY`, `ORDER ||--o{ ORDER_LINE`, `ORDER_LINE ||--o{ TICKET`, and `PRICE_CATEGORY ||--o{ ORDER_LINE`, plus a standalone `CONFIG_ENTRY`.
- **Capability map:** FR-1–FR-6 now also governed by AD-12. Add a FR-20 row (Platform config, Django Admin, AD-12).
- **Deferred:** add "Presale redesign on top of price categories (Backlog 6.B1)" and "Artist profile (Backlog 6.B2)".

### 4.4 UX (`ux-ticketera-popular/`)

- **EXPERIENCE.md, surfaces:**
  - "Performance offer: Compare date, availability, current stage price" → "Compare date, availability, and each category's price".
  - "Event editor: … stages, coupon …" → "Dashboard layout; title and status header with section tabs beneath; default price configuration; performances with categories and optional sales opening; single image upload; coupon; publication".
  - Add "**Event list**: Venue workspace; dashboard table with search, publication-state, and upcoming/past filters".
  - "Venue workspace" shows the user's role per venue.
- **EXPERIENCE.md, states:**
  - "Performance offer: … sold-out pause until next stage …" → remove the pause state and keep "not yet open (with opening time)".
  - "Event editor: invalid stage allocation" → "missing price category; invalid category amount; image upload failure".
- **EXPERIENCE.md, journey 1, step 2:** "checks each capacity and stage schedule" → "checks each capacity, its categories, and sales opening".
- **EXPERIENCE.md, journey 2, step 2:** "chooses quantity" → "chooses a quantity per category within the platform per-order maximum".
- **DESIGN.md, `offer-card`:** "current price when saleable" → "each category name and price when saleable".
- **DESIGN.md, `price-breakdown`:** "Show original ticket price, quantity …" → "Show one row per category (name × quantity, amount), then discount, then service charge, then total."
- **DESIGN.md:** add `event-table` (dashboard list with filters; narrow view as labeled summaries) and the public `event-grid` card.
- **UX-DR18 (epics.md):** "invalid stage allocation" → "missing or invalid price category".

### 4.5 Other artifacts

- **`deploy/api.env.example`:** add the bucket variables (`AWS_STORAGE_BUCKET_NAME`, `AWS_S3_ENDPOINT_URL`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, plus the storage-backend switch).
- **`AGENTS.md`:** it still says "application code has not been created" and "no test suite". Refresh it with the actual `src/` layout and test commands (via `bmad-project-context`).
- **`epics.md`:** append Epic 6, mark Story 2.3 superseded, and update the FR4/FR5/FR7 inventory lines and UX-DR3/4/15/18.
- **Evidence:** the story 5.10 automated rehearsal has to be rerun after 6.6.

## 5. Implementation Handoff

**Scope classification: Moderate.** All product decisions are taken (D1–D7). The work is a backlog reorganization plus planning-artifact edits, with no open strategic question.

**Suggested order:** 6.1 → 6.2 → 6.3 → 6.4 → 6.5 → 6.7 → 6.8 → 6.6 → 6.10 → 6.9 → 6.11–6.15. The UI-only stories 6.11, 6.12, 6.13, 6.14, and 6.15 can run in parallel with the pricing core once 6.1 is merged.

| Recipient | Responsibility |
| --- | --- |
| **Sofia (bmad-agent-po)** | Turn §4.1 into tickets and reconcile them with the 16 Todo + 2 Backlog cards on GitHub Project #3 (converted from drafts to issues #54–#71 on 2026-11-28) (avoid duplicates). Set the order above. Mark 2.3 superseded. |
| **John (PM) / Winston (Architect)** | Apply the §4.2 and §4.3 edits to the PRD and architecture as written, or delegate to Developer. No redesign is needed. |
| **Sally (UX)** | Apply the §4.4 edits and sketch the event table and dashboard editor header before 6.12 and 6.13. |
| **Amelia (Developer, bmad-build)** | Implement the Epic 6 stories. Keep the PostgreSQL race suite green and rerun the story 5.10 rehearsal after 6.6. |

**Success criteria**
- No reference to `SalesStage`, `*_minor`, `fee_kind`, or `max_tickets_per_order` remains in `src/` outside migrations.
- A performance cannot be saved without at least one price category. An order mixing two categories quotes, reserves, pays or redeems, issues tickets, emails, reports, and exports with consistent line amounts.
- Concurrent checkout never exceeds performance capacity (race tests).
- A superuser edits `DEFAULT_SERVICE_CHARGE` and `MAX_TICKETS_PER_ORDER` in django-admin, and new events and orders reflect them. Non-superusers cannot reach them.
- An event image uploads to the bucket in staging and to the filesystem locally.
- The full backend suite, `npm run typecheck`, and `npm run build` pass, and the story 5.10 automated rehearsal passes again.
