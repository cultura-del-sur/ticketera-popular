"""Typed read access to platform configuration (AD-12).

Values are read at use time, never cached. A missing key, or a stored value that
no longer parses, falls back to the registry's code default and logs a warning.
"""

import logging

from django.core.exceptions import ValidationError

from . import registry
from .models import ConfigEntry

logger = logging.getLogger("ticketera.config")


def get_value(key):
    known = registry.KNOWN_KEYS[key]
    entry = ConfigEntry.objects.filter(key=key).first()
    if entry is None:
        logger.warning("config_key_missing key=%s default=%s", key, known.default)
        return known.default
    if entry.value_type != known.value_type:
        logger.warning("config_key_wrong_type key=%s type=%s default=%s", key, entry.value_type, known.default)
        return known.default
    try:
        return entry.typed_value()
    except ValidationError:
        logger.warning("config_value_unreadable key=%s default=%s", key, known.default)
        return known.default


def get_default_service_charge():
    """ARS Decimal prefilled as the service charge of each new event."""
    return get_value(registry.DEFAULT_SERVICE_CHARGE)


def get_max_tickets_per_order():
    """Platform-wide maximum number of tickets in one order."""
    return get_value(registry.MAX_TICKETS_PER_ORDER)
