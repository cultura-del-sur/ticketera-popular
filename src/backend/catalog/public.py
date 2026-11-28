"""Authoritative anonymous reads for the venue grid and performance offers."""

import uuid

from django.utils import timezone

from access.models import Venue

from . import publication, stages


def public_venue(*, venue_ref):
    """Resolve a public venue by slug, or by UUID so old links can redirect to the slug."""
    ref = str(venue_ref or "")
    venue = Venue.objects.filter(slug=ref).first()
    if venue is None:
        try:
            venue = Venue.objects.filter(pk=uuid.UUID(ref)).first()
        except ValueError:
            venue = None
    if venue is None:
        raise publication.PublicNotFound
    return venue


def venue_offers(*, venue_ref, now=None):
    """Return visible events and performances in provisional grid order."""
    now = now or timezone.now()
    venue = public_venue(venue_ref=venue_ref)
    offers = [
        (event, publication.public_performances(event=event, now=now))
        for event in publication.public_events(venue_id=venue.id, now=now)
    ]

    def order_key(item):
        event, performances = item
        upcoming = [performance.starts_at for performance in performances if performance.starts_at >= now]
        return (0, min(upcoming), event.title.casefold(), str(event.id)) if upcoming else (
            1, now, event.title.casefold(), str(event.id),
        )

    return venue, sorted(offers, key=order_key)


def offer_availability(*, performance, now=None):
    """Apply the performance closing time before stage availability."""
    now = now or timezone.now()
    from checkout.services import expire_holds_for_performance
    expire_holds_for_performance(performance_id=performance.id, now=now)
    from door_access.paper import sales_closed
    if performance.starts_at <= now or sales_closed(performance.id):
        return {
            "state": "closed", "active_stage_id": None, "price_minor": None,
            "available_quantity": 0, "next_opens_at": None,
        }
    return stages.stage_availability(performance=performance, now=now)
