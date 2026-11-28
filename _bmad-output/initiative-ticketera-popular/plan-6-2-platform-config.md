# Plan 6.2 — Superusers maintain platform configuration in Django Admin

Source: `tickets/epic-price-categories-dashboard/tickets/tickets.toml` entry 2 and epic Requirements R2 (prd FR-20 new; scp D6, AD-12 as proposed in scp §4.3). GitHub #55. Branch `feat/6-2-platform-config` (worktree `../ticketera-popular-6-2`).

## Goal

Superusers keep typed, platform-wide key/value settings in Django Admin. Services read `DEFAULT_SERVICE_CHARGE` and `MAX_TICKETS_PER_ORDER` through one typed accessor. Stories 6.7 and 6.8 consume it; this story does not change pricing or checkout.

## Acceptance criteria

1. **Keys are constants.** Given a superuser in django-admin, when they create or edit an entry, then the key must be UPPER_SNAKE_CASE (`^[A-Z][A-Z0-9_]*$`) and unique, or the form shows the error on the key.
2. **Values match the declared type.** Given an entry, when it is saved, then its value is validated against its declared type (`decimal` ≥ 0 with at most two decimals, `positive_integer` > 0, `string`). A known key (`DEFAULT_SERVICE_CHARGE`, `MAX_TICKETS_PER_ORDER`) must keep its code-declared type. An invalid value shows its error on the value field and is not saved.
3. **Only superusers.** Given a non-superuser staff account, when it opens django-admin, then it cannot see the module or view, add, change or delete entries. There is no REST endpoint for configuration.
4. **One typed accessor with defaults.** Given a service, when it calls `platform_config.get_default_service_charge()` (ARS `Decimal`) or `get_max_tickets_per_order()` (`int`), then it gets the stored typed value. When the key is missing or its stored value is unreadable, it gets the documented code default and a warning is logged on `ticketera.config`.
5. **Seeded.** A data migration creates `DEFAULT_SERVICE_CHARGE = 1000.00` and `MAX_TICKETS_PER_ORDER = 6` when absent, and never overwrites an existing value.

## Design decisions

- New app `platform_config`: model `ConfigEntry(id UUID, key unique, value_type, value text, description, updated_at)`. The value is stored as text and parsed by type, so one table holds any type.
- Known keys live in a code registry (`registry.py`): key → type, code default, description. The registry is the single source for the accessor, admin validation and the seed migration's values.
- Code defaults (Decision 2026-11-28, Nico): `DEFAULT_SERVICE_CHARGE` = ARS 1000.00, `MAX_TICKETS_PER_ORDER` = 6. The seed uses the same values.
- Validation lives in the model's `clean()` so admin and any future writer share it. Decimal parsing quantizes to 0.01 with ROUND_HALF_UP. The shared money helper of story 6.3 does not exist yet, so a local quantization is used here; 6.3 replaces it.
- Admin permissions follow the existing `VenueAdmin` pattern (`is_active and is_superuser` for module, view, add and change). Delete is allowed for superusers, because a missing key falls back to its default with a warning.
- The accessor reads at use time with no cache, per AD-12 ("values are read at use time").
- Logger `ticketera.config` is added to `LOGGING` like `ticketera.mail`.

## Affected files

- `src/backend/platform_config/` (new): `__init__.py`, `apps.py`, `models.py`, `registry.py`, `services.py`, `admin.py`, `migrations/0001_initial.py`, `migrations/0002_seed_defaults.py`, `tests.py`
- `src/backend/config/settings.py`: `INSTALLED_APPS`, `LOGGING`

## Verification

- `cd src/backend && DJANGO_DEBUG=1 uv run python manage.py test platform_config`
- `cd src/backend && DJANGO_DEBUG=1 uv run python manage.py test` (full suite)
- `cd src/backend && DJANGO_DEBUG=1 uv run python manage.py makemigrations --check --dry-run`

## Open questions

None blocking.

## Deviations and results

- Added during review: decimal values must be below 10,000,000,000, so they fit the ARS `DecimalField(12,2)` of story 6.3. Integers accept only ASCII digits, because `\d` also matched other Unicode digits.
- Results on 2026-11-28, worktree `feat/6-2-platform-config`:
  - `manage.py test platform_config`: 15 tests OK.
  - Full backend suite on PostgreSQL: 210 tests OK. That is the 195 that existed before plus the 15 new ones.
  - `makemigrations --check --dry-run`: no changes detected.
- Limitations:
  - The admin tests need collected static files. The worktree had none, so `collectstatic` was run locally; `staticfiles/` is gitignored.
  - The worktree also uses a copy of the main checkout's gitignored `src/backend/.env`.
- Not in scope: no service reads the accessor yet. Stories 6.7 and 6.8 adopt it.
