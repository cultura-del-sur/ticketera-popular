---
status: pending-field-validation
story: "2.5"
date: 2026-11-26
---

# Story 2.5 — Discover Published Venue Offers

## Goal

Anonymous visitors browse a venue and event detail containing only effectively
public events and performances. Every visible performance states its current
sales availability and price, if saleable, from Django server time.

## Acceptance criteria

- **Given** public and private events, **when** an anonymous visitor opens a
  venue or event URL, **then** only public events and public performances appear;
  a private direct link gives the same result as an unknown ID.
- **Given** multiple visible performances, **when** detail loads, **then**
  description, images with alt text, artists, venue-local dates, availability,
  current price where saleable, and one clear action per offer appear. Unavailable
  states name not-yet-open, paused, exhausted, or closed and the next opening
  time where applicable.
- **Given** a narrow phone, empty grid, loading state, or media failure,
  **when** the page renders, **then** information remains readable and the state
  is stated in text.
- **Given** keyboard and screen-reader access, **when** public grid and detail
  are reviewed on phone and desktop, **then** focus, names, order, and contrast
  meet the WCAG 2.2 AA target. El Taller confirms the provisional grid order
  before public release.

## Proposed files and design

- `backend/catalog/public.py`, `publication_rest.py`, `stages_rest.py`, and
  `test_public.py`: public read services call story 2.4's effective visibility
  functions and story 2.3's stage availability. `AllowAny` adapters serialize
  only approved public fields.
- `backend/config/urls.py`: versioned routes. Story 2.4 already introduced
  `/api/v1/public/venues/{venue_id}/events/` and event detail; this story adds
  `/api/v1/public/venues/{venue_id}/` with venue identity and visible offers.
- `web/app/venues/[venueId]/page.tsx` and nested event route: responsive server
  rendered grid/detail, `offer-card`, explicit loading/empty/error/failed-image
  states, and one action per visible performance.

Return `404 {code,message}` for unknown and unpublished event IDs without
revealing which case occurred. Public reads must not reuse admin preview
serializers. Set `Cache-Control: no-store` until a publication-aware cache policy
exists. A visible performance is `closed` once its start time passes, or when
an explicit online closure exists; otherwise use stage states. A not-yet-open
or paused card shows `next_opens_at` in the venue timezone. Price is an integer
ARS minor-unit value from the active stage only when state is `available`.

The provisional venue order is earliest upcoming public performance first,
followed by public events without an upcoming performance. This must be
confirmed with El Taller before public release, per the UX open question.

## Verification

- Anonymous public API tests: mixed visibility, scheduled boundary, direct
  draft/unknown equivalence, cross-venue IDs, stage rollover, all unavailable
  states, and no private fields in output.
- Web typecheck/build, responsive visual check at narrow and desktop widths,
  keyboard focus order, accessible names, text status, and failed-media fallback.

Backend results on 2026-11-26: all 28 catalog tests passed, including four new
public-offer tests; `makemigrations --check --dry-run` found no changes, and
`git diff --check` passed. The tests cover anonymous venue filtering and order,
private/unknown direct-link equivalence, shared detail/individual availability,
paused stage, next opening in local time, and closed offers. The integrated
`access` and `catalog` suite passed 38 tests; `npm run build` passed for the
venue grid, event detail, and individual offer page. The first visual,
keyboard, and screen-reader checks on real devices remain for the planned
manual test. El Taller confirmation of grid ordering remains before release.

## Open questions

- El Taller must confirm grid order before public release.
- Checkout action target arrives with story 3.1. Until then, an available offer
  should lead to a non-transactional offer detail or clearly state that checkout
  is not yet available; it must not imply that a purchase can complete.
