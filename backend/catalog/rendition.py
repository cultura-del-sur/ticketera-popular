"""A human-confirmed completion marker for a single performance."""

from django.db import transaction
from django.utils import timezone

from access.services import AccessDenied

from .models import Performance
from .performances import get_performance


class RenditionError(Exception):
    pass


@transaction.atomic
def mark_rendered(*, actor, venue_id, event_id, performance_id, active_venue_id,
                  confirmed_performance_id):
    performance = get_performance(
        actor=actor, venue_id=venue_id, event_id=event_id,
        performance_id=performance_id, active_venue_id=active_venue_id,
    )
    if str(confirmed_performance_id) != str(performance.id):
        raise AccessDenied("Confirmá la función indicada antes de guardarla.")
    locked = Performance.objects.select_for_update().get(pk=performance.pk)
    if locked.starts_at > timezone.now():
        raise RenditionError("La función todavía no comenzó.")
    if locked.rendered_at is None:
        locked.rendered_at = timezone.now()
        locked.rendered_by = actor
        locked.save(update_fields=["rendered_at", "rendered_by", "updated_at"])
    return {"performance_id": str(locked.id), "rendered_at": locked.rendered_at.isoformat()}
