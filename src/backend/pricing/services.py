"""Authoritative public quote calculation; quotes never reserve inventory."""

from pricing.money import MAX_ARS, ZERO, money_string, quantize_ars, rate_or_money
from django.core import signing
from django.utils import timezone

from catalog import publication, stages
from coupons import services as coupon_services
from coupons.models import Coupon


QUOTE_SALT = "ticketera.pricing.quote.v1"
QUOTE_MAX_AGE_SECONDS = 15 * 60


class QuoteError(Exception):
    def __init__(self, code, message, *, fields=None, availability=None, status=400):
        self.code = code
        self.message = message
        self.fields = fields
        self.availability = availability
        self.status = status
        super().__init__(message)


def _availability_payload(state):
    return {
        "state": state["state"],
        "available_quantity": state["available_quantity"],
        "next_opens_at": state["next_opens_at"].isoformat() if state["next_opens_at"] else None,
    }


def _current(*, performance_id, quantity, coupon_code=None, now=None, expire_holds=True):
    now = now or timezone.now()
    if expire_holds:
        from checkout.services import expire_holds_for_performance
        expire_holds_for_performance(performance_id=performance_id, now=now)
    try:
        performance = publication.public_performance(performance_id=performance_id, now=now)
    except publication.PublicNotFound:
        raise QuoteError("not_found", "La oferta no está disponible.", status=404) from None
    from door_access.paper import sales_closed
    if sales_closed(performance.id):
        raise QuoteError(
            "sales_closed", "La venta online para esta función cerró.",
            availability={"state": "closed", "available_quantity": 0, "next_opens_at": None}, status=409,
        )
    if now >= performance.starts_at:
        raise QuoteError(
            "offer_unavailable", "La venta para esta función cerró.",
            availability={"state": "closed", "available_quantity": 0, "next_opens_at": None}, status=409,
        )
    event = performance.event
    if type(quantity) is not int or quantity <= 0 or quantity > event.max_tickets_per_order:
        raise QuoteError(
            "invalid_quantity",
            f"Elegí entre 1 y {event.max_tickets_per_order} entradas por pedido.",
            fields={"quantity": f"El máximo por pedido es {event.max_tickets_per_order}."},
        )
    availability = stages.stage_availability(performance=performance, now=now)
    if availability["state"] != "available" or quantity > availability["available_quantity"]:
        message = (
            f"Quedan {availability['available_quantity']} entradas disponibles para esta etapa."
            if availability["state"] == "available"
            else "La venta no está disponible en este momento."
        )
        raise QuoteError(
            "offer_unavailable", message,
            availability=_availability_payload(availability), status=409,
        )
    unit_price = availability["price"]
    if event.fee_kind == "fixed":
        fee_per_ticket = event.fee_value
    elif event.fee_kind == "percent":
        fee_per_ticket = quantize_ars(unit_price * event.fee_value / 10000)
    else:
        raise QuoteError("offer_unavailable", "La tarifa de esta oferta no está configurada.", status=409)
    original = unit_price * quantity
    coupon = None
    discount_per_ticket = ZERO
    if coupon_code is not None and coupon_code != "":
        try:
            coupon = coupon_services.coupon_for_quote(
                event=event, code=coupon_code, quantity=quantity,
            )
        except coupon_services.CouponUnavailable as error:
            message = ("El cupón no tiene usos suficientes para esta cantidad."
                       if error.code == "coupon_exhausted" else "El cupón no está disponible para este evento.")
            raise QuoteError(error.code, message, fields={"coupon_code": message}) from error
        if coupon.kind == Coupon.Kind.FIXED:
            discount_per_ticket = min(unit_price, coupon.value)
        else:
            discount_per_ticket = min(unit_price, quantize_ars(unit_price * coupon.value / 10000))
    discount = discount_per_ticket * quantity
    fee = ZERO if coupon is not None and coupon.is_invitation else fee_per_ticket * quantity
    total = original - discount + fee
    if max(original, total) > MAX_ARS:
        raise QuoteError("invalid_quantity", "Reducí la cantidad para cotizar este pedido.",
                         fields={"quantity": "El importe supera el máximo por pedido."})
    return {
        "currency": "ARS",
        "performance_id": str(performance.id),
        "stage_id": str(availability["active_stage_id"]),
        "quantity": quantity,
        "unit_original_price": money_string(unit_price),
        "original_price": money_string(original),
        "discount": money_string(discount),
        "service_fee": money_string(fee),
        "total": money_string(total),
        "fee_kind": event.fee_kind,
        "fee_value": rate_or_money(event.fee_kind, event.fee_value),
        "coupon_id": str(coupon.id) if coupon else None,
        "coupon_code": coupon.code if coupon else None,
        "coupon_kind": coupon.kind if coupon else None,
        "coupon_value": rate_or_money(coupon.kind, coupon.value) if coupon else None,
        "payment_required": total > 0,
    }


def quote(*, performance_id, quantity, coupon_code=None, now=None, expire_holds=True):
    amounts = _current(performance_id=performance_id, quantity=quantity,
                       coupon_code=coupon_code, now=now, expire_holds=expire_holds)
    return {**amounts, "quote_token": signing.dumps(amounts, salt=QUOTE_SALT)}


def validate_quote(*, performance_id, quote_token, now=None, expire_holds=True):
    if not isinstance(quote_token, str):
        raise QuoteError("invalid_quote", "Solicitá una nueva cotización.", fields={"quote_token": "Falta la cotización."})
    try:
        previous = signing.loads(quote_token, salt=QUOTE_SALT, max_age=QUOTE_MAX_AGE_SECONDS)
    except signing.SignatureExpired:
        raise QuoteError("quote_changed", "La cotización venció. Revisá el precio actual.", status=409) from None
    except signing.BadSignature:
        raise QuoteError("invalid_quote", "Solicitá una nueva cotización.", fields={"quote_token": "La cotización no es válida."}) from None
    if not isinstance(previous, dict) or previous.get("performance_id") != str(performance_id):
        raise QuoteError("invalid_quote", "Solicitá una cotización para esta función.", fields={"quote_token": "La cotización no corresponde a esta función."})
    try:
        current = _current(performance_id=performance_id, quantity=previous.get("quantity"),
                           coupon_code=previous.get("coupon_code"), now=now,
                           expire_holds=expire_holds)
    except QuoteError as error:
        if error.code == "not_found":
            raise QuoteError("quote_changed", "La oferta dejó de estar disponible. Revisá una nueva cotización.", status=409) from error
        if error.code in {"coupon_exhausted", "invalid_coupon"}:
            raise QuoteError(error.code, error.message, fields=error.fields, status=409) from error
        raise QuoteError("quote_changed", "La oferta cambió. Revisá una nueva cotización.", availability=error.availability, status=409) from error
    if current != previous:
        raise QuoteError("quote_changed", "El precio o la etapa cambió. Revisá una nueva cotización.", status=409)
    return {"valid": True, "quote": {**current, "quote_token": quote_token}}
