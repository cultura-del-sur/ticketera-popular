import uuid

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from . import slugs
from .models import Venue, VenueMembership


class AccessDenied(Exception):
    pass


def is_platform_admin(user):
    """An active superuser: reaches every venue as its administrator, without a membership."""
    return bool(user.is_authenticated and user.is_active and user.is_superuser)


def require_platform_admin(actor):
    if not is_platform_admin(actor):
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
    if is_platform_admin(user):
        return list(Venue.objects.order_by("name", "id"))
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
    if is_platform_admin(user):
        venue = Venue.objects.filter(pk=identifier).first()
        if venue is None:
            raise AccessDenied("No tenés acceso a este espacio.")
        return venue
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


def venue_access_locked(*, user, venue_id):
    """Re-check venue-admin reach inside a transaction, locking the row that grants it.

    Always locks the user row and decides from its persisted state, so a
    deactivation or demotion that lands after the caller's first check is seen
    here; a venue administrator's membership row is locked too, serializing a
    concurrent revocation with the caller's write.
    """
    if not getattr(user, "is_authenticated", False) or user.pk is None:
        return False
    # FOR NO KEY UPDATE conflicts with a deactivation or demotion UPDATE but not with FK inserts that reference the user.
    state = get_user_model().objects.select_for_update(no_key=True).filter(
        pk=user.pk,
    ).values("is_active", "is_superuser").first()
    if state is None or not state["is_active"]:
        return False
    if state["is_superuser"]:
        return True
    return VenueMembership.objects.select_for_update().filter(
        user=user, venue_id=venue_id, revoked_at__isnull=True,
    ).exists()


ROLE_ORDER = ("superadmin", "venue_admin", "artist", "door")


def venue_roles(*, user):
    """Map each venue id the user reaches to their role codes there, in ROLE_ORDER.

    A superuser holds `superadmin` at every venue, which supersedes `venue_admin`;
    artist and door roles come from live assignments only and never grant admin reach.
    """
    from artist_access.models import ArtistAssignment
    from door_access.models import DoorAssignment

    roles = {}

    def add(venue_id, role):
        roles.setdefault(venue_id, set()).add(role)

    if is_platform_admin(user):
        for venue_id in Venue.objects.values_list("id", flat=True):
            add(venue_id, "superadmin")
    else:
        for venue_id in VenueMembership.objects.filter(
            user=user, revoked_at__isnull=True,
        ).values_list("venue_id", flat=True):
            add(venue_id, "venue_admin")
    for venue_id in ArtistAssignment.objects.filter(
        user=user, revoked_at__isnull=True,
    ).values_list("event__venue_id", flat=True):
        add(venue_id, "artist")
    for venue_id in DoorAssignment.objects.filter(
        user=user, revoked_at__isnull=True,
    ).values_list("performance__event__venue_id", flat=True):
        add(venue_id, "door")
    return {venue_id: [role for role in ROLE_ORDER if role in held] for venue_id, held in roles.items()}


def workspace_venues(*, user, active_venue_id):
    """Return (admin venues, active venue, access lost, role map, artist/door-only venues)."""
    venues = assigned_venues(user=user)
    active = next((venue for venue in venues if str(venue.id) == active_venue_id), None)
    roles = venue_roles(user=user)
    admin_ids = {venue.id for venue in venues}
    # Only venues reached solely as artist or door staff; an admin role read in between never lands here.
    other_venues = list(Venue.objects.filter(pk__in=[
        venue_id for venue_id, held in roles.items()
        if venue_id not in admin_ids and not {"superadmin", "venue_admin"} & set(held)
    ]).order_by("name", "id"))
    return venues, active, active_venue_id is not None and active is None, roles, other_venues


def platform_memberships(*, actor):
    require_platform_admin(actor)
    return VenueMembership.objects.select_related("user", "venue", "granted_by", "revoked_by")
