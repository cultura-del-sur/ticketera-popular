"""Venue slugs: public path segment today, DNS label for venue subdomains later."""

import re

from django.core.exceptions import ValidationError
from django.utils.text import slugify

MAX_LENGTH = 63
SLUG_PATTERN = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
RESERVED = frozenset({
    "admin", "api", "app", "assets", "auth", "blog", "cdn", "dev", "docs", "door", "help", "login",
    "mail", "media", "orders", "preview", "smtp", "staging", "static", "status", "support",
    "test", "ticketera", "venues", "workspace", "www",
})


def validate_slug(value):
    if not SLUG_PATTERN.fullmatch(value or "") or "--" in value:
        raise ValidationError(
            "Usá de 1 a 63 letras minúsculas sin acentos, números o guiones simples, "
            "sin guion al inicio ni al final.",
            code="invalid_slug",
        )
    if value in RESERVED:
        raise ValidationError("Ese nombre está reservado. Elegí otro.", code="reserved_slug")


def base_slug(name):
    slug = re.sub(r"-+", "-", slugify(name or "")).strip("-")[:MAX_LENGTH].strip("-")
    return slug if slug and slug not in RESERVED else f"espacio-{slug}".strip("-")[:MAX_LENGTH].strip("-")


def unique_slug(name, *, taken):
    """Return a valid slug from the name that `taken(slug)` reports as free."""
    base = base_slug(name)
    candidate, suffix = base, 2
    while taken(candidate):
        tail = f"-{suffix}"
        candidate = f"{base[:MAX_LENGTH - len(tail)].rstrip('-')}{tail}"
        suffix += 1
    return candidate
