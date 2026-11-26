"""Private publication commands and authoritative public catalog reads."""

import uuid
from datetime import datetime, timezone as dt_timezone
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone

from access import services as access_services

from .models import Event, Performance
from .performances import _local_instant, get_performance
from .services import EventValidationError, get_event


class PublicNotFound(Exception):
    pass


def _publication_at(data, *, venue_timezone, now):
    if not isinstance(data, dict) or not isinstance(data.get("action"), str) or data["action"] not in {"publish", "hide"}:
        raise EventValidationError({"action": "Elegí publicar u ocultar."})
    fields = set(data) - {"action", "publish_at", "publish_at_local"}
    if fields:
        raise EventValidationError({field: "Campo desconocido." for field in fields})
    if data["action"] == "hide":
        if "publish_at" in data or "publish_at_local" in data:
            raise EventValidationError({"publish_at": "Ocultar no lleva fecha de publicación."})
        return None
    if "publish_at" in data and "publish_at_local" in data:
        raise EventValidationError({"publish_at_local": "Ingresá una sola fecha de publicación."})
    if "publish_at_local" in data:
        try:
            instant = _local_instant(data["publish_at_local"], venue_timezone)
        except EventValidationError as error:
            raise EventValidationError({"publish_at_local": error.fields["starts_at_local"]}) from error
    elif "publish_at" in data:
        raw = data["publish_at"]
        try:
            instant = datetime.fromisoformat(raw.replace("Z", "+00:00")) if isinstance(raw, str) else None
        except ValueError:
            instant = None
        if instant is None or timezone.is_naive(instant):
            raise EventValidationError({"publish_at": "Ingresá una fecha y hora con zona horaria."})
        instant = instant.astimezone(dt_timezone.utc)
    else:
        return now
    if instant <= now:
        raise EventValidationError({"publish_at_local" if "publish_at_local" in data else "publish_at": "La publicación programada debe ser futura; para publicar ahora, omití la fecha."})
    return instant


def event_publication(event, *, now=None):
    now = now or timezone.now()
    if not event.is_active or event.status == "hidden":
        state, effective_at = "hidden", event.hidden_at
    elif event.status != "public" or event.publication_at is None:
        state, effective_at = "draft", None
    elif event.publication_at > now:
        state, effective_at = "scheduled", event.publication_at
    else:
        state, effective_at = "public", event.publication_at
    return _status(state, effective_at, event.venue.timezone)


def performance_publication(performance, *, now=None):
    now = now or timezone.now()
    event_state = event_publication(performance.event, now=now)["state"]
    if performance.status == "hidden":
        state, effective_at = "hidden", performance.hidden_at
        blocked_by = None
    elif performance.status != "public" or performance.publication_at is None:
        state, effective_at, blocked_by = "draft", None, None
    elif event_state != "public":
        state, effective_at, blocked_by = "hidden", performance.publication_at, "event"
    elif performance.publication_at > now:
        state, effective_at, blocked_by = "scheduled", performance.publication_at, None
    else:
        state, effective_at, blocked_by = "public", performance.publication_at, None
    result = _status(state, effective_at, performance.event.venue.timezone)
    result["blocked_by"] = blocked_by
    return result


def _status(state, effective_at, venue_timezone):
    return {
        "state": state,
        "effective_at": effective_at.astimezone(dt_timezone.utc).isoformat().replace("+00:00", "Z") if effective_at else None,
        "effective_at_local": effective_at.astimezone(ZoneInfo(venue_timezone)).strftime("%Y-%m-%dT%H:%M") if effective_at else None,
        "blocked_by": None,
    }


@transaction.atomic
def set_event_publication(*, actor, venue_id, event_id, active_venue_id, data):
    scoped = get_event(actor=actor, venue_id=venue_id, event_id=event_id, active_venue_id=active_venue_id)
    event = Event.objects.select_for_update().select_related("venue").get(pk=scoped.pk)
    now = timezone.now()
    publish_at = _publication_at(data, venue_timezone=event.venue.timezone, now=now)
    if data["action"] == "hide":
        event.status = "hidden"
        event.hidden_at = now
        event.publication_at = None
    else:
        if not event.is_active:
            raise EventValidationError({"is_active": "Activá el evento antes de publicarlo."})
        event.status = "public"
        event.publication_at = publish_at
        event.hidden_at = None
    event.save(update_fields=["status", "publication_at", "hidden_at", "updated_at"])
    return event


@transaction.atomic
def set_performance_publication(*, actor, venue_id, event_id, performance_id, active_venue_id, data):
    scoped = get_performance(
        actor=actor, venue_id=venue_id, event_id=event_id,
        performance_id=performance_id, active_venue_id=active_venue_id,
    )
    performance = Performance.objects.select_for_update().select_related("event__venue").get(pk=scoped.pk)
    now = timezone.now()
    publish_at = _publication_at(data, venue_timezone=performance.event.venue.timezone, now=now)
    if data["action"] == "hide":
        performance.status = "hidden"
        performance.hidden_at = now
        performance.publication_at = None
    else:
        if not performance.sales_stages.exists():
            raise EventValidationError({"stages": "Configurá al menos una etapa de venta antes de publicar la función."})
        performance.status = "public"
        performance.publication_at = publish_at
        performance.hidden_at = None
    performance.save(update_fields=["status", "publication_at", "hidden_at", "updated_at"])
    return performance


def public_events(*, venue_id, now=None):
    now = now or timezone.now()
    try:
        identifier = uuid.UUID(str(venue_id))
    except (TypeError, ValueError, AttributeError):
        raise PublicNotFound from None
    return list(Event.objects.filter(
        venue_id=identifier, is_active=True, status="public", publication_at__lte=now,
    ).select_related("venue").prefetch_related("artists", "images"))


def public_event(*, venue_id, event_id, now=None):
    now = now or timezone.now()
    try:
        venue_identifier = uuid.UUID(str(venue_id))
        event_identifier = uuid.UUID(str(event_id))
    except (TypeError, ValueError, AttributeError):
        raise PublicNotFound from None
    event = Event.objects.filter(
        venue_id=venue_identifier, id=event_identifier,
        is_active=True, status="public", publication_at__lte=now,
    ).select_related("venue").prefetch_related("artists", "images").first()
    if event is None:
        raise PublicNotFound
    return event


def public_performances(*, event, now=None):
    now = now or timezone.now()
    return list(Performance.objects.filter(
        event=event, status="public", publication_at__lte=now,
    ).select_related("event__venue").prefetch_related("sales_stages"))


def public_performance(*, performance_id, now=None):
    now = now or timezone.now()
    try:
        identifier = uuid.UUID(str(performance_id))
    except (TypeError, ValueError, AttributeError):
        raise PublicNotFound from None
    performance = Performance.objects.filter(
        id=identifier, status="public", publication_at__lte=now,
        event__status="public", event__publication_at__lte=now, event__is_active=True,
    ).select_related("event__venue").prefetch_related("sales_stages").first()
    if performance is None:
        raise PublicNotFound
    return performance
