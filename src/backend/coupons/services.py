"""Coupon reads and administration; checkout owns use-count mutations."""

import re
import secrets
import uuid

from django.db import IntegrityError, transaction

from access import services as access_services
from pricing.money import parse_ars
from catalog.services import get_event

from .models import Coupon


CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class CouponValidationError(Exception):
    def __init__(self, fields):
        self.fields = fields
        super().__init__("Revisá los datos del cupón.")


class CouponUnavailable(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__("El cupón no está disponible.")


def normalize_code(raw):
    return raw.strip().upper() if isinstance(raw, str) else ""


def _new_code():
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(12))


def list_coupons(*, actor, venue_id, event_id, active_venue_id):
    event = get_event(actor=actor, venue_id=venue_id, event_id=event_id,
                      active_venue_id=active_venue_id)
    return list(Coupon.objects.filter(event=event))


def get_coupon(*, actor, venue_id, event_id, coupon_id, active_venue_id):
    event = get_event(actor=actor, venue_id=venue_id, event_id=event_id,
                      active_venue_id=active_venue_id)
    try:
        identifier = uuid.UUID(str(coupon_id))
    except (TypeError, ValueError, AttributeError):
        raise access_services.AccessDenied("No tenés acceso a este cupón.") from None
    coupon = Coupon.objects.filter(event=event, pk=identifier).first()
    if coupon is None:
        raise access_services.AccessDenied("No tenés acceso a este cupón.")
    return coupon


def coupon_for_quote(*, event, code, quantity):
    normalized = normalize_code(code)
    if not normalized or not re.fullmatch(r"[A-Z0-9_-]{4,32}", normalized):
        raise CouponUnavailable("invalid_coupon")
    coupon = Coupon.objects.filter(event=event, code=normalized, is_active=True).first()
    if coupon is None:
        raise CouponUnavailable("invalid_coupon")
    if coupon.remaining_uses < quantity:
        raise CouponUnavailable("coupon_exhausted")
    return coupon


def _validated(data, *, current):
    if not isinstance(data, dict):
        raise CouponValidationError({"body": "Ingresá los datos del cupón."})
    errors = {}
    for key in data.keys() - {"code", "kind", "value", "max_ticket_uses", "is_active"}:
        errors[key] = "Campo desconocido."
    code = normalize_code(data.get("code", current.code if current else ""))
    if not code and current is None:
        code = _new_code()
    if not re.fullmatch(r"[A-Z0-9_-]{4,32}", code):
        errors["code"] = "Usá entre 4 y 32 letras, números, guiones o guiones bajos."
    kind = data.get("kind", current.kind if current else None)
    if kind not in Coupon.Kind.values:
        errors["kind"] = "Elegí porcentaje o importe fijo."
    value = data.get("value", current.value if current else None)
    if current and kind in Coupon.Kind.values and kind != current.kind and "value" not in data:
        errors["value"] = "Ingresá el importe o porcentaje para el nuevo tipo de cupón."
    elif kind == Coupon.Kind.PERCENT:
        if "value" not in data and current and current.kind == kind:
            value = int(value)
        if type(value) is not int or not 0 < value <= 10000:
            errors["value"] = "Ingresá un entero entre 1 y 10000."
    else:
        value = parse_ars(value) if "value" not in data or isinstance(value, str) else None
        if value is None or value <= 0:
            errors["value"] = "Ingresá un importe positivo en ARS."
    maximum = data.get("max_ticket_uses", current.max_ticket_uses if current else None)
    used = current.reserved_uses + current.redeemed_uses if current else 0
    if type(maximum) is not int or maximum <= 0 or maximum < used:
        errors["max_ticket_uses"] = f"Ingresá un límite positivo de al menos {used} usos ya comprometidos."
    active = data.get("is_active", current.is_active if current else True)
    if type(active) is not bool:
        errors["is_active"] = "Elegí un estado válido."
    if current and used:
        for field, proposed in (("kind", kind), ("value", value)):
            if field in data and field not in errors and proposed != getattr(current, field):
                errors[field] = "Los términos de un cupón con usos comprometidos no se pueden cambiar."
    if current and used and "code" in data and code != current.code:
        errors["code"] = "El código de un cupón con usos comprometidos no se puede cambiar."
    if errors:
        raise CouponValidationError(errors)
    return code, kind, value, maximum, active


@transaction.atomic
def save_coupon(*, actor, venue_id, event_id, active_venue_id, data, coupon_id=None):
    event = get_event(actor=actor, venue_id=venue_id, event_id=event_id,
                      active_venue_id=active_venue_id)
    if coupon_id is None:
        coupon = Coupon(event=event)
    else:
        scoped = get_coupon(actor=actor, venue_id=venue_id, event_id=event_id,
                            coupon_id=coupon_id, active_venue_id=active_venue_id)
        coupon = Coupon.objects.select_for_update().get(pk=scoped.pk)
    code, kind, value, maximum, active = _validated(data, current=coupon if coupon.pk and coupon_id else None)
    coupon.code = code
    coupon.kind = kind
    coupon.value = value
    coupon.max_ticket_uses = maximum
    coupon.is_active = active
    generated = coupon_id is None and isinstance(data, dict) and not data.get("code")
    for _ in range(5):
        if Coupon.objects.filter(event=event, code=coupon.code).exclude(pk=coupon.pk).exists():
            if generated:
                coupon.code = _new_code()
                continue
            raise CouponValidationError({"code": "Ese código ya existe para este evento."})
        try:
            with transaction.atomic():
                coupon.save()
        except IntegrityError:
            if generated:
                coupon.code = _new_code()
                continue
            raise CouponValidationError({"code": "Ese código ya existe para este evento."}) from None
        return coupon
    raise CouponValidationError({"code": "No pudimos generar un código único. Reintentá."})
