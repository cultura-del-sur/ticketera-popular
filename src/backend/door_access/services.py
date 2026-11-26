"""Performance-scoped door assignments and worker-safe reads."""

import uuid
from datetime import timezone as dt_timezone
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from access.services import AccessDenied
from catalog.performances import get_performance

from .models import DoorAssignment


class DoorValidationError(Exception):
    def __init__(self, fields):
        self.fields = fields
        super().__init__(str(fields))


def _admin_performance(*, actor, venue_id, event_id, performance_id, active_venue_id):
    return get_performance(
        actor=actor, venue_id=venue_id, event_id=event_id,
        performance_id=performance_id, active_venue_id=active_venue_id,
    )


def _worker_account(username):
    if not isinstance(username, str) or not username.strip():
        raise DoorValidationError({"username": "Ingresá el usuario de la persona."})
    user = get_user_model().objects.filter(username=username.strip(), is_active=True).first()
    if user is None:
        raise DoorValidationError({"username": "No encontramos una cuenta activa con ese usuario."})
    return user


def _assignment_data(assignment):
    return {
        "id": str(assignment.id), "user_id": assignment.user_id,
        "username": assignment.user.get_username(), "active": assignment.active,
        "granted_at": assignment.granted_at.astimezone(dt_timezone.utc).isoformat().replace("+00:00", "Z"),
        "revoked_at": assignment.revoked_at.astimezone(dt_timezone.utc).isoformat().replace("+00:00", "Z") if assignment.revoked_at else None,
    }


def list_assignments(*, actor, venue_id, event_id, performance_id, active_venue_id):
    performance = _admin_performance(actor=actor, venue_id=venue_id, event_id=event_id,
                                     performance_id=performance_id, active_venue_id=active_venue_id)
    return [_assignment_data(item) for item in DoorAssignment.objects.filter(
        performance=performance, revoked_at__isnull=True,
    ).select_related("user").order_by("user__username", "id")]


@transaction.atomic
def assign_worker(*, actor, venue_id, event_id, performance_id, active_venue_id, username):
    performance = _admin_performance(actor=actor, venue_id=venue_id, event_id=event_id,
                                     performance_id=performance_id, active_venue_id=active_venue_id)
    worker = _worker_account(username)
    assignment, _ = DoorAssignment.objects.select_for_update().get_or_create(
        user=worker, performance=performance,
        defaults={"granted_at": timezone.now(), "granted_by": actor},
    )
    if assignment.revoked_at is not None:
        assignment.granted_at = timezone.now()
        assignment.granted_by = actor
        assignment.revoked_at = None
        assignment.revoked_by = None
        assignment.save(update_fields=["granted_at", "granted_by", "revoked_at", "revoked_by"])
    return _assignment_data(assignment)


@transaction.atomic
def revoke_worker(*, actor, venue_id, event_id, performance_id, active_venue_id, user_id):
    performance = _admin_performance(actor=actor, venue_id=venue_id, event_id=event_id,
                                     performance_id=performance_id, active_venue_id=active_venue_id)
    try:
        user_pk = int(user_id)
    except (TypeError, ValueError):
        raise AccessDenied("No tenés acceso a esta asignación.") from None
    assignment = DoorAssignment.objects.select_for_update().filter(
        user_id=user_pk, performance=performance, revoked_at__isnull=True,
    ).select_related("user").first()
    if assignment is None:
        raise AccessDenied("No tenés acceso a esta asignación.")
    assignment.revoked_at = timezone.now()
    assignment.revoked_by = actor
    assignment.save(update_fields=["revoked_at", "revoked_by"])
    return _assignment_data(assignment)


def _require_worker(user):
    if not user.is_authenticated or not user.is_active:
        raise AccessDenied("No tenés acceso a esta función.")


def _door_performance_data(performance):
    venue = performance.event.venue
    local = performance.starts_at.astimezone(ZoneInfo(venue.timezone))
    return {
        "id": str(performance.id), "event_id": str(performance.event_id),
        "event_title": performance.event.title,
        "venue": {"id": str(venue.id), "name": venue.name, "timezone": venue.timezone},
        "starts_at": performance.starts_at.astimezone(dt_timezone.utc).isoformat().replace("+00:00", "Z"),
        "starts_at_local": local.strftime("%Y-%m-%dT%H:%M"),
    }


def assigned_door_performances(*, actor):
    _require_worker(actor)
    assignments = DoorAssignment.objects.filter(
        user=actor, revoked_at__isnull=True,
    ).select_related("performance__event__venue").order_by("performance__starts_at", "performance_id")
    return [_door_performance_data(item.performance) for item in assignments]


def require_door_performance(*, actor, performance_id):
    """Use for every future door operation; never reveal a different performance."""
    _require_worker(actor)
    try:
        identifier = uuid.UUID(str(performance_id))
    except (TypeError, ValueError, AttributeError):
        raise AccessDenied("No tenés acceso a esta función.") from None
    assignment = DoorAssignment.objects.filter(
        user=actor, performance_id=identifier, revoked_at__isnull=True,
    ).select_related("performance__event__venue").first()
    if assignment is None:
        raise AccessDenied("No tenés acceso a esta función.")
    return assignment.performance


def door_performance(*, actor, performance_id):
    return _door_performance_data(require_door_performance(actor=actor, performance_id=performance_id))
