"""One transaction owns online inventory and coupon-use reservations."""

from decimal import Decimal
import hashlib
import json
import uuid
from datetime import timedelta

from django.core import signing
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.utils import timezone

from pricing.money import money_string, rate_or_money
from catalog.models import Event, Performance, SalesStage
from coupons.models import Coupon
from pricing import services as pricing_services

from .models import Order


HOLD_MINUTES = 15


class OrderError(Exception):
    def __init__(self, code, message, *, fields=None, availability=None, status=400):
        self.code = code
        self.message = message
        self.fields = fields
        self.availability = availability
        self.status = status
        super().__init__(message)


def _fingerprint(*, quote_token, buyer_name, buyer_email):
    raw = json.dumps([quote_token, buyer_name, buyer_email], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _validated_input(data):
    if not isinstance(data, dict):
        raise OrderError("invalid_request", "Ingresá los datos del pedido.", fields={"body": "Ingresá un objeto."})
    errors = {}
    for field in data.keys() - {"quote_token", "buyer_name", "buyer_email", "idempotency_key"}:
        errors[field] = "Campo desconocido."
    quote_token = data.get("quote_token")
    if not isinstance(quote_token, str) or not quote_token:
        errors["quote_token"] = "Solicitá una cotización."
    buyer_name = data.get("buyer_name")
    if not isinstance(buyer_name, str) or not buyer_name.strip() or len(buyer_name.strip()) > 200:
        errors["buyer_name"] = "Ingresá un nombre de hasta 200 caracteres."
    buyer_email = data.get("buyer_email")
    if not isinstance(buyer_email, str) or len(buyer_email) > 254:
        errors["buyer_email"] = "Ingresá un correo válido."
    else:
        buyer_email = buyer_email.strip().lower()
        try:
            validate_email(buyer_email)
        except ValidationError:
            errors["buyer_email"] = "Ingresá un correo válido."
    try:
        key = uuid.UUID(str(data.get("idempotency_key")))
    except (TypeError, ValueError, AttributeError):
        errors["idempotency_key"] = "Ingresá una clave de reintento válida."
        key = None
    if errors:
        raise OrderError("invalid_request", "Revisá los datos del pedido.", fields=errors)
    return quote_token, buyer_name.strip(), buyer_email, key


def _decoded_quote(*, quote_token, performance_id):
    try:
        previous = signing.loads(
            quote_token, salt=pricing_services.QUOTE_SALT,
            max_age=pricing_services.QUOTE_MAX_AGE_SECONDS,
        )
    except signing.SignatureExpired:
        raise OrderError("quote_changed", "La cotización venció. Revisá el precio actual.", status=409) from None
    except signing.BadSignature:
        raise OrderError("invalid_quote", "Solicitá una nueva cotización.", fields={"quote_token": "La cotización no es válida."}) from None
    if not isinstance(previous, dict) or previous.get("performance_id") != str(performance_id):
        raise OrderError("invalid_quote", "La cotización no corresponde a esta función.", fields={"quote_token": "Solicitá una nueva cotización."})
    return previous


def order_data(order):
    return {
        "id": str(order.id),
        "performance_id": str(order.performance_id),
        "status": order.status,
        "expires_at": order.expires_at.isoformat(),
        "access_token": order.access_token,
        "quantity": order.quantity,
        "price": {
            "currency": order.currency,
            "stage_id": str(order.stage_id_snapshot),
            "unit_original_price": money_string(order.unit_original_price),
            "original_price": money_string(order.original_price),
            "discount": money_string(order.discount),
            "service_fee": money_string(order.service_fee),
            "total": money_string(order.total),
            "fee_kind": order.fee_kind,
            "fee_value": rate_or_money(order.fee_kind, order.fee_value),
            "coupon_code": order.coupon_code or None,
            "coupon_kind": order.coupon_kind or None,
            "coupon_value": rate_or_money(order.coupon_kind, order.coupon_value),
            "payment_required": order.payment_required,
        },
    }


@transaction.atomic
def expire_holds_for_performance(*, performance_id, now=None):
    """Release elapsed holds once; callers may safely invoke this on every read."""
    now = now or timezone.now()
    if not Order.objects.filter(
        performance_id=performance_id, status=Order.Status.HELD, expires_at__lte=now,
    ).exists():
        return 0
    performance = Performance.objects.select_for_update().filter(pk=performance_id).first()
    if performance is None:
        return 0
    expired = list(Order.objects.select_for_update().filter(
        performance=performance, status=Order.Status.HELD, expires_at__lte=now,
    ).order_by("id"))
    for order in expired:
        stage = SalesStage.objects.select_for_update().get(pk=order.stage_id)
        if stage.claimed_quantity < order.quantity:
            raise RuntimeError("La reserva de etapa tiene un contador inconsistente.")
        stage.claimed_quantity -= order.quantity
        stage.save(update_fields=["claimed_quantity"])
        if order.coupon_id:
            coupon = Coupon.objects.select_for_update().get(pk=order.coupon_id)
            if coupon.reserved_uses < order.quantity:
                raise RuntimeError("La reserva de cupón tiene un contador inconsistente.")
            coupon.reserved_uses -= order.quantity
            coupon.save(update_fields=["reserved_uses", "updated_at"])
        order.status = Order.Status.EXPIRED
        order.released_at = now
        order.save(update_fields=["status", "released_at"])
    return len(expired)


def _quote_error(error):
    return OrderError(error.code, error.message, fields=error.fields,
                      availability=error.availability, status=error.status)


def reserve_order(*, performance_id, data):
    quote_token, buyer_name, buyer_email, key = _validated_input(data)
    try:
        identifier = uuid.UUID(str(performance_id))
    except (TypeError, ValueError, AttributeError):
        raise OrderError("not_found", "La oferta no está disponible.", status=404) from None
    fingerprint = _fingerprint(quote_token=quote_token, buyer_name=buyer_name, buyer_email=buyer_email)
    # Expiry is its own committed transition even if this new attempt fails.
    expire_holds_for_performance(performance_id=identifier)
    with transaction.atomic():
        # Event before performance matches event/performance editor lock order.
        reference = Performance.objects.filter(pk=identifier).values("event_id").first()
        if reference is None:
            raise OrderError("not_found", "La oferta no está disponible.", status=404)
        event = Event.objects.select_for_update().get(pk=reference["event_id"])
        performance = Performance.objects.select_for_update().get(pk=identifier)
        existing = Order.objects.filter(performance=performance, idempotency_key=key).first()
        if existing is not None:
            if existing.request_fingerprint != fingerprint:
                raise OrderError("idempotency_conflict", "Esa clave de reintento ya corresponde a otro pedido.", status=409)
            return existing
        from door_access.paper import sales_closed
        if sales_closed(performance.id):
            raise OrderError("sales_closed", "La venta online para esta función cerró.", status=409)
        previous = _decoded_quote(quote_token=quote_token, performance_id=identifier)
        quantity = previous.get("quantity")
        if type(quantity) is not int or quantity <= 0 or quantity > event.max_tickets_per_order:
            raise OrderError(
                "invalid_quantity", f"El máximo por pedido es {event.max_tickets_per_order} entradas.",
                fields={"quantity": f"Elegí entre 1 y {event.max_tickets_per_order}."},
            )
        # Lock all stages in stable order; stage scheduling also locks performance.
        list(SalesStage.objects.select_for_update().filter(performance=performance).order_by("id"))
        coupon = None
        coupon_id = previous.get("coupon_id")
        if coupon_id:
            coupon = Coupon.objects.select_for_update().filter(
                pk=coupon_id, event=event,
            ).first()
            if coupon is None or not coupon.is_active:
                raise OrderError("invalid_coupon", "El cupón dejó de estar disponible.", fields={"coupon_code": "Revisá el cupón."}, status=409)
            if coupon.remaining_uses < quantity:
                raise OrderError("coupon_exhausted", "El cupón no tiene usos suficientes.", fields={"coupon_code": "Probá otra cantidad o quitá el cupón."}, status=409)
        try:
            validated = pricing_services.validate_quote(
                performance_id=identifier, quote_token=quote_token, expire_holds=False,
            )["quote"]
        except pricing_services.QuoteError as error:
            raise _quote_error(error) from error
        if validated["payment_required"]:
            from payments.services import _state_for_venue
            if not _state_for_venue(event.venue)[0]["ready"]:
                raise OrderError(
                    "payment_not_ready", "El cobro para este espacio todavía no está habilitado.",
                    status=409,
                )
        stage = SalesStage.objects.get(pk=validated["stage_id"], performance=performance)
        # The signed quote has been recalculated under the performance/stage lock.
        stage.claimed_quantity += quantity
        stage.save(update_fields=["claimed_quantity"])
        if coupon is not None:
            coupon.reserved_uses += quantity
            coupon.save(update_fields=["reserved_uses", "updated_at"])
        now = timezone.now()
        return Order.objects.create(
            performance=performance, stage=stage, stage_id_snapshot=stage.id,
            coupon=coupon, idempotency_key=key, request_fingerprint=fingerprint,
            buyer_name=buyer_name, buyer_email=buyer_email,
            quantity=quantity, currency=validated["currency"],
            unit_original_price=Decimal(validated["unit_original_price"]),
            original_price=Decimal(validated["original_price"]),
            discount=Decimal(validated["discount"]),
            service_fee=Decimal(validated["service_fee"]),
            total=Decimal(validated["total"]),
            fee_kind=validated["fee_kind"], fee_value=Decimal(validated["fee_value"]),
            coupon_code=validated["coupon_code"] or "",
            coupon_kind=validated["coupon_kind"] or "",
            coupon_value=Decimal(validated["coupon_value"]) if coupon else None,
            payment_required=validated["payment_required"],
            expires_at=now + timedelta(minutes=HOLD_MINUTES),
        )
