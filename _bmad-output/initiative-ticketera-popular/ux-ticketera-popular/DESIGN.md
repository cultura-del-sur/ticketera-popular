---
name: Ticketera Popular
description: Visual contract for the pilot's public, management, and admission surfaces.
status: final
components:
  offer-card:
    base: 'shadcn/ui Card on web; native platform container in Expo'
  price-breakdown:
    base: 'shadcn/ui Separator and text hierarchy'
  status-banner:
    base: 'shadcn/ui Alert on web; native platform status panel in Expo'
  admission-result:
    base: 'native platform result panel in Expo; shadcn/ui Alert on web'
  sales-table:
    base: 'shadcn/ui Table, responsive row summary on narrow screens'
  publication-status:
    base: 'shadcn/ui Badge with adjacent status text'
  paper-list:
    base: 'print typography and ruled rows independent of screen chrome'
sources:
  - ../../planning-artifacts/prds/prd-ticketera-popular-2026-11-10/prd.md
  - ../architecture-ticketera-popular/architecture-ticketera-popular.md
created: 2026-11-11
updated: 2026-11-11
---

# Ticketera Popular — Design Spine

## Brand & Style

[ASSUMPTION] Until the collective defines a brand, the pilot inherits shadcn/ui defaults on the Next.js public and management surfaces and native platform conventions in Expo. Event imagery can express the culture of each show, while transactional controls keep a consistent appearance. This is a usable visual baseline, not a proposed logo or brand direction.

## Colors

Web background, foreground, border, focus, primary, and destructive colors inherit the installed shadcn/ui theme. Expo uses platform semantic colors. No custom brand color is defined. Status meanings must be legible in text and iconography as well as color. Verify contrast of the actual installed theme and event-image overlays before implementation.

## Typography

Web type inherits the installed shadcn/ui and Tailwind typography. Expo uses platform text styles and dynamic type. Event title, performance date and time, available price, and primary action form the public reading hierarchy. Numeric price details in `price-breakdown` and `sales-table` align for comparison; QR and human codes use a legible, selectable style rather than decorative display type.

## Layout & Spacing

Web spacing inherits Tailwind's scale. The public event page places performance selection before checkout; management views prioritize the event and performance currently in scope. Narrow layouts stack content and keep the primary action visible without hiding fee details. The scanner dedicates its central area to camera framing and reserves a persistent result region below it. The `paper-list` prints without navigation or interactive controls.

## Components

Composition references: [checkout](mockups/checkout.html) illustrates the monetary hierarchy, and [scanner](mockups/scanner.html) illustrates the result region. Mock colors are illustrative until the web theme is installed. The spines take precedence if a mock conflicts with them.

| Component | Visual contract |
| --- | --- |
| `offer-card` | Separate each performance by date and time. Show one clear availability label, current price when saleable, and one action. Distinguish unpublished admin preview from public cards. |
| `price-breakdown` | Show original ticket price, quantity, discount, service fee, and total as separate aligned rows. Total has the strongest text weight. Never collapse the fee into the base price. |
| `status-banner` | Pair a concise status title with an action or next step when one exists. Pending and failure states stay visually distinct. |
| `admission-result` | Large, readable success, duplicate, pending, invalid, or retry result. Show the short code and performance context; only authorized staff see buyer details. A scan result should remain visible until the next deliberate scan. |
| `sales-table` | Stable columns for sale date, channel, base price, discount, fee, total, and payment outcome. Narrow views use labeled row summaries, preserving every amount and its meaning. |
| `publication-status` | Text labels distinguish draft, scheduled, public, and hidden performance states; include the effective time where relevant. |
| `paper-list` | Print header identifies event, performance, generation time, and snapshot status. Confirmed sold tickets and pending attempts occupy visibly separate sections. Rows leave writing space for door marks. |

| State | `status-banner` and `admission-result` appearance |
| --- | --- |
| Approved or admitted | Success title, check icon, explicit ticket or order context, and the next action. |
| Pending | Clock icon and “Pendiente” text; no ticket-validity cue. |
| Duplicate | Repeated-entry icon, “Ya registrada” title, and earlier admission evidence for authorized staff. |
| Invalid or failed | Error icon, plain-language reason, and safe next step. |
| Timeout or offline | Connection icon, “Sin confirmar” title, and a retry action; never success styling. |

These states use the installed theme's semantic roles and must preserve readable text and icon distinctions without color perception. The exact web theme and its contrast pairs are a scaffold-time acceptance gate.

## Do's and Don'ts

| Do | Don't |
| --- | --- |
| Keep monetary and admission evidence readable under pressure | Use event artwork as the only carrier of essential text |
| Keep status labels explicit across web, mobile, email, and print | Encode valid, pending, or duplicate states by color alone |
| Preserve the same labels for price, fee, and total in checkout and reports | Recast the fee as an unexplained surcharge |

## Open visual decisions

- Brand name, logo, palette, typeface, and artwork policy await collective direction.
- Dark mode is not specified. The inherited theme must be checked on every supported surface before enabling it.
- Paper-list typography and density need a print trial with El Taller staff before the door rehearsal.
