# Ticketera Popular

Ticketera Popular is being rebuilt as a ticket sales and event promotion platform for independent, community-run cultural spaces. Story 1.1 establishes venue administration with a Django API and Admin, a PostgreSQL database, and a Next.js workspace. Event, checkout, and door features follow in later stories.

## Local setup

Requires Python 3.14, `uv`, Node.js 24, npm, and Docker with Compose.

1. Start PostgreSQL 18.6: `docker compose up -d postgres`.
2. From `backend/`, run `uv sync --python 3.14`. Set the variables in
   `backend/.env.example` in your shell, then run `uv run python manage.py migrate`,
   `uv run python manage.py createsuperuser`, and `uv run python manage.py runserver`.
3. From `web/`, run `npm ci`, set `API_BASE_URL=http://localhost:8000`, and run
   `npm run dev`. Open `http://localhost:3000/login`.
4. In Django Admin at `http://localhost:8000/admin/`, create a venue, create or
   select an existing user, and add a venue membership. Clear **Acceso activo**
   on the membership to revoke it. The next workspace request checks the
   current assignment.
5. In the workspace, select an assigned venue, then open **Administrar eventos**
   to create or edit a private draft with artists, artwork URLs, and a service fee.
6. Open an event's **Administrar funciones** page to set each function's local
   date and time, capacity, and base price. The editor shows the venue timezone.
7. Configure each function's timed sale stages from its detail page. The server
   evaluates openings, carry-forward of unsold tickets, and pauses between stages.
8. Preview the event privately, then publish it and each function independently
   from their detail pages. Scheduled visibility is evaluated by Django time.
9. Public visitors can browse `/venues/<venue UUID>`; only effectively public
   events and functions appear there. The provisional event order awaits review
   with El Taller before public release.
10. Available public functions offer a server-calculated ARS price breakdown.
    The quote is revalidated before proceeding and does not yet reserve tickets.
11. Venue administrators can configure event coupons and invitations. Buyers
    enter a code on the quote page; a 100% invitation shows zero fee and no
    payment requirement.
12. Buyers can reserve a quoted offer for 15 minutes. A retried reservation
    reuses its idempotency key; expired holds release ticket and coupon capacity.
13. A buyer with a 100% invitation can confirm the held order without payment
    and see one unique short code for each issued ticket.

`DJANGO_SECRET_KEY` must be set outside development. The web server forwards
HttpOnly session cookies to the Django API. Keep the API and web origins on
HTTPS in deployment.

For container builds, deployment preflight, request correlation, and the
staging rehearsal gates, see [deployment and payment operations](docs/deployment-operations.md).

## Checks

From `backend/`: `TICKETERA_TEST_SQLITE=1 DJANGO_DEBUG=1 uv run python manage.py test access`.
The SQLite setting is only for the isolated test suite; the application uses
PostgreSQL by default. From `web/`: `npm run typecheck` and `npm run build`.

The BMad plan for this implementation is
`_bmad-output/initiative-ticketera-popular/plan-1-1-grant-revoke-venue-administration.md`.

- Product brief: `_bmad-output/planning-artifacts/briefs/brief-ticketera-popular-2026-11-09/brief.md` (draft)
- Technical and transition notes: `_bmad-output/planning-artifacts/briefs/brief-ticketera-popular-2026-11-09/addendum.md`
- Former implementation: `archive/development-pre-rebuild-2026-11-09` at `bca752dc58a2fc7805356153fd6a32ace734360e`
- Guide to the former implementation: `docs/legacy-reference.md`
