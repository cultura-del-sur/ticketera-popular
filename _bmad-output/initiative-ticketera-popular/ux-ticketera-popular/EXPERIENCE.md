---
name: Ticketera Popular
status: final
sources:
  - ../../planning-artifacts/prds/prd-ticketera-popular-2026-11-10/prd.md
  - ../architecture-ticketera-popular/architecture-ticketera-popular.md
created: 2026-11-11
updated: 2026-11-11
---

# Ticketera Popular — Experience Spine

## Foundation

Multi-surface pilot: responsive Next.js public site and role-scoped management interface, plus an internet-connected Expo scanner. Django Admin remains an internal platform surface. The web inherits shadcn/ui behavior where applicable; the scanner inherits native platform conventions. [DESIGN.md](DESIGN.md) owns visual identity. The pilot is a consumer purchase experience and an operational tool for El Taller; a door worker may act under queue pressure.

## Information Architecture

The [checkout reference](mockups/checkout.html) shows quantity and price review; the [scanner reference](mockups/scanner.html) shows camera framing and a persistent admitted result. Other surfaces are specified by the tables below. The spines take precedence if a mock conflicts with them.

| Surface | Entry | Job and destination |
| --- | --- | --- |
| Venue grid | Public venue URL; admin preview | Discover published events; open event detail. Admins can identify private previews. |
| Event detail | Venue card or direct public link | Read event information and choose a published performance. |
| Performance offer | Event detail | Compare date, availability, current stage price; proceed to checkout or understand when sales open. |
| Checkout | Available offer | Set quantity, enter buyer information, apply coupon, review `price-breakdown`, leave for Mercado Pago. |
| Order status | Payment return link or email link | See pending, approved, failed, or exceptional outcome; access valid ticket only after approval. |
| Ticket email | Approved order or invitation | Present one QR and short code per ticket with the same cost breakdown. |
| Venue workspace | Venue administrator sign-in | Select venue; reach events, sales, access assignments, and door work. |
| Event editor | Venue workspace | Edit event and independent performances, stages, coupon, and publication. Preview event. |
| Sales report | Event or performance workspace; artist sign-in | Inspect shared ticket-level history, export, and see rendition state. |
| Web door desk | Assigned performance | Search name or short code, check status, record digital admission or cash sale. |
| Scanner | Assigned performance in Expo | Scan QR, receive definitive `admission-result`, retry on timeout. |
| Paper preparation | Performance workspace | Review pending attempts, close online sales, choose paper mode, print `paper-list`. |
| Paper backfill | Performance workspace | Enter paper attendance and offline cash sales after the performance. |

Venue admins can switch among their venues; every surface states the active venue and performance. Artists see only associated events and reports. Door staff see only assigned performances. A direct link outside one's scope returns an access-denied message without leaking the record.

## Voice and Tone

Use clear Argentine Spanish with explicit nouns, amounts in ARS, and local performance times. Buyer messages explain what happened and what can happen next; staff messages separate recorded facts from actions still needed. Examples: “El pago está pendiente. Todavía no hay entradas válidas”; “Entrada ya registrada a las 20:14”; “No pudimos confirmar el ingreso. Reintentá la consulta”. Do not say “Compra confirmada” on browser return before server confirmation.

## Component Patterns

| Component | Behavioral contract |
| --- | --- |
| `offer-card` | Opens the selected published performance; the action is disabled or replaced with the next opening time when unavailable. Admin preview never starts a public checkout for a draft. |
| `price-breakdown` | Recalculates from server-confirmed values after quantity or coupon changes. A changed stage or exhausted allocation requires a fresh review before payment. |
| `status-banner` | Announces pending, error, or exception with an explicit next step. Does not treat payment redirect as proof of approval. |
| `admission-result` | Shows one definitive outcome from the admission service. Duplicate shows authorized purchaser, order ticket count, and first admission time. Timeout is a retry state, never assumed success. |
| `sales-table` | Filters by performance and channel without changing historical values; export uses the same backend facts. Artist rows are read-only. |
| `publication-status` | Shows draft, scheduled, public, or hidden status for event and each performance independently. [ASSUMPTION] Scheduled publication presents the effective date and a checkable post-publication state. |
| `paper-list` | Snapshot separates confirmed tickets from pending attempts. Printing locks paper mode and records the generation time; later approvals require current-status checking and a documented door exception. |

## State Patterns

| Surface | States that must be explicit |
| --- | --- |
| Venue grid and event detail | Loading; no published events or performances; unpublished direct link; media failure; admin-only preview. |
| Venue workspace | Loading; no assigned venues or events; venue-selection failure; revoked access. Each state offers retry, return to venue selection, or a clear access message as appropriate. |
| Performance offer | Not yet open; available; sold-out pause until next stage; exhausted; sales closed; price changed during checkout. |
| Checkout and order status | Coupon invalid or exhausted; quantity unavailable; payment pending, failed, approved, or paid-unfulfilled; network interruption; return before webhook reconciliation. |
| Ticket email | Delivery pending or retry visible to staff; each issued ticket remains individually identifiable. If email does not arrive, buyer can reopen the order status link or seek venue help with the order reference; staff can resend without issuing new tickets. |
| Event editor | Unsaved changes; invalid stage allocation; draft, scheduled, and public publication; permission denied. |
| Sales report | No sales; delayed refresh; adjustment or refund separate from original sale; export failure; read-only artist access. |
| Web door desk and scanner | Valid admitted; duplicate; unknown or invalid; pending payment; wrong performance; timeout or offline; permission denied. |
| Paper preparation and backfill | Pending attempts present; close-sales confirmation; mode already locked; stale snapshot; over-capacity backfill warning; saved historical admission. Save failure retains the entered marks locally in the form and offers retry; it does not claim they were recorded. |

## Interaction Primitives

- Dates and times are shown in the venue timezone; any schedule input states that timezone. Monetary input and output use ARS with unambiguous separators.
- Destructive or irreversible operational actions, including closing sales, printing the locking paper list, and marking rendition, show the affected performance and require explicit confirmation.
- Scanner accepts another scan only after staff can perceive the previous result. A timeout offers retry and keeps the same ticket context; retries remain safe against duplicate admission.
- Web door search supports short code and buyer name. Results show the performance and admission status before an admit action.
- Cash sale and paper attendance are separate actions. A same-day cash sale records admission once; backfill preserves offline facts even when capacity is exceeded.
- [ASSUMPTION] The venue grid orders upcoming performances first, then later events; confirm this with El Taller before public release.

## Accessibility Floor

- Target WCAG 2.2 AA on web; verify keyboard order, visible focus, screen-reader names, and installed theme contrast. Expo supports VoiceOver and TalkBack, dynamic type, and reduced motion.
- Availability, payment, and admission outcomes use text and semantic announcements, never color or sound alone. Scanner camera guidance has a manual code-entry route through the web door desk.
- Every form error is associated with its field and preserved values; the price total is announced after recalculation without stealing focus.
- Printed `paper-list` has readable text and room for handwritten marks; test at the venue's actual printer size.

## Responsive & Platform

Public discovery and checkout must work on narrow phones and desktop. Management tables convert to labeled row summaries on narrow web screens, preserving access to the export. The web door desk supports a laptop or tablet. The Expo scanner is portrait-first and connected; an offline device shows a clear unavailable state and does not claim a valid scan. Paper preparation and printing require a print-capable web device.

## Operational Decisions to Confirm

- **OQ-2:** Whether an event may be public with zero public performances, the confirmation of scheduled publication, and venue-grid order. The assumed ordering and feedback above are provisional.
- **OQ-6:** Who can correct a mistaken admission, what audit trail and confirmation that correction requires, and which buyer fields appear on the printed list. Do not ship a correction control until El Taller sets this rule.
- **OQ-1/OQ-7:** Offline capacity procedure, printed buyer fields, and retention require El Taller and architecture decisions before real door use or buyer data storage.
- **Payment exception:** Buyer wording and staff resolution for paid-unfulfilled orders require an operating decision before live payments.

## Key Flows

### UJ-1. Lula prepares *La Gran Obra* for sale at El Taller

1. Lula selects El Taller in the venue workspace and creates the event as a draft.
2. She adds two performances, checks each capacity and stage schedule, and previews the private event card and detail page.
3. She sets event publication and publishes each performance independently; `publication-status` states the scope and effective time of each change.
4. **Climax:** Lula opens the public venue page and sees only the performances that are actually public, with sale availability distinct from visibility.
5. Failure: a schedule is invalid or publication has not taken effect; the editor shows the exact blocking field or scheduled state without claiming that the page is public.

### UJ-2. Javi buys tickets for *La Gran Obra*

1. Javi opens El Taller's venue grid, enters the event detail, and selects a performance whose offer is available.
2. He chooses quantity within the event's per-order maximum, applies a coupon if he has one, and reviews ticket price, discount, service fee, and total in `price-breakdown`. An over-limit quantity names the allowed maximum.
3. If his coupon is a 100% invitation, the review shows zero ticket price and fee and issues a normal ticket without sending him to payment.
4. Otherwise, he continues to Mercado Pago and returns to the order status page.
5. **Climax:** After server-confirmed approval or invitation issuance, Javi receives a ticket email containing one QR and short code per admission and the same monetary breakdown.
6. Failure: if the payment is pending, failed, or approved after capacity can no longer be fulfilled, `status-banner` names that state and its next step; no valid ticket is shown prematurely. An exhausted coupon asks him to remove it or choose another valid offer.

### UJ-3. Mara checks sales for *La Gran Obra*

1. Mara signs in as an associated artist and opens the event's read-only sales report.
2. She selects a performance, compares ticket price, discounts, fees, cash and online channels, and exports the ticket-level record.
3. She checks the historical sale-time amounts after the performance and sees whether El Taller marked it rendered. Mara cannot change that state.
4. **Climax:** Mara and El Taller can point to the same sale rows and totals during their human reconciliation.
5. Failure: an export or refresh error leaves the last known report visibly dated; it never silently presents stale totals as current.

### UJ-4. Tomás admits Javi to a performance of *La Gran Obra*

1. Tomás chooses his assigned performance in the connected scanner, or uses the web door desk to search a buyer or short code.
2. He scans or submits one ticket. The service returns a definitive `admission-result` and, for a valid unused ticket, records admission once.
3. **Climax:** Tomás sees a clear admitted result before letting Javi pass; a duplicate instead shows authorized evidence of the earlier mark.
4. Failure: timeout or offline state asks Tomás to retry or follow the venue's paper procedure. Neither screen infers success. A pending buyer is escalated to the venue administrator.

### Paper admission and offline cash sale — subflow of UJ-4

1. Lula reviews pending attempts, closes new online checkout, and prints the `paper-list`, which locks paper mode for that performance.
2. Tomás marks confirmed tickets on paper. For a pending buyer, the venue administrator checks current status when possible and records a manual decision.
3. A walk-up buyer pays cash; staff decide capacity locally if offline and admit the buyer.
4. **Climax:** After the performance, Lula enters paper attendance and any offline cash sales separately; the report distinguishes those facts from online tickets and warns about over-capacity backfill without discarding it.
5. Failure: a late approval or failed pending payment remains visible in history and requires an explicit door exception or follow-up; the printed snapshot is never silently rewritten.

### Venue access — supporting flow for FR-19

1. A platform administrator grants Lula access to El Taller. Lula assigns Mara to the event's read-only sales view and Tomás to a specific performance's door tools.
2. **Climax:** Each person opens only their authorized workspace; a direct link to another venue or performance reveals no protected details.
3. Failure: a revoked or missing assignment yields an access message and a route back to the person's available work, not a partially loaded record.

### Connected cash sale — supporting flow for FR-18

1. Tomás opens the cash-sale action for his assigned performance and enters the number of admissions and the amount collected.
2. He reviews the sale and confirms it once.
3. **Climax:** The door desk shows the saved cash sale and one admission per ticket for this same-day entry.
4. Failure: if the save cannot be confirmed, the form retains the entered details for retry and does not tell staff the sale or admission succeeded.

### Manual rendition — supporting flow for FR-14

1. After El Taller and the artists reconcile the sales record, Lula opens the performance's sales report.
2. She reviews the historical totals and confirms the single rendition-state change for that performance.
3. **Climax:** The report shows the performance as rendered to Lula and read-only artist viewers, with the change's recorded time.
4. Failure: if the change cannot be saved, the prior state remains visible and Lula can retry; Mara cannot perform this action.
