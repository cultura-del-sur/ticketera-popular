---
status: final
stepsCompleted:
  - step-01-validate-prerequisites
  - step-02-design-epics
  - step-03-create-stories
  - step-04-final-validation
inputDocuments:
  - _bmad-output/planning-artifacts/prds/prd-ticketera-popular-2026-11-10/prd.md
  - _bmad-output/initiative-ticketera-popular/architecture-ticketera-popular/architecture-ticketera-popular.md
  - _bmad-output/initiative-ticketera-popular/ux-ticketera-popular/DESIGN.md
  - _bmad-output/initiative-ticketera-popular/ux-ticketera-popular/EXPERIENCE.md
---

# Ticketera Popular - Epic Breakdown

## Overview

This document provides the complete epic and story breakdown for Ticketera Popular, decomposing the requirements from the PRD, UX Design, and Architecture requirements into implementable stories.

## Requirements Inventory

### Functional Requirements

FR1: Authorized venue administrators can create, edit, and deactivate venue-scoped events with title, artists, description, and images; administrators with multiple venues select the venue, and access to other venues is denied.

FR2: Administrators can add dated performances independently, including after event publication; an event price can prefill each performance's explicit price without later default changes rewriting it.

FR3: New events start as drafts; venue administrators can privately preview event cards and detail pages, schedule event publication, and publish performances independently; a visible performance need not have tickets on sale.

FR4: Each performance has independently scheduled sales stages with price and allocation; unsold allocation rolls forward only at the next opening, early sellout pauses sales, and availability never exceeds performance capacity.

FR5: Administrators can configure one ticket type per performance and an event-level maximum quantity per order; buyers may place multiple orders for the same performance.

FR6: Public visitors can open venue and published-event pages with event description, images, and independently published performances; unpublished records remain inaccessible.

FR7: Offers display available, not-yet-open, sold-out pause, and exhausted states; checkout shows original ticket price, coupon discount, service fee, and total for the selected quantity.

FR8: Buyers can pay online into the venue's payment account; only confirmed successful payments issue one admission ticket per purchase unit, each with a unique QR and globally unique human-readable code; failed or unconfirmed payments issue no valid ticket.

FR9: Completed orders send buyers one QR and human code per ticket plus itemized price, discount, fee, and total; venue administrators and associated artists receive sale notifications.

FR10: Event administrators can create limited-use percentage or fixed-amount coupons; each discounted ticket consumes one use, limits are enforced, fixed discounts floor at zero, partial discounts preserve the original-price service fee, and 100% invitations waive price and fee and issue tickets without payment.

FR11: Authorized artists and ensemble members can inspect associated event configuration, current sales, and historical sales without editing; unrelated events are inaccessible.

FR12: Authorized venue and artist reports and exports show ticket-level sale date and sale price, event and performance totals, existing buyer information, and separate ticket price, discount, fee, and total paid; no extra buyer data is collected solely for export.

FR13: The entire online payment goes to the venue account; the product does not distribute proceeds, while processor deductions, refunds, and chargebacks remain distinct from original sale-time amounts in history.

FR14: Venue administrators can mark one rendition state per performance after external settlement, visible alongside sales; the product neither transfers money nor verifies receipt.

FR15: Assigned staff can admit a ticket once through connected Expo QR scanning or web search by buyer name or code, both using one admission record; invalid, unknown, and duplicate tickets are rejected.

FR16: A duplicate response shows authorized staff the purchaser, ticket count in the order, and that ticket's admission date and time without granting another admission.

FR17: Administrators can inspect pending payments, close new online checkout, and print a paper list separating confirmed and pending attempts; printing locks paper mode, first digital admission locks digital mode, pending-buyer manual decisions are recorded, later payment failure preserves historical admission, and paper attendance can be backfilled.

FR18: Assigned staff can record connected cash door sales, while managers can backfill offline sales; a same-day cash sale records admission once, over-capacity backfill warns but preserves the actual sale, and reports distinguish online sales, cash sales, and attendance.

FR19: Platform admins grant venue admin access; venue admins grant event-scoped artist and performance-scoped door access; every role is limited to its assigned venues, events, and performances.

### NonFunctional Requirements

NFR1: Concurrent online checkout and digital admission must prevent overselling an online allocation and admitting a ticket twice; offline cash capacity remains a human decision and is recorded afterward.

NFR2: Historical evidence must preserve sale-time amounts and fees, payment outcomes, and admission timestamps despite later configuration changes.

NFR3: Buyer identity and admission history must be visible only to authorized roles; artist buyer information is restricted to their events, and exact export fields require confirmation.

NFR4: Public purchase and admission flows require an operational readiness check before the first paid event; uptime and recovery targets remain open.

NFR5: The globally unique human-readable ticket code must be short enough to dictate at the door.

### Additional Requirements

- The greenfield structural seed is `backend/` (Django domain apps, services, REST adapters, provider adapters, durable worker), `web/` (Next.js public and role-scoped dashboard), and `mobile/` (Expo scanner); Django Admin serves internal platform staff. Scaffold this stack as the first implementation foundation; exact compatible patch versions are pinned at scaffold time. The architecture specifies Django 6.1.3, DRF 3.17.2, Next.js 16.4 series, Expo SDK 58, Tailwind CSS 4.3, and PostgreSQL 18.
- Django domain services own authoritative reads and all business mutations. Thin versioned DRF ViewSets adapt HTTP; Next.js, Expo, and Django Admin use the services/API and do not write business tables or call Mercado Pago for business operations. Do not add a selectors layer.
- Scope every protected service query, command, API route, export, and ticket resolution server-side to venue, event, or performance membership. Use stable opaque API IDs and a common machine-readable error code plus human message.
- Catalog services and server time govern independent event and performance publication; public API and caches must not expose drafts. Venue-admin preview is a separately authorized read.
- One PostgreSQL checkout transaction locks performance capacity, current stage allocation, and coupon uses. Server time selects the stage; a sold-out stage pauses sales. Unpaid holds expire after 15 minutes and release capacity and reserved coupon uses.
- Checkout Pro redirects to Mercado Pago with the venue account. Django validates webhook authenticity, fetches provider state, and uses one idempotent reconciliation operation for webhooks and staff refresh. Browser return alone never fulfills an order.
- Reconciliation issues tickets only after confirmed approval; invitations use the same idempotent issuance path without payment. Issuance and notification outbox records commit atomically; a durable worker retries mail without duplicate orders or tickets.
- For approval after hold expiry, atomically reacquire capacity, stage allocation, and coupon uses at locked sale-time terms. If unavailable, record a paid-unfulfilled exception and issue no valid ticket.
- Pricing uses fixed ARS minor units or a percentage of the undiscounted price; persist sale-time stage, coupon, ticket price, discount, fee, total, payment outcome, source channel, and later adjustments separately. Reports and exports read the same backend facts.
- Digital web and Expo admission share one atomic service. Paper mode locks at list generation and digital mode at first mark. The paper list is a timestamped snapshot; late approvals require a current-status check and documented door exception. Paper attendance and offline cash backfill are separate audited actions.
- Generate a random globally unique eight-character uppercase human code excluding ambiguous characters, backed by a unique database constraint and collision retry. Generate a separate opaque random QR token with its own uniqueness constraint; neither embeds buyer data.
- Store instants in UTC and present them in the venue timezone. Use named transactional state transitions and idempotency keys.
- Deploy separate staging and production data and credentials for API, web, durable worker, managed PostgreSQL, durable media, backups, and external secrets. Record payment, fulfillment, admission, and worker failures with correlation IDs.
- In the connected pilot door setup, return a definitive scan result within two seconds at measured target load; timeout is an explicit retry state. Rehearse webhook redelivery, backup restore, and door workflows before live sales.
- Before live payments, settle Mercado Pago provider API path and venue credentials, paid-unfulfilled communication and refund handling, refunds/chargebacks and processor-fee accounting, sale-notification recipients, and buyer-data retention. Before the door rehearsal, settle correction authority, paper-list buyer fields and pending layout, and offline capacity procedure. Assess hosting, recovery targets, exact event date, and delivery feasibility before launch commitment.

### UX Design Requirements

UX-DR1: Establish installed shadcn/ui and Tailwind semantic theme tokens for web and native platform semantic colors for Expo; verify actual contrast and event-image overlays before use. Do not rely on color alone for status.

UX-DR2: Apply web typography and Tailwind spacing consistently; make event title, performance time, price, and primary action the public reading hierarchy, align monetary values, and render QR and short codes legibly and selectably.

UX-DR3: Build `offer-card` for each performance with date/time, one availability label, current price when saleable, and one action; distinguish admin-only preview and prevent draft checkout.

UX-DR4: Build `price-breakdown` with separate aligned original price, quantity, discount, fee, and total rows; emphasize total and recalculate from server-confirmed values when quantity or coupon changes, requiring fresh review after stage or availability changes.

UX-DR5: Build `status-banner` with text, semantic icon, and next step for approved, pending, failed, exceptional, and retry states; a payment return cannot claim approval before server confirmation.

UX-DR6: Build `admission-result` for success, duplicate, pending, invalid, wrong performance, and retry outcomes, showing short code and performance context; keep each result visible until the next deliberate scan and restrict buyer details to authorized staff.

UX-DR7: Build `sales-table` with stable sale date, channel, base price, discount, fee, total, and payment outcome columns; narrow screens use labeled row summaries without losing amounts, filtering, or export.

UX-DR8: Build `publication-status` with textual draft, scheduled, public, and hidden states for both event and performance; show effective times and a checkable post-publication state, subject to publication decision confirmation.

UX-DR9: Build a print-only `paper-list` with event, performance, generation time, snapshot status, separate confirmed and pending sections, and room for handwritten marks; test typography and density on El Taller's printer.

UX-DR10: Provide venue grid, event detail, performance offer, checkout, order status, ticket email, venue workspace, event editor, sales report, web door desk, scanner, paper preparation, and paper backfill routes or views with the role and scope described in the UX contract.

UX-DR11: Show active venue and performance context in management and door surfaces; allow admins to switch assigned venues and give direct links outside a role's scope an access-denied state without record leakage.

UX-DR12: Use clear Argentine Spanish, ARS amounts, and local performance times. Buyer and staff messages distinguish confirmed facts from pending work and identify the next action.

UX-DR13: Implement explicit loading, empty, inaccessible, media-failure, and admin-preview states for venue discovery; show appropriate retry or navigation where possible.

UX-DR14: Implement explicit loading, no-assignment, venue-selection failure, and revoked-access states in management; preserve a route back to assigned work.

UX-DR15: Show offer states for not-yet-open, available, sold-out pause, exhausted, closed, and price changed during checkout, including next opening time when applicable.

UX-DR16: Show checkout and order states for invalid/exhausted coupon, quantity unavailable, pending/failed/approved/paid-unfulfilled payment, interrupted network, and browser return before webhook reconciliation; never reveal a valid ticket prematurely.

UX-DR17: Make buyer ticket recovery and staff email delivery retry visible; support resending an existing ticket without issuing a replacement, using order status link or venue help when email is missing.

UX-DR18: Preserve unsaved event-editor values and associate invalid stage allocation or permission errors with the affected field or action.

UX-DR19: Show report empty, delayed-refresh, adjustment/refund, read-only artist, and export-failure states; date the last known data rather than silently presenting it as current.

UX-DR20: Show web desk and scanner outcomes for admitted, duplicate, unknown/invalid, pending, wrong performance, timeout/offline, and permission denied. Timeout retry must retain ticket context and remain safe against duplicate admission.

UX-DR21: Show pending attempts, close-sales confirmation, locked mode, stale snapshot, over-capacity warning, saved historical admission, and retryable save failure in paper preparation/backfill; failed saves preserve entered marks without claiming success.

UX-DR22: Display venue timezone on schedule inputs and local times on output; use unambiguous ARS separators. Confirm closing sales, locking paper mode, and marking rendition with the affected performance identified.

UX-DR23: Support web door search by buyer name and short code, show performance and current admission status before the admit action, and keep cash-sale and paper-attendance actions distinct.

UX-DR24: Target WCAG 2.2 AA on web with keyboard order, visible focus, screen-reader names, associated form errors, and announced price recalculation without moving focus. Expo supports VoiceOver, TalkBack, dynamic type, and reduced motion.

UX-DR25: Make availability, payment, and admission outcomes understandable through text and semantic announcements independent of color or sound; provide web manual-code entry when camera scanning is unavailable.

UX-DR26: Support narrow-phone and desktop public discovery and checkout; responsive management summaries retain all monetary fields and export, the web door desk works on tablet or laptop, and the Expo scanner is portrait-first with a clear connected-only/offline state.

UX-DR27: Use a print-capable web device for paper preparation; the printed list must have readable text and room for marks at actual printer size.

UX-DR28: Keep the scan result region persistent beneath camera framing and accept another scan only after the previous outcome is perceivable; a disconnected scanner never claims a valid admission.

UX-DR29: Confirm provisional venue-grid ordering and scheduled-publication feedback with El Taller before public release; do not ship an admission-correction control until its authority, audit, and confirmation rules are agreed.

### FR Coverage Map

FR1: Epic 2 - Venue-scoped event management.
FR2: Epic 2 - Independent performances and price defaults.
FR3: Epic 2 - Private preview and independent publication.
FR4: Epic 2 - Per-performance sales stages and capacity.
FR5: Epic 2 - Ticket type and per-order limit.
FR6: Epic 2 - Public venue and event discovery.
FR7: Epic 3 - Availability and complete price display.
FR8: Epic 3 - Online payment and unique ticket issuance.
FR9: Epic 3 - Buyer confirmation and sale notifications.
FR10: Epic 3 - Coupons and invitations.
FR11: Epic 4 - Read-only artist access to associated sales.
FR12: Epic 4 - Shared ticket-level reports and exports.
FR13: Epic 3 - Venue payment destination and original sale history.
FR14: Epic 4 - Manual rendition status.
FR15: Epic 5 - Shared digital admission through scanner and web.
FR16: Epic 5 - Duplicate-use evidence.
FR17: Epic 5 - Paper admission, pending decisions, and backfill.
FR18: Epic 5 - Connected and offline cash door sales.
FR19: Epic 1 (primary), Epics 4 and 5 (scoped extensions) - Venue administration first, then event-scoped artist and performance-scoped door assignments when those records exist.

## Epic List

### Epic 1: Access to Venues and Assigned Work

Platform administrators grant venue access, and assigned administrators enter a workspace limited to their venues. This establishes the identity and authorization boundary used when artists and door workers are assigned to events and performances in later epics.

**FRs covered:** FR19.

**Implementation notes:** Establish only the application foundation needed for real venue assignment and sign-in flows. A minimal role-scoped workspace shows each administrator their assigned venues and lets a platform administrator verify assignments. Enforce scope in Django services from the start; event and performance assignments are added once those entities exist.

### Epic 2: Publish Events and Performance Offers

Venue administrators prepare events, performances, ticket allocations, and publication schedules; they preview drafts while visitors discover only public offers.

**FRs covered:** FR1, FR2, FR3, FR4, FR5, FR6.

**Implementation notes:** Catalog services own publication and stage timing; private preview and public reads have separate authorization. The complete event and offer workflow is usable before checkout exists.

### Epic 3: Buy and Receive Tickets

Authorized venue administrators prepare coupons and invitations and verify the venue payment destination; buyers then review availability and complete price, pay into that account or redeem an invitation, and receive uniquely identified tickets and confirmation.

**FRs covered:** FR7, FR8, FR9, FR10, FR13.

**Implementation notes:** Checkout, pricing, capacity holds, Mercado Pago reconciliation, idempotent fulfillment, and the notification outbox are delivered together. Include venue payment destination setup or verification before live checkout. Historical original amounts and adjustment provenance remain separate.

### Epic 4: Inspect and Reconcile Sales

Venue administrators and associated artists inspect and export the same ticket-level sales evidence, and administrators record a performance's human-managed rendition.

**FRs covered:** FR11, FR12, FR14; FR19 artist-assignment extension.

**Implementation notes:** Shared reports read the sale-time ledger from Epic 3. Artist views remain read-only; rendition records a status without moving money.

### Epic 5: Admit Attendees and Record Door Sales

Venue administrators select a performance's paper or digital admission mode and record pending-buyer decisions; assigned door staff validate tickets through connected mobile or web tools when in digital mode, and staff enter cash sales and paper attendance, including later backfill.

**FRs covered:** FR15, FR16, FR17, FR18; FR19 door-assignment extension.

**Implementation notes:** One atomic admission service serves web and Expo. Mode selection and locking are explicit per performance; paper and digital marking are never simultaneous. Pending-payment exceptions, cash-sale admission, and audited backfill complete the door workflow.

### Epic 6: Price Categories, Global Configuration, and Management Dashboard

Venue administrators price each performance with named categories and a fixed ARS service charge; superusers govern platform-wide defaults; managers work from a dashboard-style event list and editor; visitors browse a public event grid.

**FRs covered:** FR1, FR2, FR4 (revised), FR5 (revised), FR7, FR19, FR20 (new).

**Implementation notes:** Approved in `sprint-change-proposal-2026-11-27.md`. Its stories live in the v7 ticket tree: `_bmad-output/initiative-ticketera-popular/tickets/epic-price-categories-dashboard/`. This file is not updated with them.

## Epic 1: Access to Venues and Assigned Work

Platform administrators grant venue access, and assigned administrators enter a workspace limited to their venues. This establishes the identity and authorization boundary used when artists and door workers are assigned to events and performances in later epics.

### Story 1.1: Grant and Revoke Venue Administration [FR19]

As a platform administrator,
I want to grant and revoke a person's administrator access to a venue,
So that the venue has an accountable team that can enter its own workspace.

**Acceptance Criteria:**

**Given** a platform administrator and an existing user
**When** the administrator grants access to El Taller
**Then** the user can sign in and see El Taller in a minimal workspace
**And** the assignment is visible to the platform administrator.

**Given** a user assigned to El Taller only
**When** they request another venue directly through the API or web workspace
**Then** access is denied without revealing protected details
**And** the check is enforced by the Django service.

**Given** an active venue assignment
**When** the platform administrator revokes it
**Then** the user cannot access that venue on the next protected request
**And** the workspace shows a clear access state.

**Given** the first application setup
**When** this story is delivered
**Then** compatible patch versions of the architecture's Django, DRF, PostgreSQL, Next.js, Tailwind, and shadcn/ui stack support this flow, with Django Admin used for platform assignments
**And** only user, venue, and venue-membership entities required by this story are created.

**Given** the initial API boundary
**When** protected venue operations are exposed
**Then** versioned REST routes use stable opaque IDs and consistent machine-readable error codes with human messages
**And** thin DRF adapters call Django read/write services without a selectors layer or presentation-layer business-table writes.

### Story 1.2: Select an Assigned Venue [FR19]

As a venue administrator,
I want to choose among my assigned venues and see which one is active,
So that my subsequent work stays within the intended venue.

**Acceptance Criteria:**

**Given** an administrator assigned to two venues
**When** they sign in or change venue
**Then** the workspace lists only those venues and states the active one
**And** subsequent protected requests use the chosen venue scope.

**Given** an administrator with no active venue assignments
**When** they enter the workspace
**Then** they see a no-assignment message with a route to seek access
**And** no unrelated venue details are loaded.

**Given** a venue-selection request fails or access is revoked mid-session
**When** the workspace receives the failure
**Then** it shows a retry or access message and a route back to available venues
**And** it does not continue displaying stale protected content as active.

**Given** keyboard or screen-reader access to venue selection
**When** the administrator changes the active venue
**Then** focus order, visible focus, and control names make the current scope perceivable
**And** access outcomes are stated in text rather than color alone.

## Epic 2: Publish Events and Performance Offers

Venue administrators prepare events, performances, ticket allocations, and publication schedules; they preview drafts while visitors discover only public offers.

### Story 2.1: Create and Maintain a Venue Event [FR1]

As a venue administrator,
I want to create and edit an event for my active venue,
So that visitors can later discover accurate information about the work and its artists.

**Acceptance Criteria:**

**Given** an administrator with an active venue
**When** they save an event with title, associated artists, description, and images
**Then** the event belongs to that venue and starts as a draft
**And** associated artists can have notification contact details, while invalid fields retain entered values with field-specific errors.

**Given** a saved event in the administrator's venue
**When** they update or deactivate it
**Then** authorized reads reflect the change
**And** another venue's administrator cannot change it through the UI or API.

**Given** an event I administer
**When** I configure a fixed per-ticket service fee or percentage fee
**Then** the event saves that rule for its offers
**And** the fee remains distinguishable from each performance's base ticket price.

**Given** media cannot load in an authorized preview
**When** the event detail is displayed
**Then** essential title and performance information remain readable
**And** the image failure has a nonblocking fallback.

### Story 2.2: Configure Independent Performances [FR2, FR5]

As a venue administrator,
I want to add performances with their own date, capacity, price, and order limit,
So that each occurrence can be offered accurately.

**Acceptance Criteria:**

**Given** an event with an optional default price
**When** the administrator creates a performance
**Then** its price is stored explicitly, prefilled from the default when present
**And** later edits to the default do not change existing performance prices.

**Given** a published event
**When** the administrator adds another performance
**Then** the new performance remains independently configurable and unpublished until released
**And** its date and time are entered and shown with the venue timezone stated.

**Given** one ticket type per performance and an event-level maximum per order
**When** a configuration exceeds capacity, has nonpositive pricing where a paid offer is required, or sets an invalid order limit
**Then** the editor identifies the affected field and does not save an invalid offer
**And** unsaved input remains available for correction.

### Story 2.3: Schedule Performance Sales Stages [FR4]

> **Superseded (2026-11-28).** Replaced by Epic 6 stories 4 (sales without stages, optional opening) and 5 (price categories), and Backlog 6.B1 (presale redesign). See `sprint-change-proposal-2026-11-27.md`.

As a venue administrator,
I want to allocate tickets to timed price stages for each performance,
So that presales open at the planned times without overselling.

**Acceptance Criteria:**

**Given** a performance with capacity and one ticket type
**When** the administrator configures stage opening times, prices, and allocations
**Then** the schedule is saved only if allocations fit capacity and opening times form a valid order
**And** another performance may have a different schedule.

**Given** an open stage with unsold allocation
**When** the next stage's scheduled time arrives
**Then** unsold tickets become available at the next stage's price
**And** the old price no longer applies to those tickets.

**Given** the current stage sells out before the next scheduled opening
**When** a visitor requests availability
**Then** sales are paused until that opening time
**And** the next stage does not open early.

### Story 2.4: Preview and Publish Events and Performances [FR3]

As a venue administrator,
I want to preview and independently publish my event and performances,
So that I can check the public offer before it becomes visible.

**Acceptance Criteria:**

**Given** a draft event
**When** its venue administrator opens the grid or event detail preview
**Then** it is clearly labeled private and shows the current saved content
**And** an anonymous visitor or another venue's administrator cannot access it by direct link.

**Given** an event with configured performances
**When** the administrator publishes now or schedules event publication and separately publishes a performance
**Then** Django server time determines each public state independently
**And** `publication-status` shows draft, scheduled, public, or hidden with the effective time.

**Given** a visible performance whose sale has not opened
**When** the public page renders
**Then** the performance is visible with a not-yet-open state
**And** no checkout action is offered prematurely.

**Given** scheduled publication has passed
**When** the administrator checks the event
**Then** the workspace shows the effective public or blocked state rather than assuming publication succeeded
**And** public caches cannot expose a draft.

### Story 2.5: Discover Published Venue Offers [FR6, FR7]

As a visitor,
I want to browse a venue and its published events and performances,
So that I can choose the correct date and understand when tickets are offered.

**Acceptance Criteria:**

**Given** El Taller has published and unpublished events
**When** a visitor opens its public URL
**Then** only published event cards and public performances are returned
**And** direct links to unpublished records reveal no protected details.

**Given** a published event with multiple public performances
**When** the visitor opens its detail page
**Then** the description, images, artists, performance date and time, availability, current price where saleable, and one clear action per offer are visible
**And** unavailable offers show not-yet-open, paused, exhausted, or closed state and the next opening time when applicable.

**Given** a narrow phone, empty venue, loading state, or failed media request
**When** the public page renders
**Then** the layout remains readable with explicit loading, empty, and failure states
**And** essential information is not carried solely by images or color.

**Given** the installed shadcn/ui theme and a published event with artwork
**When** the public grid and detail are checked on narrow phone and desktop
**Then** typography, Tailwind spacing, focus indication, keyboard order, screen-reader names, and theme/image-overlay contrast meet the WCAG 2.2 AA target
**And** the provisional grid ordering is confirmed with El Taller before public release.

## Epic 3: Buy and Receive Tickets

Authorized venue administrators prepare coupons and invitations and verify the venue payment destination; buyers then review availability and complete price, pay into that account or redeem an invitation, and receive uniquely identified tickets and confirmation.

### Story 3.1: Review an Authoritative Ticket Price [FR7]

As a buyer,
I want an itemized price for my selected performance and quantity,
So that I know the full cost before committing to an order.

**Acceptance Criteria:**

**Given** an available performance stage and a valid quantity within the event limit
**When** I request a quote
**Then** the server returns original ticket price, quantity, zero discount, service fee, and total in ARS
**And** a fixed fee or percentage fee uses the event's configured rule and integer minor units.

**Given** a valid quote
**When** the buyer changes quantity
**Then** the checkout `price-breakdown` presents and recalculates each amount from server-confirmed values
**And** the total change is announced accessibly without moving keyboard focus on narrow phone and desktop layouts.

**Given** the stage changes, sales close, or the requested quantity becomes unavailable
**When** the buyer proceeds with an older quote
**Then** checkout requires a fresh server quote and review before payment
**And** it does not silently accept the old price or availability.

### Story 3.2: Create and Limit Coupons and Invitations [FR10]

As a venue administrator,
I want to create event-scoped discount coupons with a ticket-use limit,
So that I can offer promotions and controlled free invitations.

**Acceptance Criteria:**

**Given** an event I administer
**When** I create a percentage or fixed-amount coupon with a maximum ticket-use count
**Then** it applies to the event's performances and displays its configured terms
**And** another venue's administrator cannot view or change it.

**Given** a fixed discount greater than a ticket's base price
**When** the coupon is quoted
**Then** the ticket price floors at zero
**And** a partial discount never reduces the service fee.

**Given** a partial percentage discount and percentage service fee
**When** the coupon quote is calculated
**Then** the fee remains a percentage of the original undiscounted ticket price
**And** the buyer sees separate original price, discount, fee, and total rows.

**Given** a 100% invitation coupon
**When** its price is quoted
**Then** both ticket price and service fee are zero
**And** the quote identifies that no payment step is needed.

### Story 3.3: Reserve an Available Order [FR4, FR5, FR8, FR10]

As a buyer,
I want my chosen tickets and coupon uses reserved while I pay,
So that another simultaneous checkout cannot take the same allocation.

**Acceptance Criteria:**

**Given** an available stage, capacity, valid quantity, and optional coupon
**When** I start checkout
**Then** one database transaction locks capacity, stage allocation, and coupon uses together and creates an order hold
**And** the order snapshots the quoted stage, price, discount, fee, and total.

**Given** simultaneous orders for the last tickets or coupon uses
**When** reservations race
**Then** only available allocation and permitted uses are reserved
**And** rejected buyers receive a clear quantity or coupon message without oversell.

**Given** a requested quantity above the event's per-order maximum
**When** I try to reserve it
**Then** the order is rejected with the allowed maximum stated
**And** the limit applies to this order rather than forbidding a later separate order.

**Given** an unpaid hold reaches 15 minutes
**When** expiry is processed or availability is requested
**Then** its capacity and coupon uses are released once
**And** the expired order cannot be paid on the stale hold.

### Story 3.4: Redeem a Free Invitation and Issue Tickets [FR8, FR10]

As a buyer with an invitation,
I want to receive normal admission tickets without a payment attempt,
So that my free place can be admitted like any paid ticket.

**Acceptance Criteria:**

**Given** a valid 100% coupon and reserved order
**When** I confirm the invitation
**Then** each discounted ticket consumes one coupon use and one ticket is issued per admission
**And** no Mercado Pago payment attempt is created.

**Given** the same confirmation is retried or a coupon limit is reached concurrently
**When** the issuance command runs
**Then** the order produces at most one set of tickets within the limit
**And** failed attempts do not leave valid tickets or consumed uses.

**Given** an issued ticket
**When** its identifiers are generated
**Then** it has a globally unique random eight-character uppercase human code excluding ambiguous characters and a separate opaque random QR token
**And** uniqueness constraints and collision retry prevent repetition without embedding buyer data.

### Story 3.5: Start Payment to the Venue Account [FR8, FR13]

As a venue administrator,
I want to verify the venue payment destination before paid checkout,
So that buyers pay the correct cultural space.

**Acceptance Criteria:**

**Given** a venue with provisioned Mercado Pago credentials
**When** an authorized administrator checks the payment setup
**Then** the workspace shows whether the destination is ready without exposing secrets
**And** paid checkout remains unavailable until the venue account is verified.

**Given** a reserved paid order at a ready venue
**When** the buyer starts payment
**Then** Django creates a Checkout Pro attempt for the venue account and returns a redirect
**And** the attempt records its order reference and sale-time amount without issuing a ticket.

**Given** the buyer returns from Mercado Pago
**When** the browser loads the order
**Then** the return alone does not approve payment or issue tickets
**And** the buyer sees the current server-known state.

### Story 3.6: Reconcile Approved Payments and Fulfill Once [FR8, FR9, FR13]

As a buyer,
I want a confirmed payment to issue my exact tickets once,
So that retries and repeated webhooks cannot duplicate admission rights.

**Acceptance Criteria:**

**Given** a Mercado Pago webhook or authorized staff refresh
**When** Django validates the webhook where applicable and fetches authoritative provider state
**Then** one idempotent reconciliation service records pending, failed, or approved outcome
**And** unconfirmed or failed attempts issue no valid tickets.

**Given** confirmed approval within a valid reservation
**When** reconciliation runs
**Then** the existing issuance path creates one ticket per admission at the locked sale-time terms
**And** repeated signals create no additional order, ticket, or coupon use.

**Given** issuance succeeds
**When** its transaction commits
**Then** buyer confirmation and authorized sale-notification outbox entries commit atomically with the tickets
**And** provider deductions remain separate from original ticket price and fee.

### Story 3.7: Resolve a Late Payment Approval Safely [FR8, FR13, FR17]

As a venue administrator,
I want late approvals to be visible without exceeding capacity,
So that I can resolve paid orders that cannot receive tickets.

**Acceptance Criteria:**

**Given** payment approval after a 15-minute hold expired
**When** reconciliation processes it
**Then** capacity, current applicable stage allocation, and coupon uses are reacquired atomically at the order's locked sale-time terms
**And** tickets issue only if all remain available.

**Given** reacquisition cannot succeed
**When** approval is recorded
**Then** the order becomes paid-unfulfilled with no valid ticket
**And** authorized staff see an exception requiring a documented operating resolution.

**Given** a later refund, cancellation, chargeback, or processor deduction
**When** the outcome is imported or recorded
**Then** its adjustment is retained separately from original sale amounts and payment outcome
**And** ticket validity remains explicit and unchanged unless an authorized operation under a documented policy changes it.

### Story 3.8: Check Order and Ticket Status [FR7, FR8]

As a buyer,
I want a trustworthy order-status page after payment or invitation,
So that I know whether I have valid tickets and what to do next.

**Acceptance Criteria:**

**Given** an order link
**When** I open its status page
**Then** approved, pending, failed, and paid-unfulfilled states are distinct with plain Argentine Spanish next steps
**And** valid ticket identifiers appear only after server-confirmed issuance.

**Given** the browser returns before webhook reconciliation or the network fails
**When** the page loads or refreshes
**Then** it shows a pending or retry state rather than claiming purchase confirmation
**And** repeated refreshes cannot duplicate fulfillment.

**Given** a changed stage or exhausted coupon during checkout
**When** a new quote cannot be honored
**Then** the page explains the specific issue and offers a safe route to review or remove the coupon
**And** it does not display a stale total as payable.

### Story 3.9: Deliver and Retry Ticket Notifications [FR9]

As a buyer,
I want a confirmation containing every issued ticket and the full price breakdown,
So that I can present admission proof and retain the purchase record.

**Acceptance Criteria:**

**Given** an issued order
**When** the durable worker sends buyer confirmation
**Then** the email has one QR and human-readable code per ticket plus original price, discount, fee, and total
**And** venue administrators and associated artist contacts receive notifications according to the launch-approved recipient rule.

**Given** email delivery fails or is retried
**When** staff inspect or resend it
**Then** the delivery state and retry are visible, and the same issued tickets are sent
**And** no new order or ticket is created.

**Given** the buyer did not receive the email
**When** they reopen their order-status link or contact the venue with the order reference
**Then** they have a recovery route to their existing tickets
**And** private ticket details are disclosed only through authorized access.

### Story 3.10: Operate Paid Checkout Reliably [FR8, FR9, FR13]

As a venue administrator,
I want the paid checkout service to be deployable and observable,
So that payment and fulfillment failures can be found and recovered before sales open.

**Acceptance Criteria:**

**Given** staging and production environments
**When** API, web, and durable mail worker are deployed
**Then** each uses separate credentials and data with managed PostgreSQL, durable media, backups, and secrets outside source
**And** the configured venue payment destination is isolated by environment.

**Given** a payment, fulfillment, or worker failure
**When** operators inspect the recorded event
**Then** it has a correlation ID and enough state to retry or reconcile safely
**And** buyer identity and secrets are not exposed in the log.

**Given** a staging payment rehearsal
**When** the same webhook is redelivered and mail delivery retries
**Then** the final order has one set of tickets and one logical notification per recipient
**And** the provider API path, paid-unfulfilled response, refund and chargeback treatment, notification recipients, and buyer-data retention are decided before production payments are enabled.

## Epic 4: Inspect and Reconcile Sales

Venue administrators and associated artists inspect and export the same ticket-level sales evidence, and administrators record a performance's human-managed rendition.

### Story 4.1: Assign Read-Only Artist Access [FR11, FR19]

As a venue administrator,
I want to grant an artist or ensemble member access to a specific event,
So that they can inspect only the event and sales relevant to them.

**Acceptance Criteria:**

**Given** an event in my venue and an artist account
**When** I grant or revoke event access
**Then** the artist's workspace lists only their currently assigned events
**And** the changed permission takes effect on the next protected request.

**Given** an artist with access to one event
**When** they open that event's configuration or sales route
**Then** they can read it but cannot edit event, performance, stage, coupon, or price data
**And** direct links or API requests to unrelated events reveal no protected information.

**Given** an artist has no assignments or a request is denied
**When** they enter the workspace
**Then** they see a clear no-assignment or access message
**And** no other venue's data appears during loading or error states.

### Story 4.2: Inspect Shared Ticket-Level Sales [FR11, FR12, FR13]

As an authorized artist or venue administrator,
I want to inspect ticket-level sales and totals from one ledger,
So that we can reconcile the same evidence.

**Acceptance Criteria:**

**Given** online paid orders, invitations, cash sales if present, and later adjustments
**When** I open an authorized event or performance report
**Then** it shows sale date, channel, base price, discount, fee, total, payment outcome, and event and performance totals
**And** original sale-time values remain unchanged by later pricing edits or adjustments.

**Given** an artist viewer
**When** they filter by performance or channel
**Then** they see only their event's authorized rows and already-collected buyer fields
**And** filtering does not change the underlying historical totals.

**Given** no sales, delayed refresh, refund, or failed report request
**When** the report renders
**Then** it shows a clear empty, dated stale-data, adjustment, or retry state
**And** it never silently presents old totals as current.

### Story 4.3: Export the Same Sales Evidence [FR12]

As an authorized artist or venue administrator,
I want to download the ticket-level sales record,
So that I can use the same facts in a human settlement.

**Acceptance Criteria:**

**Given** an authorized report scope and filters
**When** I export a spreadsheet
**Then** each included ticket has its sale date, performance, channel, sale-time ticket price, discount, fee, total, and payment outcome
**And** exported totals reconcile to the report's backend facts.

**Given** a read-only artist or a narrow web screen
**When** I use the report
**Then** export remains available and row summaries retain every monetary amount and label
**And** the artist cannot mutate sales through the export route.

**Given** an unauthorized event or failed export
**When** export is requested
**Then** the service denies unrelated data or shows a retryable error
**And** no additional buyer fields are collected merely to populate the file.

### Story 4.4: Mark a Performance Rendered [FR14]

As a venue administrator,
I want to mark a performance rendered after human settlement,
So that artists and the venue can see the same completion status.

**Acceptance Criteria:**

**Given** an authorized administrator viewing a performance report
**When** they confirm a rendition change identifying that performance
**Then** one performance-level rendered state and its recorded time are saved
**And** the report shows it to administrators and associated artists.

**Given** an artist viewer or administrator of another venue
**When** they attempt the change through web or API
**Then** the command is denied
**And** the prior state remains visible.

**Given** saving the change fails
**When** the administrator returns to the report
**Then** the prior state remains shown with a retry path
**And** no transfer of money or receipt verification is implied.

## Epic 5: Admit Attendees and Record Door Sales

Venue administrators select a performance's paper or digital admission mode and record pending-buyer decisions; assigned door staff validate tickets through connected mobile or web tools when in digital mode, and staff enter cash sales and paper attendance, including later backfill.

### Story 5.1: Assign Staff to a Performance Door [FR19]

As a venue administrator,
I want to assign and revoke door access for a specific performance,
So that only authorized workers handle its admissions and cash sales.

**Acceptance Criteria:**

**Given** a performance in my venue and a staff account
**When** I assign that account to the door
**Then** their workspace lists that performance with its active venue and local start time
**And** they cannot see unrelated performances or buyer details.

**Given** an assignment is revoked or a direct link targets another performance
**When** the worker requests a protected door route or API operation
**Then** the service denies it without leaking the record
**And** the client displays a clear permission state and route back to assigned work.

### Story 5.2: Validate and Admit a Ticket Once [FR15, FR16, FR17]

As a door worker,
I want a definitive admission result for a ticket,
So that I can admit a valid holder and explain a duplicate without marking entry twice.

**Acceptance Criteria:**

**Given** an assigned performance in digital mode and a valid unused ticket
**When** the shared admission service receives its QR token or human code
**Then** it atomically records one admission and returns a clear admitted result with time and performance
**And** the first digital mark locks that performance into digital mode.

**Given** concurrent or repeated validation of the same ticket
**When** the service processes the requests
**Then** only one admission record is created
**And** duplicate results show authorized staff the purchaser, order ticket count, and first admission time.

**Given** admission-correction authority and audit rules are not yet agreed with El Taller
**When** this service is released
**Then** no correction command is exposed to door staff
**And** the operating decision is required before any later correction control is added.

**Given** an unknown, invalid, wrong-performance, pending-payment, or paper-mode ticket
**When** the worker attempts digital admission
**Then** the ticket is not marked admitted
**And** the result states the reason without exposing buyer details outside authorized scope.

### Story 5.3: Search and Admit at the Web Door Desk [FR15, FR16]

As a door worker using a laptop or tablet,
I want to find a ticket by buyer name or short code and admit it,
So that I can work when scanning is impractical.

**Acceptance Criteria:**

**Given** an assigned digital-mode performance
**When** I search by buyer name or short code
**Then** results show the performance and current admission status before any action
**And** only tickets within my assignment are returned.

**Given** a search result
**When** I confirm admission
**Then** the desk calls the shared admission service and shows its definitive result
**And** a duplicate displays the same authorized evidence as a scan, with a legible selectable short code.

**Given** timeout, offline, empty result, or save failure
**When** the desk cannot confirm an admission
**Then** it shows an explicit retry or no-result state and retains ticket context
**And** it never claims the visitor was admitted.

### Story 5.4: Scan QR Tickets on a Connected Phone [FR15, FR16]

As a door worker with an assigned performance,
I want to scan a ticket QR in the Expo app,
So that I can keep the entrance line moving with reliable outcomes.

**Acceptance Criteria:**

**Given** a connected device and assigned digital-mode performance
**When** I scan a QR
**Then** the Expo SDK 58-series app calls the same Django admission service as the web desk and shows a large, persistent result beneath the camera framing
**And** it accepts another scan only after I can perceive the previous result.

**Given** admitted, duplicate, pending, invalid, wrong-performance, or timeout outcomes
**When** the response appears
**Then** text and semantic announcements distinguish them without relying on color or sound
**And** native semantic colors and contrast support the text while duplicate purchaser details remain available only to authorized staff.

**Given** the device is offline or the request times out
**When** I try to scan or retry
**Then** the app shows “Sin confirmar” with a safe retry or web-manual-entry route
**And** it never assumes admission succeeded or creates a duplicate mark.

**Given** the measured connected pilot load
**When** a valid scan is completed during the door rehearsal
**Then** a definitive result appears within two seconds
**And** VoiceOver, TalkBack, dynamic type, and reduced motion remain usable.

### Story 5.5: Close Online Sales and Prepare Paper Admission [FR17]

As a venue administrator,
I want to choose paper mode and print an accurate admission snapshot,
So that staff can work from a controlled list when paper is the chosen method.

**Acceptance Criteria:**

**Given** a performance not yet locked to digital mode
**When** I inspect pending payment attempts and confirm closing online sales
**Then** new online checkout attempts stop while existing attempts remain in their recorded states
**And** the confirmation identifies the affected performance.

**Given** online sales are closed
**When** I explicitly confirm printing the locking paper list for the named performance
**Then** the performance locks to paper mode and the document records event, performance, generation time, and snapshot status
**And** confirmed tickets and pending attempts are in separate labeled sections with room for handwritten marks.

**Given** a performance locked to paper or digital mode
**When** staff try the opposing admission mode
**Then** the action is blocked with an explanation
**And** the historical mode and admission facts remain intact.

**Given** the venue's actual print device
**When** staff rehearse printing
**Then** essential text and marking space are legible at that printer size
**And** navigation and interactive screen controls are absent from print.

### Story 5.6: Record a Pending-Buyer Door Decision [FR17]

As a venue administrator at the door,
I want to record how a pending online buyer was handled,
So that later payment results do not erase what occurred in person.

**Acceptance Criteria:**

**Given** a buyer on a paper list with a pending attempt
**When** connectivity permits a current-status check
**Then** the interface shows that status and the list's snapshot time
**And** it does not silently rewrite the printed snapshot.

**Given** an administrator decides whether to admit that pending buyer
**When** they record the manual decision and its context
**Then** the decision and any actual admission are audited separately from payment approval
**And** a later failed payment cannot delete the historical admission.

**Given** a door worker without venue-administrator authority
**When** they try to record a pending-buyer exception
**Then** the command is denied with a route to escalate
**And** no ticket is treated as valid merely because payment is pending.

### Story 5.7: Backfill Paper Attendance [FR17]

As a venue manager,
I want to enter paper-marked attendance after a performance,
So that the digital record reflects who actually entered.

**Acceptance Criteria:**

**Given** a paper-mode performance and its printed snapshot
**When** I enter the marked ticket admissions
**Then** each entry is saved as an audited historical admission with the paper source
**And** payment and original sale facts remain unchanged.

**Given** a ticket was already backfilled or a mark is invalid
**When** I submit it again
**Then** the service prevents an accidental duplicate and identifies the affected row
**And** previously saved admissions remain intact.

**Given** connectivity or save fails during backfill
**When** the form reports failure
**Then** my entered marks remain in the form for retry
**And** no unsaved mark is displayed as recorded.

### Story 5.8: Record Connected Cash Sales and Admission [FR18]

As an assigned door worker,
I want to record a cash sale while connected,
So that the venue's sales record includes walk-up buyers and their entry.

**Acceptance Criteria:**

**Given** an assigned performance on its performance date
**When** I enter ticket quantity and cash collected and confirm once
**Then** the sale is recorded with cash provenance and one admission per ticket in the same transaction
**And** the door desk shows the saved result without requiring QR or a separate paper mark.

**Given** a retry after an uncertain network response
**When** I submit the same cash-sale command
**Then** an idempotency key prevents duplicate sale or admission records
**And** an unconfirmed save retains entered details without claiming success.

**Given** a user outside the assigned performance
**When** they request the cash-sale action
**Then** the service denies it
**And** no buyer or financial details are exposed.

### Story 5.9: Backfill Offline Cash Sales [FR18]

As a venue manager,
I want to enter cash sales made while the door was offline,
So that the historical record matches the money collected and people admitted.

**Acceptance Criteria:**

**Given** venue staff collected cash and admitted buyers offline
**When** I later enter each sale with its actual performance date and amount
**Then** the system records distinct offline-cash provenance and corresponding admission once
**And** online sales and paper attendance remain separate report facts.

**Given** backfilled sales exceed the configured capacity
**When** I submit the actual sale
**Then** the system warns about the overage but permits the historical fact to be saved
**And** it does not retroactively claim the offline admission decision was made by software.

**Given** a save failure or repeated backfill request
**When** I retry
**Then** entered data remains available and an idempotency key prevents duplicate records
**And** only confirmed saves appear in reports.

### Story 5.10: Rehearse First-Event Readiness [FR15, FR17, FR18]

As a venue administrator,
I want the full purchase and door operation rehearsed before the first paid event,
So that staff know the confirmed workflow and the recovery path under pressure.

**Acceptance Criteria:**

**Given** the first-event configuration and assigned staff
**When** a rehearsal covers paid purchase, invitation, email recovery, QR admission, web lookup, paper preparation, pending-buyer decision, cash sale, and backfill
**Then** the team records observed results and any unresolved blocker
**And** no paid launch is declared ready while a critical purchase or admission flow fails.

**Given** a backup and a staging copy of operational data
**When** a restore rehearsal is performed
**Then** the database can be restored and checked against expected orders, tickets, and admissions
**And** recovery objectives and the hosting provider are recorded before launch commitment.

**Given** El Taller's door rehearsal
**When** staff try the chosen performance mode and printer or scanner at expected load
**Then** the two-second connected scan target, paper legibility, pending-payment layout, offline capacity procedure, and access boundaries are checked
**And** exact event dates, owners, and remaining feasibility gaps are recorded for the launch decision.
