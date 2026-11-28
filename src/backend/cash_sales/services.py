"""Connected cash sale and immediate admission under one performance lock."""

import hashlib
import json
import uuid
from datetime import date
from zoneinfo import ZoneInfo

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from pricing.money import CENT, money_string, parse_ars
from access.services import AccessDenied
from access.services import selected_venue
from catalog.performances import get_performance
from catalog.models import Performance, SalesStage
from checkout.models import Order, Ticket
from door_access.models import DoorAssignment, PendingBuyerDoorAdmission
from door_access.services import require_door_performance

from .models import CashAdmission, CashSale


class CashSaleError(Exception):
    def __init__(self, code, message, *, status=409, fields=None):
        self.code = code
        self.message = message
        self.status = status
        self.fields = fields or {}
        super().__init__(message)


def _key(raw):
    try:
        return uuid.UUID(str(raw))
    except (TypeError, ValueError, AttributeError):
        raise CashSaleError("invalid_request", "Ingresá una clave de reintento válida.",
                            status=400, fields={"idempotency_key": "Ingresá un UUID válido."}) from None


def _payload(data):
    if not isinstance(data, dict):
        raise CashSaleError("invalid_request", "Ingresá los datos de la venta.", status=400)
    errors = {}
    for key in data.keys() - {"idempotency_key", "quantity", "collected"}:
        errors[key] = "Campo desconocido."
    quantity = data.get("quantity")
    amount = parse_ars(data.get("collected"))
    if type(quantity) is not int or quantity <= 0:
        errors["quantity"] = "Ingresá una cantidad positiva."
    if amount is None or amount <= 0:
        errors["collected"] = "Ingresá un importe positivo válido en ARS."
    elif type(quantity) is int and quantity > 0 and amount < quantity * CENT:
        errors["collected"] = "El total debe cubrir al menos un centavo por entrada."
    if errors:
        raise CashSaleError("invalid_request", "Revisá la venta en efectivo.", status=400, fields=errors)
    return _key(data.get("idempotency_key")), quantity, amount


def _fingerprint(*, quantity, collected):
    raw = json.dumps({"quantity": quantity, "collected": money_string(collected)}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def sale_data(sale):
    return {
        "id": str(sale.id), "performance_id": str(sale.performance_id),
        "provenance": sale.provenance, "quantity": sale.quantity,
        "collected": money_string(sale.collected),
        "recorded_at": sale.recorded_at.isoformat(),
        "occurred_on": sale.occurred_on.isoformat() if sale.occurred_on else None,
        "capacity_at_recording": sale.capacity_at_recording,
        "occupied_before_recording": sale.occupied_before_recording,
        "over_capacity_by": sale.over_capacity_by,
        "warning": ({"code": "historical_over_capacity", "over_capacity_by": sale.over_capacity_by}
                    if sale.over_capacity_by else None),
        "admissions": [{"id": str(item.id), "position": item.position,
                        "admitted_at": item.admitted_at.isoformat() if item.admitted_at else None,
                        "admitted_on": item.admitted_on.isoformat() if item.admitted_on else None}
                       for item in sale.admissions.order_by("position")],
    }


def occupied_capacity(performance, *, replacing_manual_order_id=None):
    """Count physical places once across online claims and in-person entries.

    A held or issued order already occupies its stage claim. A released
    pending-buyer order contributes its actual manual admissions instead.
    Reacquiring that same order may replace those admissions with its claim.
    """
    online = SalesStage.objects.filter(performance=performance).aggregate(total=Sum("claimed_quantity"))["total"] or 0
    cash = CashSale.objects.filter(performance=performance).aggregate(total=Sum("quantity"))["total"] or 0
    manual = PendingBuyerDoorAdmission.objects.filter(order__performance=performance).values(
        "order_id", "order__status", "order__quantity", "order__stage_id",
    ).annotate(admitted=Sum("admitted_quantity"))
    additional = 0
    for item in manual:
        claim_covers_order = (item["order__stage_id"] is not None
                              and item["order__status"] in {Order.Status.HELD, Order.Status.ISSUED})
        if claim_covers_order:
            additional += max(0, item["admitted"] - item["order__quantity"])
        elif item["order_id"] != replacing_manual_order_id:
            additional += item["admitted"]
    return online + cash + additional


def historical_occupancy(performance):
    """Recorded admissions, excluding online holds that never became sales."""
    issued = Ticket.objects.filter(order__performance=performance,
                                   order__status=Order.Status.ISSUED).count()
    cash = CashSale.objects.filter(performance=performance).aggregate(total=Sum("quantity"))["total"] or 0
    pending = sum(
        max(0, item["admitted"] - (item["order__quantity"] if
            item["order__status"] == Order.Status.ISSUED else 0))
        for item in PendingBuyerDoorAdmission.objects.filter(
            order__performance=performance,
        ).values("order_id", "order__status", "order__quantity")
        .annotate(admitted=Sum("admitted_quantity"))
    )
    return issued + cash + pending


@transaction.atomic
def record_connected_sale(*, actor, performance_id, data, now=None):
    scoped = require_door_performance(actor=actor, performance_id=performance_id)
    key, quantity, amount = _payload(data)
    fingerprint = _fingerprint(quantity=quantity, collected=amount)
    performance = Performance.objects.select_for_update().select_related("event__venue").get(pk=scoped.pk)
    if not DoorAssignment.objects.filter(user=actor, performance=performance, revoked_at__isnull=True).exists():
        raise AccessDenied("No tenés acceso a esta función.")
    existing = CashSale.objects.filter(performance=performance, idempotency_key=key).first()
    if existing is not None:
        if (existing.provenance != CashSale.Provenance.CONNECTED
                or existing.quantity != quantity or existing.collected != amount):
            raise CashSaleError("idempotency_conflict", "Esa clave ya corresponde a otra venta.")
        return sale_data(existing)
    now = now or timezone.now()
    venue_day = now.astimezone(ZoneInfo(performance.event.venue.timezone)).date()
    performance_day = performance.starts_at.astimezone(ZoneInfo(performance.event.venue.timezone)).date()
    if venue_day != performance_day:
        raise CashSaleError("wrong_date", "La venta conectada se registra el día local de la función.")
    if quantity > performance.capacity - occupied_capacity(performance):
        raise CashSaleError("capacity_exhausted", "No hay capacidad disponible para esa cantidad.")
    sale = CashSale.objects.create(
        performance=performance, idempotency_key=key, request_fingerprint=fingerprint,
        provenance=CashSale.Provenance.CONNECTED, quantity=quantity,
        collected=amount, recorded_by=actor, recorded_at=now,
    )
    CashAdmission.objects.bulk_create([
        CashAdmission(sale=sale, position=index, admitted_by=actor, admitted_at=now)
        for index in range(1, quantity + 1)
    ])
    return sale_data(sale)


def recent_connected_sales(*, actor, performance_id):
    performance = require_door_performance(actor=actor, performance_id=performance_id)
    sales = CashSale.objects.filter(performance=performance, provenance=CashSale.Provenance.CONNECTED)
    return [sale_data(sale) for sale in sales.order_by("-recorded_at", "-id")[:20]]


def _offline_payload(data):
    if not isinstance(data, dict):
        raise CashSaleError("invalid_request", "Ingresá los datos de la venta.", status=400)
    errors = {field: "Campo desconocido." for field in data.keys() -
              {"idempotency_key", "quantity", "collected", "occurred_on"}}
    try:
        occurred_on = date.fromisoformat(data.get("occurred_on"))
    except (TypeError, ValueError):
        occurred_on = None
        errors["occurred_on"] = "Ingresá una fecha válida (AAAA-MM-DD)."
    try:
        key, quantity, amount = _payload({k: v for k, v in data.items() if k != "occurred_on"})
    except CashSaleError as error:
        errors.update(error.fields)
        key = quantity = amount = None
    if errors:
        raise CashSaleError("invalid_request", "Revisá la venta en efectivo.", status=400, fields=errors)
    return key, quantity, amount, occurred_on


def _offline_fingerprint(*, quantity, collected, occurred_on):
    raw = json.dumps({"provenance": "offline", "quantity": quantity,
                      "collected": money_string(collected), "occurred_on": occurred_on.isoformat()},
                     sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


@transaction.atomic
def record_offline_sale(*, actor, venue_id, event_id, performance_id, active_venue_id, data, now=None):
    scoped = get_performance(actor=actor, venue_id=venue_id, event_id=event_id,
                             performance_id=performance_id, active_venue_id=active_venue_id)
    key, quantity, amount, occurred_on = _offline_payload(data)
    fingerprint = _offline_fingerprint(quantity=quantity, collected=amount, occurred_on=occurred_on)
    performance = Performance.objects.select_for_update().select_related("event__venue").get(pk=scoped.pk)
    selected_venue(user=actor, venue_id=venue_id, active_venue_id=active_venue_id)
    existing = CashSale.objects.filter(performance=performance, idempotency_key=key).first()
    if existing is not None:
        if (existing.provenance != CashSale.Provenance.OFFLINE or existing.occurred_on != occurred_on
                or existing.quantity != quantity or existing.collected != amount):
            raise CashSaleError("idempotency_conflict", "Esa clave ya corresponde a otra venta.")
        return sale_data(existing)
    performance_day = performance.starts_at.astimezone(ZoneInfo(performance.event.venue.timezone)).date()
    if occurred_on != performance_day:
        raise CashSaleError("wrong_date", "La fecha debe ser el día local de la función.",
                            status=400, fields={"occurred_on": "Elegí el día local de la función."})
    before = historical_occupancy(performance)
    overage = max(0, before + quantity - performance.capacity)
    sale = CashSale.objects.create(
        performance=performance, idempotency_key=key, request_fingerprint=fingerprint,
        provenance=CashSale.Provenance.OFFLINE, quantity=quantity, collected=amount,
        recorded_by=actor, recorded_at=now or timezone.now(), occurred_on=occurred_on,
        capacity_at_recording=performance.capacity, occupied_before_recording=before,
        over_capacity_by=overage,
    )
    CashAdmission.objects.bulk_create([
        CashAdmission(sale=sale, position=index, admitted_on=occurred_on)
        for index in range(1, quantity + 1)
    ])
    return sale_data(sale)


def recent_offline_sales(*, actor, venue_id, event_id, performance_id, active_venue_id):
    performance = get_performance(actor=actor, venue_id=venue_id, event_id=event_id,
                                  performance_id=performance_id, active_venue_id=active_venue_id)
    sales = CashSale.objects.filter(performance=performance, provenance=CashSale.Provenance.OFFLINE)
    return [sale_data(sale) for sale in sales.order_by("-recorded_at", "-id")[:20]]
