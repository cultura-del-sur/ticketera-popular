"""Authoritative sales-stage configuration and timed availability."""

from datetime import datetime, timezone as datetime_timezone

from django.db import transaction
from django.utils import timezone

from . import performances
from .models import Performance, SalesStage
from .services import EventValidationError


class StageValidationError(Exception):
    def __init__(self, fields):
        self.fields = fields
        super().__init__("Revisá las etapas de venta indicadas.")


def _opening(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if timezone.is_naive(parsed):
        return None
    return parsed.astimezone(datetime_timezone.utc)


def _validated_stages(items, performance):
    if not isinstance(items, list):
        raise StageValidationError({"stages": "Ingresá una lista de etapas."})
    errors = {}
    normalized = []
    previous_opening = None
    allocation_total = 0
    for index, item in enumerate(items):
        prefix = f"stages.{index}"
        if not isinstance(item, dict):
            errors[prefix] = "Ingresá los datos de la etapa."
            continue
        for field in item.keys() - {"opens_at", "opens_at_local", "price_minor", "allocation"}:
            errors[f"{prefix}.{field}"] = "Campo desconocido."
        if "opens_at_local" in item and "opens_at" in item:
            opening = None
            errors[f"{prefix}.opens_at_local"] = "Ingresá una sola fecha de apertura."
        elif "opens_at_local" in item:
            try:
                opening = performances._local_instant(item["opens_at_local"], performance.event.venue.timezone)
            except EventValidationError as error:
                opening = None
                errors[f"{prefix}.opens_at_local"] = error.fields["starts_at_local"]
        else:
            opening = _opening(item.get("opens_at"))
        time_field = "opens_at_local" if "opens_at_local" in item else "opens_at"
        if opening is None:
            errors.setdefault(f"{prefix}.{time_field}", "Ingresá una fecha y hora válida.")
        elif previous_opening is not None and opening <= previous_opening:
            errors[f"{prefix}.{time_field}"] = "Las aperturas deben estar en orden creciente."
        elif opening >= performance.starts_at:
            errors[f"{prefix}.{time_field}"] = "La etapa debe abrir antes de la función."
        if opening is not None:
            previous_opening = opening
        price = item.get("price_minor")
        if type(price) is not int or price <= 0:
            errors[f"{prefix}.price_minor"] = "Ingresá un precio positivo en centavos de ARS."
        allocation = item.get("allocation")
        if type(allocation) is not int or allocation <= 0:
            errors[f"{prefix}.allocation"] = "Ingresá una cantidad positiva."
        else:
            allocation_total += allocation
        if opening is not None and type(price) is int and price > 0 and type(allocation) is int and allocation > 0:
            normalized.append((opening, price, allocation))
    if allocation_total > performance.capacity:
        errors["stages"] = f"La suma de asignaciones no puede superar la capacidad de {performance.capacity}."
    if errors:
        raise StageValidationError(errors)
    return normalized


def list_sales_stages(*, actor, venue_id, event_id, performance_id, active_venue_id):
    performance = performances.get_performance(
        actor=actor, venue_id=venue_id, event_id=event_id,
        performance_id=performance_id, active_venue_id=active_venue_id,
    )
    return list(performance.sales_stages.order_by("position", "id"))


@transaction.atomic
def replace_sales_stages(*, actor, venue_id, event_id, performance_id, active_venue_id, data):
    performance = performances.get_performance(
        actor=actor, venue_id=venue_id, event_id=event_id,
        performance_id=performance_id, active_venue_id=active_venue_id,
    )
    performance = Performance.objects.select_for_update().get(pk=performance.pk)
    if not isinstance(data, dict) or set(data) != {"stages"}:
        raise StageValidationError({"body": "Ingresá un objeto con la lista de etapas."})
    normalized = _validated_stages(data["stages"], performance)
    if performance.sales_stages.filter(claimed_quantity__gt=0).exists():
        raise StageValidationError({"stages": "No se puede cambiar una programación con entradas reservadas o vendidas."})
    performance.sales_stages.all().delete()
    SalesStage.objects.bulk_create([
        SalesStage(performance=performance, position=index, opens_at=opening,
                   price_minor=price, allocation=allocation)
        for index, (opening, price, allocation) in enumerate(normalized)
    ])
    return list(performance.sales_stages.order_by("position", "id"))


def stage_availability(*, performance, now=None, replacing_manual_order_id=None):
    """Evaluate only the stage timetable; publication and closure gate it upstream.

    Checkout must lock the performance and stage rows before consuming this
    result, and update claimed quantities in the same transaction.
    """
    now = now or timezone.now()
    stages = list(performance.sales_stages.order_by("opens_at", "position"))
    if not stages:
        return {"state": "not_configured", "active_stage_id": None,
                "price_minor": None, "available_quantity": 0, "next_opens_at": None}
    opened = [stage for stage in stages if stage.opens_at <= now]
    upcoming = next((stage for stage in stages if stage.opens_at > now), None)
    if not opened:
        return {"state": "not_yet_open", "active_stage_id": None,
                "price_minor": None, "available_quantity": 0,
                "next_opens_at": stages[0].opens_at}
    active = opened[-1]
    # Unused allocations from every earlier stage roll into the current one.
    from cash_sales.services import occupied_capacity

    physical_remaining = max(performance.capacity - occupied_capacity(
        performance, replacing_manual_order_id=replacing_manual_order_id,
    ), 0)
    available = min(sum(stage.allocation - stage.claimed_quantity for stage in opened), physical_remaining)
    if available > 0:
        state = "available"
    elif physical_remaining == 0:
        state = "exhausted"
    elif upcoming is not None:
        state = "paused"
    else:
        state = "exhausted"
    return {"state": state, "active_stage_id": active.id,
            "price_minor": active.price_minor if state == "available" else None,
            "available_quantity": max(available, 0),
            "next_opens_at": upcoming.opens_at if state == "paused" else None}
