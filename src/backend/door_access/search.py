"""Bounded, performance-scoped door desk lookup."""

from django.db.models import Q

from checkout.models import Order, Ticket

from .models import DoorControl
from .services import require_door_performance


class DoorSearchError(Exception):
    def __init__(self, code, message, status=400):
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


def search_tickets(*, actor, performance_id, query):
    performance = require_door_performance(actor=actor, performance_id=performance_id)
    control = DoorControl.objects.filter(performance=performance).first()
    if control is not None and control.mode != DoorControl.Mode.DIGITAL:
        raise DoorSearchError("paper_mode", "Esta función utiliza admisión en papel.", 409)
    if not isinstance(query, str) or len(query.strip()) < 2 or len(query.strip()) > 100:
        raise DoorSearchError("invalid_query", "Ingresá al menos dos caracteres del nombre o código.")
    needle = query.strip()
    tickets = Ticket.objects.filter(order__performance=performance).filter(
        Q(order__buyer_name__icontains=needle) | Q(human_code__icontains=needle),
    ).select_related("order", "admission").order_by("order__buyer_name", "human_code")[:25]
    results = []
    for ticket in tickets:
        admission = getattr(ticket, "admission", None)
        if ticket.order.status != Order.Status.ISSUED:
            state = "pending_payment"
        elif ticket.status != Ticket.Status.VALID:
            state = "invalid"
        elif admission is not None:
            state = "admitted"
        else:
            state = "unused"
        results.append({
            "ticket_id": str(ticket.id), "human_code": ticket.human_code,
            "buyer_name": ticket.order.buyer_name,
            "performance_id": str(performance.id),
            "status": state,
            "admitted_at": admission.admitted_at.isoformat() if admission else None,
        })
    return results
