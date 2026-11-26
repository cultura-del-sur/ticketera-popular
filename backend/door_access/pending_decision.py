"""Append-only paper-door decisions for buyers printed as payment pending."""

import hashlib
import json
import uuid

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from access.models import VenueMembership
from access.services import AccessDenied
from catalog.models import Performance
from checkout.models import Order
from payments.models import PaymentAttempt
from payments.reconciliation import reconcile_attempt

from .models import DoorControl, PaperSnapshot, PendingBuyerDecision, PendingBuyerDoorAdmission
from .paper import _performance


class PendingDecisionError(Exception):
    def __init__(self, code, message, status=409):
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


def _case(*, actor, venue_id, event_id, performance_id, active_venue_id, order_id):
    performance = _performance(actor=actor, venue_id=venue_id, event_id=event_id,
                               performance_id=performance_id, active_venue_id=active_venue_id)
    try:
        identifier = uuid.UUID(str(order_id))
    except (TypeError, ValueError, AttributeError):
        raise PendingDecisionError("not_found", "El caso no está disponible.", 404) from None
    snapshot = PaperSnapshot.objects.filter(performance=performance).first()
    if snapshot is None:
        raise PendingDecisionError("not_found", "El caso no está disponible.", 404)
    row = next((item for item in snapshot.document.get("pending_attempts", [])
                if item.get("order_id") == str(identifier)), None)
    if row is None:
        raise PendingDecisionError("not_found", "El caso no está disponible.", 404)
    order = Order.objects.filter(pk=identifier, performance=performance).first()
    if order is None:
        raise PendingDecisionError("not_found", "El caso no está disponible.", 404)
    return performance, snapshot, row, order


def _decision_data(decision):
    admission = getattr(decision, "actual_admission", None)
    return {
        "id": str(decision.id), "choice": decision.choice,
        "context": decision.context, "decided_by": decision.decided_by.get_username(),
        "decided_at": decision.decided_at.isoformat(),
        "observed_payment_state": decision.observed_payment_state,
        "observed_order_status": decision.observed_order_status,
        "observed_checked_at": decision.observed_checked_at.isoformat() if decision.observed_checked_at else None,
        "actual_admission": {
            "id": str(admission.id), "quantity": admission.admitted_quantity,
            "admitted_at": admission.admitted_at.isoformat(),
        } if admission else None,
    }


def case_status(*, actor, venue_id, event_id, performance_id, active_venue_id, order_id):
    performance, snapshot, row, order = _case(
        actor=actor, venue_id=venue_id, event_id=event_id,
        performance_id=performance_id, active_venue_id=active_venue_id, order_id=order_id,
    )
    attempt = PaymentAttempt.objects.filter(order=order).first()
    decisions = PendingBuyerDecision.objects.filter(snapshot=snapshot, order=order).select_related(
        "decided_by", "actual_admission",
    ).order_by("decided_at", "id")
    return {
        "performance_id": str(performance.id), "order_id": str(order.id),
        "buyer_name": row["buyer_name"], "quantity": row["quantity"],
        "snapshot_id": str(snapshot.id), "snapshot_generated_at": snapshot.generated_at.isoformat(),
        "snapshot_payment_state": row["payment_state"],
        "current_payment_state": attempt.outcome if attempt else "unknown",
        "current_provider_status": attempt.provider_status if attempt else "",
        "current_checked_at": attempt.checked_at.isoformat() if attempt and attempt.checked_at else None,
        "current_order_status": order.status,
        "decisions": [_decision_data(item) for item in decisions],
    }


def refresh_case(*, actor, venue_id, event_id, performance_id, active_venue_id, order_id, provider=None):
    _, _, _, order = _case(actor=actor, venue_id=venue_id, event_id=event_id,
                           performance_id=performance_id, active_venue_id=active_venue_id,
                           order_id=order_id)
    attempt = PaymentAttempt.objects.filter(order=order).first()
    if attempt is None or not attempt.provider_order_id:
        raise PendingDecisionError("status_unavailable", "Aún no hay un pago del proveedor para consultar.", 409)
    reconcile_attempt(attempt_id=attempt.id, provider=provider)
    return case_status(actor=actor, venue_id=venue_id, event_id=event_id,
                       performance_id=performance_id, active_venue_id=active_venue_id,
                       order_id=order_id)


def _validated_input(data, order):
    if not isinstance(data, dict):
        raise PendingDecisionError("invalid_request", "Ingresá la decisión y su contexto.", 400)
    try:
        key = uuid.UUID(str(data.get("idempotency_key")))
    except (TypeError, ValueError, AttributeError):
        raise PendingDecisionError("invalid_request", "La clave de reintento no es válida.", 400) from None
    choice = data.get("choice")
    context = data.get("context")
    quantity = data.get("entered_quantity")
    if choice not in PendingBuyerDecision.Choice.values:
        raise PendingDecisionError("invalid_request", "Elegí permitir o denegar el ingreso.", 400)
    if not isinstance(context, str) or len(context.strip()) < 3 or len(context.strip()) > 1000:
        raise PendingDecisionError("invalid_request", "Describí brevemente la decisión (3 a 1000 caracteres).", 400)
    if type(quantity) is not int or quantity < 0 or quantity > order.quantity:
        raise PendingDecisionError("invalid_request", "Ingresá una cantidad real entre 0 y la cantidad del pedido.", 400)
    if (choice == PendingBuyerDecision.Choice.DENY and quantity != 0):
        raise PendingDecisionError("invalid_request", "Un ingreso denegado no puede registrar asistentes.", 400)
    fingerprint = hashlib.sha256(json.dumps(
        [str(order.id), choice, context.strip(), quantity], ensure_ascii=False,
        separators=(",", ":"),
    ).encode()).hexdigest()
    return key, choice, context.strip(), quantity, fingerprint


def record_decision(*, actor, venue_id, event_id, performance_id, active_venue_id, order_id, data):
    scoped, snapshot, _, order_ref = _case(
        actor=actor, venue_id=venue_id, event_id=event_id,
        performance_id=performance_id, active_venue_id=active_venue_id, order_id=order_id,
    )
    key, choice, context, quantity, fingerprint = _validated_input(data, order_ref)
    with transaction.atomic():
        performance = Performance.objects.select_for_update().get(pk=scoped.pk)
        # Serialize a concurrent venue-access revocation with this decision.
        if not VenueMembership.objects.select_for_update().filter(
            user=actor, venue_id=venue_id, revoked_at__isnull=True,
        ).exists():
            raise AccessDenied("No tenés acceso a esta función.")
        control = DoorControl.objects.select_for_update().get(performance=performance)
        if control.mode != DoorControl.Mode.PAPER or control.locked_at is None:
            raise PendingDecisionError("paper_mode_required", "Esta función no tiene una lista de papel bloqueada.")
        order = Order.objects.select_for_update().get(pk=order_ref.pk)
        attempt = PaymentAttempt.objects.select_for_update().get(order=order)
        existing = PendingBuyerDecision.objects.select_related("decided_by", "actual_admission").filter(
            idempotency_key=key,
        ).first()
        if existing is not None:
            if existing.order_id != order.id or existing.request_fingerprint != fingerprint:
                raise PendingDecisionError("idempotency_conflict", "Esta clave ya corresponde a otra decisión.")
            return _decision_data(existing)
        admitted = PendingBuyerDoorAdmission.objects.filter(order=order).aggregate(total=Sum("admitted_quantity"))["total"] or 0
        if admitted + quantity > order.quantity:
            raise PendingDecisionError("quantity_exceeded", "La cantidad ingresada supera las entradas de este pedido.")
        now = timezone.now()
        decision = PendingBuyerDecision.objects.create(
            snapshot=snapshot, order=order, idempotency_key=key, request_fingerprint=fingerprint,
            choice=choice, context=context, observed_payment_state=attempt.outcome,
            observed_order_status=order.status, observed_checked_at=attempt.checked_at,
            decided_by=actor, decided_at=now,
        )
        if quantity:
            PendingBuyerDoorAdmission.objects.create(
                order=order, decision=decision, admitted_quantity=quantity,
                admitted_by=actor, admitted_at=now,
            )
        return _decision_data(PendingBuyerDecision.objects.select_related(
            "decided_by", "actual_admission",
        ).get(pk=decision.pk))
