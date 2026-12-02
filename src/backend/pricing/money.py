"""ARS values at application boundaries and in pricing calculations."""

from decimal import Decimal, InvalidOperation

from django.core.validators import MinValueValidator


CENT = Decimal("0.01")
ZERO = Decimal("0.00")
MAX_ARS = Decimal("9999999999.99")
NONNEGATIVE = [MinValueValidator(ZERO)]


def quantize_ars(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, rounding="ROUND_HALF_UP")


def parse_ars(value):
    """Accept an exact, nonnegative amount representable by the database."""
    if not isinstance(value, (str, int, float, Decimal)) or isinstance(value, bool):
        return None
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or not ZERO <= amount <= MAX_ARS:
            return None
        if amount != quantize_ars(amount):
            return None
        return quantize_ars(amount)
    except (InvalidOperation, ValueError):
        return None


def money_string(amount):
    return None if amount is None else format(quantize_ars(Decimal(amount)), ".2f")


def rate_or_money(kind, value):
    if kind == "percent" and value is not None:
        return int(value)
    return money_string(value)
