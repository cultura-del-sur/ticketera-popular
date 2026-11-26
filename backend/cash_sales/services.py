"""Connected cash sale and immediate admission under one performance lock."""

import hashlib
import json
import uuid
from zoneinfo import ZoneInfo

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from access.services import AccessDenied
from catalog.models import Performance, SalesStage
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
    for key in data.keys() - {"idempotency_key", "quantity", "collected_minor"}:
        errors[key] = "Campo desconocido."
    quantity = data.get("quantity")
    amount = data.get("collected_minor")
    if type(quantity) is not int or quantity <= 0:
        errors["quantity"] = "Ingresá una cantidad positiva."
    if type(amount) is not int or amount <= 0 or amount > 9223372036854775807:
        errors["collected_minor"] = "Ingresá un importe positivo válido en centavos."
    elif type(quantity) is int and quantity > 0 and amount < quantity:
        errors["collected_minor"] = "El total debe cubrir al menos un centavo por entrada."
    if errors:
        raise CashSaleError("invalid_request", "Revisá la venta en efectivo.", status=400, fields=errors)
    return _key(data.get("idempotency_key")), quantity, amount


def _fingerprint(*, quantity, collected_minor):
    raw = json.dumps({"quantity": quantity, "collected_minor": collected_minor}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def sale_data(sale):
    return {
        "id": str(sale.id), "performance_id": str(sale.performance_id),
        "provenance": sale.provenance, "quantity": sale.quantity,
        "collected_minor": sale.collected_minor,
        "recorded_at": sale.recorded_at.isoformat(),
        "admissions": [{"id": str(item.id), "position": item.position,
                        "admitted_at": item.admitted_at.isoformat()}
                       for item in sale.admissions.order_by("position")],
    }


def occupied_capacity(performance):
    """Seats held/sold online plus cash and manual pending-buyer entries."""
    online = SalesStage.objects.filter(performance=performance).aggregate(total=Sum("claimed_quantity"))["total"] or 0
    cash = CashSale.objects.filter(performance=performance).aggregate(total=Sum("quantity"))["total"] or 0
    pending_admitted = PendingBuyerDoorAdmission.objects.filter(
        order__performance=performance,
    ).aggregate(total=Sum("admitted_quantity"))["total"] or 0
    return online + cash + pending_admitted


@transaction.atomic
def record_connected_sale(*, actor, performance_id, data, now=None):
    scoped = require_door_performance(actor=actor, performance_id=performance_id)
    key, quantity, amount = _payload(data)
    fingerprint = _fingerprint(quantity=quantity, collected_minor=amount)
    performance = Performance.objects.select_for_update().select_related("event__venue").get(pk=scoped.pk)
    if not DoorAssignment.objects.filter(user=actor, performance=performance, revoked_at__isnull=True).exists():
        raise AccessDenied("No tenés acceso a esta función.")
    existing = CashSale.objects.filter(performance=performance, idempotency_key=key).first()
    if existing is not None:
        if existing.request_fingerprint != fingerprint:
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
        collected_minor=amount, recorded_by=actor, recorded_at=now,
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
