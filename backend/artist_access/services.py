"""Event-scoped artist assignment and read authority."""

import uuid

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from access.services import AccessDenied
from catalog.models import Event
from catalog.services import get_event

from .models import ArtistAssignment


class ArtistValidationError(Exception):
    def __init__(self, fields):
        self.fields = fields
        super().__init__("Revisá la asignación de artista.")


def _managed_event(*, actor, venue_id, event_id, active_venue_id):
    return get_event(actor=actor, venue_id=venue_id, event_id=event_id,
                     active_venue_id=active_venue_id)


def list_assignments(*, actor, venue_id, event_id, active_venue_id):
    event = _managed_event(actor=actor, venue_id=venue_id, event_id=event_id,
                           active_venue_id=active_venue_id)
    return list(ArtistAssignment.objects.filter(event=event, revoked_at__isnull=True)
                .select_related("user").order_by("user__username", "id"))


@transaction.atomic
def grant_artist(*, actor, venue_id, event_id, active_venue_id, username):
    event = _managed_event(actor=actor, venue_id=venue_id, event_id=event_id,
                           active_venue_id=active_venue_id)
    if not isinstance(username, str) or not username.strip():
        raise ArtistValidationError({"username": "Ingresá el usuario de una cuenta existente."})
    user = get_user_model().objects.filter(username=username.strip(), is_active=True).first()
    if user is None:
        raise ArtistValidationError({"username": "No encontramos una cuenta activa con ese usuario."})
    assignment, _ = ArtistAssignment.objects.select_for_update().get_or_create(
        event=event, user=user, defaults={"granted_at": timezone.now(), "granted_by": actor},
    )
    if assignment.revoked_at is not None:
        assignment.granted_at = timezone.now()
        assignment.granted_by = actor
        assignment.revoked_at = None
        assignment.revoked_by = None
        assignment.save(update_fields=["granted_at", "granted_by", "revoked_at", "revoked_by"])
    return assignment


@transaction.atomic
def revoke_artist(*, actor, venue_id, event_id, active_venue_id, assignment_id):
    event = _managed_event(actor=actor, venue_id=venue_id, event_id=event_id,
                           active_venue_id=active_venue_id)
    try:
        identifier = uuid.UUID(str(assignment_id))
    except (TypeError, ValueError, AttributeError):
        raise AccessDenied("No tenés acceso a esta asignación.") from None
    assignment = ArtistAssignment.objects.select_for_update().filter(event=event, pk=identifier).first()
    if assignment is None:
        raise AccessDenied("No tenés acceso a esta asignación.")
    if assignment.revoked_at is None:
        assignment.revoked_at = timezone.now()
        assignment.revoked_by = actor
        assignment.save(update_fields=["revoked_at", "revoked_by"])
    return assignment


def list_artist_events(*, user):
    if not user.is_authenticated or not user.is_active:
        raise AccessDenied("Iniciá sesión para ver tus eventos.")
    return list(Event.objects.filter(
        artist_assignments__user=user,
        artist_assignments__revoked_at__isnull=True,
    ).select_related("venue").order_by("title", "id"))


def require_artist_event(*, user, event_id):
    if not user.is_authenticated or not user.is_active:
        raise AccessDenied("Iniciá sesión para ver este evento.")
    try:
        identifier = uuid.UUID(str(event_id))
    except (TypeError, ValueError, AttributeError):
        raise AccessDenied("No tenés acceso a este evento.") from None
    event = Event.objects.filter(
        id=identifier,
        artist_assignments__user=user,
        artist_assignments__revoked_at__isnull=True,
    ).select_related("venue").prefetch_related(
        "artists", "images", "coupons", "performances__sales_stages",
    ).first()
    if event is None:
        raise AccessDenied("No tenés acceso a este evento.")
    return event
