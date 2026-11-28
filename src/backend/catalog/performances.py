import re
import uuid
from datetime import datetime, timezone as dt_timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pricing.money import money_string, parse_ars
from django.db import transaction

from access import services as access_services

from .models import Event, Performance
from .services import EventValidationError, get_event


def _local_instant(raw, timezone_name):
    if not isinstance(raw, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", raw):
        raise EventValidationError({"starts_at_local": "Ingresá fecha y hora local en formato AAAA-MM-DDTHH:mm."})
    try:
        local = datetime.strptime(raw, "%Y-%m-%dT%H:%M")
        zone = ZoneInfo(timezone_name)
    except ValueError:
        raise EventValidationError({"starts_at_local": "Ingresá una fecha y hora válida."}) from None
    except ZoneInfoNotFoundError:
        raise EventValidationError({"starts_at_local": "La zona horaria del espacio no es válida."}) from None
    candidates = []
    for fold in (0, 1):
        aware = local.replace(tzinfo=zone, fold=fold)
        utc = aware.astimezone(dt_timezone.utc)
        if utc.astimezone(zone).replace(tzinfo=None) == local and utc not in candidates:
            candidates.append(utc)
    if len(candidates) != 1:
        raise EventValidationError({"starts_at_local": "Esa hora local es ambigua o no existe en el espacio."})
    return candidates[0]


def performance_data(performance):
    from .publication import performance_publication

    zone_name = performance.event.venue.timezone
    local = performance.starts_at.astimezone(ZoneInfo(zone_name))
    publication_status = performance_publication(performance)
    return {
        "id": str(performance.id),
        "event_id": str(performance.event_id),
        "starts_at": performance.starts_at.astimezone(dt_timezone.utc).isoformat().replace("+00:00", "Z"),
        "starts_at_local": local.strftime("%Y-%m-%dT%H:%M"),
        "venue_timezone": zone_name,
        "capacity": performance.capacity,
        "base_price": money_string(performance.base_price),
        "status": publication_status["state"],
        "publication_status": publication_status,
    }


def list_performances(*, actor, venue_id, event_id, active_venue_id):
    event = get_event(actor=actor, venue_id=venue_id, event_id=event_id, active_venue_id=active_venue_id)
    return list(Performance.objects.filter(event=event).select_related("event__venue"))


def get_performance(*, actor, venue_id, event_id, performance_id, active_venue_id):
    event = get_event(actor=actor, venue_id=venue_id, event_id=event_id, active_venue_id=active_venue_id)
    try:
        identifier = uuid.UUID(str(performance_id))
    except (ValueError, TypeError, AttributeError):
        raise access_services.AccessDenied("No tenés acceso a esta función.") from None
    performance = Performance.objects.filter(event=event, id=identifier).select_related("event__venue").first()
    if performance is None:
        raise access_services.AccessDenied("No tenés acceso a esta función.")
    return performance


@transaction.atomic
def save_performance(*, actor, venue_id, event_id, active_venue_id, data, performance_id=None):
    scoped_event = get_event(actor=actor, venue_id=venue_id, event_id=event_id, active_venue_id=active_venue_id)
    event = Event.objects.select_for_update().select_related("venue").get(pk=scoped_event.pk)
    if not isinstance(data, dict):
        raise EventValidationError({"body": "Ingresá los datos de la función."})
    creating = performance_id is None
    if creating:
        performance = Performance(event=event)
    else:
        try:
            identifier = uuid.UUID(str(performance_id))
        except (ValueError, TypeError, AttributeError):
            raise access_services.AccessDenied("No tenés acceso a esta función.") from None
        performance = Performance.objects.select_for_update().filter(event=event, id=identifier).first()
        if performance is None:
            raise access_services.AccessDenied("No tenés acceso a esta función.")
    errors = {}
    for key in data.keys() - {"starts_at_local", "capacity", "base_price"}:
        errors[key] = "Campo desconocido."
    if creating or "starts_at_local" in data:
        try:
            starts_at = _local_instant(data.get("starts_at_local"), event.venue.timezone)
        except EventValidationError as error:
            errors.update(error.fields)
        else:
            performance.starts_at = starts_at
    capacity = data.get("capacity", None if creating else performance.capacity)
    if type(capacity) is not int or capacity <= 0:
        errors["capacity"] = "Ingresá una capacidad positiva."
    elif capacity < event.max_tickets_per_order:
        errors["capacity"] = "La capacidad no puede ser menor que el máximo por pedido del evento."
    price = parse_ars(data.get("base_price", event.default_price if creating else performance.base_price))
    if price is None or price <= 0:
        errors["base_price"] = "Ingresá un precio positivo en ARS."
    if errors:
        raise EventValidationError(errors)
    performance.capacity = capacity
    performance.base_price = price
    performance.save()
    return Performance.objects.select_related("event__venue").get(pk=performance.pk)
