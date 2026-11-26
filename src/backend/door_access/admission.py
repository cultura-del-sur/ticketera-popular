"""Shared authoritative admission command for web and mobile door clients."""

from django.db import models, transaction
from django.utils import timezone

from access.services import AccessDenied
from catalog.models import Performance
from checkout.models import Order, Ticket

from .models import Admission, DoorAssignment, DoorControl
from .services import require_door_performance


class AdmissionError(Exception):
    def __init__(self, code, message, *, status=409):
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


def _ticket_for_code(code):
    if not isinstance(code, str):
        raise AdmissionError("invalid_code", "Ingresá un código de entrada válido.", status=400)
    value = code.strip()
    if not value or len(value) > 128:
        raise AdmissionError("invalid_code", "Ingresá un código de entrada válido.", status=400)
    # Human codes are case-insensitive; QR tokens are opaque and case-sensitive.
    return Ticket.objects.select_for_update().select_related("order").filter(
        models.Q(human_code=value.upper()) | models.Q(qr_token=value),
    ).first()


def _admission_data(*, ticket, performance, admission, duplicate):
    result = {
        "result": "already_admitted" if duplicate else "admitted",
        "ticket_id": str(ticket.id),
        "human_code": ticket.human_code,
        "performance_id": str(performance.id),
        "admitted_at": admission.admitted_at.isoformat(),
    }
    if duplicate:
        result["buyer_name"] = ticket.order.buyer_name
        result["order_ticket_count"] = ticket.order.quantity
    return result


def admit_ticket(*, actor, performance_id, code):
    scoped = require_door_performance(actor=actor, performance_id=performance_id)
    with transaction.atomic():
        performance = Performance.objects.select_for_update().get(pk=scoped.pk)
        if not DoorAssignment.objects.filter(
            user=actor, performance=performance, revoked_at__isnull=True,
        ).exists():
            raise AccessDenied("No tenés acceso a esta función.")
        control, _ = DoorControl.objects.get_or_create(performance=performance)
        control = DoorControl.objects.select_for_update().get(pk=control.pk)
        if control.mode != DoorControl.Mode.DIGITAL:
            raise AdmissionError("paper_mode", "Esta función utiliza admisión en papel.")

        ticket = _ticket_for_code(code)
        if ticket is None:
            raise AdmissionError("unknown_ticket", "No encontramos esa entrada.", status=404)
        if ticket.order.performance_id != performance.id:
            raise AdmissionError("wrong_performance", "La entrada corresponde a otra función.")
        if ticket.order.status != Order.Status.ISSUED:
            raise AdmissionError("pending_payment", "La entrada aún no tiene pago confirmado.")
        if ticket.status != Ticket.Status.VALID:
            raise AdmissionError("invalid_ticket", "Esta entrada no es válida.")

        existing = Admission.objects.filter(ticket=ticket).first()
        if existing is not None:
            return _admission_data(ticket=ticket, performance=performance,
                                   admission=existing, duplicate=True)
        now = timezone.now()
        admission = Admission.objects.create(
            ticket=ticket, performance=performance, admitted_by=actor, admitted_at=now,
        )
        if control.locked_at is None:
            control.locked_at = now
            control.save(update_fields=["locked_at"])
        return _admission_data(ticket=ticket, performance=performance,
                               admission=admission, duplicate=False)
