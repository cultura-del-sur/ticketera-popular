"""Create notification intents in the ticket issuance transaction.

Only buyer confirmation is dispatchable. Venue and artist contacts await the
approved notification policy; the durable intent still records the sale.
"""

from access.models import VenueMembership
from catalog.models import EventArtist

from .models import NotificationOutbox


def enqueue_issued_order(order):
    NotificationOutbox.objects.get_or_create(
        order=order, kind=NotificationOutbox.Kind.BUYER_CONFIRMATION,
        recipient=order.buyer_email.lower(),
        defaults={"state": NotificationOutbox.State.PENDING},
    )
    venue_id = order.performance.event.venue_id
    emails = VenueMembership.objects.filter(
        venue_id=venue_id, revoked_at__isnull=True,
    ).exclude(user__email="").values_list("user__email", flat=True)
    for email in {value.lower() for value in emails}:
        NotificationOutbox.objects.get_or_create(
            order=order, kind=NotificationOutbox.Kind.VENUE_SALE, recipient=email,
            defaults={"state": NotificationOutbox.State.HELD_FOR_POLICY},
        )
    artists = EventArtist.objects.filter(event_id=order.performance.event_id).exclude(email="")
    for email in {artist.email.lower() for artist in artists}:
        NotificationOutbox.objects.get_or_create(
            order=order, kind=NotificationOutbox.Kind.ARTIST_SALE, recipient=email,
            defaults={"state": NotificationOutbox.State.HELD_FOR_POLICY},
        )
