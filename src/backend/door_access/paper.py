"""Venue-scoped online closure and immutable paper admission snapshot."""

from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone

from catalog.models import Performance
from catalog.performances import get_performance
from checkout.models import Order, Ticket
from payments.models import PaymentAttempt

from .models import Admission, DoorControl, PaperSnapshot


class PaperError(Exception):
    def __init__(self, code, message, status=409):
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


def _performance(*, actor, venue_id, event_id, performance_id, active_venue_id):
    return get_performance(actor=actor, venue_id=venue_id, event_id=event_id,
                           performance_id=performance_id, active_venue_id=active_venue_id)


def sales_closed(performance_id):
    return DoorControl.objects.filter(performance_id=performance_id,
                                      online_sales_closed_at__isnull=False).exists()


def _pending_attempts(performance):
    attempts = PaymentAttempt.objects.filter(
        order__performance=performance,
        outcome__in=[PaymentAttempt.Outcome.UNKNOWN, PaymentAttempt.Outcome.PENDING],
    ).exclude(order__status=Order.Status.ISSUED).select_related("order").order_by("order__created_at", "id")
    return [{
        "attempt_id": str(attempt.id), "order_id": str(attempt.order_id),
        "buyer_name": attempt.order.buyer_name, "quantity": attempt.order.quantity,
        "payment_state": attempt.outcome,
        "provider_status": attempt.provider_status or None,
        "order_status": attempt.order.status,
    } for attempt in attempts]


def _paid_unfulfilled(performance):
    attempts = PaymentAttempt.objects.filter(
        order__performance=performance, outcome=PaymentAttempt.Outcome.APPROVED,
    ).exclude(order__status=Order.Status.ISSUED).select_related("order").order_by("order__created_at", "id")
    return [{"attempt_id": str(attempt.id), "order_id": str(attempt.order_id),
             "buyer_name": attempt.order.buyer_name, "quantity": attempt.order.quantity,
             "payment_state": attempt.outcome} for attempt in attempts]


def closure_preview(*, actor, venue_id, event_id, performance_id, active_venue_id):
    performance = _performance(actor=actor, venue_id=venue_id, event_id=event_id,
                               performance_id=performance_id, active_venue_id=active_venue_id)
    control = DoorControl.objects.filter(performance=performance).first()
    snapshot = PaperSnapshot.objects.filter(performance=performance).first()
    return {
        "performance_id": str(performance.id), "event_title": performance.event.title,
        "venue_name": performance.event.venue.name,
        "online_sales_closed_at": control.online_sales_closed_at.isoformat() if control and control.online_sales_closed_at else None,
        "mode": control.mode if control else DoorControl.Mode.DIGITAL,
        "mode_locked_at": control.locked_at.isoformat() if control and control.locked_at else None,
        "snapshot_id": str(snapshot.id) if snapshot else None,
        "pending_attempts": snapshot.document.get("pending_attempts", []) if snapshot else _pending_attempts(performance),
        "paid_unfulfilled": _paid_unfulfilled(performance),
    }


def _confirmed_performance(body, performance):
    if not isinstance(body, dict) or body.get("performance_id") != str(performance.id) or body.get("confirm") is not True:
        raise PaperError("confirmation_required", "Confirmá la función indicada antes de continuar.", 400)


def close_online_sales(*, actor, venue_id, event_id, performance_id, active_venue_id, body):
    scoped = _performance(actor=actor, venue_id=venue_id, event_id=event_id,
                          performance_id=performance_id, active_venue_id=active_venue_id)
    _confirmed_performance(body, scoped)
    with transaction.atomic():
        performance = Performance.objects.select_for_update().get(pk=scoped.pk)
        control, _ = DoorControl.objects.get_or_create(performance=performance)
        control = DoorControl.objects.select_for_update().get(pk=control.pk)
        if (control.mode == DoorControl.Mode.DIGITAL and control.locked_at is not None
                or Admission.objects.filter(performance=performance).exists()):
            raise PaperError("digital_mode_locked", "Esta función ya tiene ingresos digitales y no puede pasar a papel.")
        if control.online_sales_closed_at is None:
            control.online_sales_closed_at = timezone.now()
            control.closed_by = actor
            control.save(update_fields=["online_sales_closed_at", "closed_by"])
    return closure_preview(actor=actor, venue_id=venue_id, event_id=event_id,
                           performance_id=performance_id, active_venue_id=active_venue_id)


def _ticket_rows(performance):
    tickets = Ticket.objects.filter(
        order__performance=performance, order__status=Order.Status.ISSUED,
        status=Ticket.Status.VALID,
    ).select_related("order").order_by("order__buyer_name", "order__created_at", "position")
    return [{"ticket_id": str(ticket.id), "order_id": str(ticket.order_id),
             "buyer_name": ticket.order.buyer_name, "human_code": ticket.human_code,
             "position": ticket.position + 1, "order_quantity": ticket.order.quantity}
            for ticket in tickets]


def print_snapshot(*, actor, venue_id, event_id, performance_id, active_venue_id, body):
    scoped = _performance(actor=actor, venue_id=venue_id, event_id=event_id,
                          performance_id=performance_id, active_venue_id=active_venue_id)
    _confirmed_performance(body, scoped)
    with transaction.atomic():
        performance = Performance.objects.select_for_update().select_related("event__venue").get(pk=scoped.pk)
        control = DoorControl.objects.select_for_update().filter(performance=performance).first()
        if control is None or control.online_sales_closed_at is None:
            raise PaperError("sales_not_closed", "Primero cerrá la venta online de esta función.")
        existing = PaperSnapshot.objects.filter(performance=performance).first()
        if existing is not None:
            return {"snapshot_id": str(existing.id), **existing.document}
        if control.locked_at is not None or Admission.objects.filter(performance=performance).exists():
            raise PaperError("digital_mode_locked", "Esta función ya tiene ingresos digitales y no puede pasar a papel.")
        now = timezone.now()
        control.mode = DoorControl.Mode.PAPER
        control.locked_at = now
        control.save(update_fields=["mode", "locked_at"])
        venue = performance.event.venue
        document = {
            "snapshot_status": "paper_locked",
            "event_title": performance.event.title,
            "venue_name": venue.name,
            "performance_id": str(performance.id),
            "starts_at_local": performance.starts_at.astimezone(ZoneInfo(venue.timezone)).strftime("%Y-%m-%dT%H:%M"),
            "venue_timezone": venue.timezone,
            "generated_at": now.isoformat(),
            "online_sales_closed_at": control.online_sales_closed_at.isoformat(),
            "confirmed_tickets": _ticket_rows(performance),
            "pending_attempts": _pending_attempts(performance),
            "paid_unfulfilled": _paid_unfulfilled(performance),
        }
        snapshot = PaperSnapshot.objects.create(performance=performance, generated_at=now,
                                                generated_by=actor, document=document)
        return {"snapshot_id": str(snapshot.id), **document}


def get_snapshot(*, actor, venue_id, event_id, performance_id, active_venue_id):
    performance = _performance(actor=actor, venue_id=venue_id, event_id=event_id,
                               performance_id=performance_id, active_venue_id=active_venue_id)
    snapshot = PaperSnapshot.objects.filter(performance=performance).first()
    if snapshot is None:
        raise PaperError("snapshot_missing", "La lista de papel todavía no fue generada.", 404)
    return {"snapshot_id": str(snapshot.id), **snapshot.document}
