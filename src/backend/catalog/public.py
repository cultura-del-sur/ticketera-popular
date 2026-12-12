"""Authoritative anonymous reads for the venue grid and performance offers."""

import uuid

from django.utils import timezone

from access.models import Venue

from . import publication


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


def is_upcoming(performance, *, now):
    """Whether a performance has not started yet.

    A performance starting exactly at ``now`` is already ``closed`` (see
    ``offer_availability``), so it is not upcoming.
    """
    return performance.starts_at > now


def upcoming_performances(performances, *, now):
    """Return the performances that have not started yet."""
    return [performance for performance in performances if is_upcoming(performance, now=now)]


def next_performance(performances, *, now):
    """Return the earliest upcoming performance, or None."""
    return min(upcoming_performances(performances, now=now),
               key=lambda performance: (performance.starts_at, str(performance.id)), default=None)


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
        upcoming = next_performance(performances, now=now)
        return (0, upcoming.starts_at, event.title.casefold(), str(event.id)) if upcoming else (
            1, now, event.title.casefold(), str(event.id),
        )

    return venue, sorted(offers, key=order_key)


def offer_availability(*, performance, now=None, expire_holds=True):
    now = now or timezone.now()
    from checkout.services import expire_holds_for_performance
    from door_access.paper import sales_closed

    if expire_holds:
        expire_holds_for_performance(performance_id=performance.id, now=now)
    if performance.starts_at <= now or sales_closed(performance.id):
        return {"state": "closed", "price": None, "available_quantity": 0, "next_opens_at": None}
    if performance.sales_open_at is not None and performance.sales_open_at > now:
        return {"state": "not_yet_open", "price": None, "available_quantity": 0,
                "next_opens_at": performance.sales_open_at}

    from cash_sales.services import occupied_capacity
    available = max(0, performance.capacity - occupied_capacity(performance))
    return {"state": "available" if available else "exhausted",
            "price": performance.base_price if available else None,
            "available_quantity": available, "next_opens_at": None}
