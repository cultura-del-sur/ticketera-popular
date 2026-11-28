import uuid

from django.db import transaction
from django.utils import timezone

from . import slugs
from .models import Venue, VenueMembership


class AccessDenied(Exception):
    pass


def require_platform_admin(actor):
    if not actor.is_authenticated or not actor.is_active or not actor.is_superuser:
        raise AccessDenied("No tenés permiso para administrar accesos.")


def save_venue(*, actor, name, timezone_name, venue=None, slug=None):
    """Create or edit a venue. An empty slug is derived from the name on creation."""
    require_platform_admin(actor)
    if not name.strip():
        raise ValueError("El nombre del espacio es obligatorio.")
    with transaction.atomic():
        venue = venue or Venue()
        venue.name = name.strip()
        venue.timezone = timezone_name
        if slug:
            slugs.validate_slug(slug)
            if Venue.objects.exclude(pk=venue.pk).filter(slug=slug).exists():
                raise ValueError("Ya hay un espacio con esa dirección.")
            venue.slug = slug
        venue.save()
        return venue


@transaction.atomic
def grant_venue_admin(*, actor, user, venue):
    require_platform_admin(actor)
    if not user.is_active:
        raise ValueError("La persona debe tener una cuenta activa.")
    membership, _ = VenueMembership.objects.select_for_update().get_or_create(
        user=user, venue=venue,
        defaults={"granted_at": timezone.now(), "granted_by": actor},
    )
    if membership.revoked_at is not None:
        membership.granted_at = timezone.now()
        membership.granted_by = actor
        membership.revoked_at = None
        membership.revoked_by = None
        membership.save(update_fields=["granted_at", "granted_by", "revoked_at", "revoked_by"])
    return membership


@transaction.atomic
def revoke_venue_admin(*, actor, user, venue):
    require_platform_admin(actor)
    membership = VenueMembership.objects.select_for_update().get(user=user, venue=venue)
    if membership.revoked_at is None:
        membership.revoked_at = timezone.now()
        membership.revoked_by = actor
        membership.save(update_fields=["revoked_at", "revoked_by"])
    return membership


def assigned_venues(*, user):
    if not user.is_authenticated or not user.is_active:
        raise AccessDenied("Iniciá sesión para ver tus espacios.")
    return [membership.venue for membership in VenueMembership.objects.filter(
        user=user, revoked_at__isnull=True,
    ).select_related("venue").order_by("venue__name", "venue__id")]


def assigned_venue(*, user, venue_id):
    if not user.is_authenticated or not user.is_active:
        raise AccessDenied("Iniciá sesión para ver este espacio.")
    try:
        identifier = uuid.UUID(str(venue_id))
    except (ValueError, AttributeError, TypeError):
        raise AccessDenied("No tenés acceso a este espacio.") from None
    membership = VenueMembership.objects.filter(
        user=user, venue_id=identifier, revoked_at__isnull=True,
    ).select_related("venue").first()
    if membership is None:
        raise AccessDenied("No tenés acceso a este espacio.")
    return membership.venue


def selected_venue(*, user, venue_id, active_venue_id):
    """Return a venue only when it is both assigned and the current scope."""
    venue = assigned_venue(user=user, venue_id=venue_id)
    if str(venue.id) != str(active_venue_id):
        raise AccessDenied("No tenés acceso a este espacio.")
    return venue


def workspace_venues(*, user, active_venue_id):
    venues = assigned_venues(user=user)
    active = next((venue for venue in venues if str(venue.id) == active_venue_id), None)
    return venues, active, active_venue_id is not None and active is None


def platform_memberships(*, actor):
    require_platform_admin(actor)
    return VenueMembership.objects.select_related("user", "venue", "granted_by", "revoked_by")
