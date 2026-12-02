"""One ticket ledger for venue administrators and assigned artists."""

from datetime import datetime, timedelta

from django.core.exceptions import ObjectDoesNotExist
from django.utils import timezone

from pricing.money import CENT, ZERO, money_string
from catalog.models import Performance
from catalog.services import get_event
from checkout.models import Order, Ticket
from payments.models import PaymentAttempt, PaymentException, ProviderAdjustment
from cash_sales.models import CashAdmission
from door_access.models import PaperAdmission, PendingBuyerDoorAdmission

from .services import require_artist_event


class ReportValidationError(Exception):
    def __init__(self, fields):
        self.fields = fields
        super().__init__("Revisá los filtros del reporte.")


class ReportIntegrityError(Exception):
    pass


def _parts(amount, quantity):
    cents_per_ticket, remainder = divmod(amount, quantity * CENT)
    base = cents_per_ticket * CENT
    return [base + CENT if index * CENT < remainder else base for index in range(quantity)]


def _totals(rows):
    return {
        "tickets": len(rows),
        "original_price": money_string(sum((row["original_price"] for row in rows), ZERO)),
        "discount": money_string(sum((row["discount"] for row in rows), ZERO)),
        "service_fee": money_string(sum((row["service_fee"] for row in rows), ZERO)),
        "total": money_string(sum((row["total"] for row in rows), ZERO)),
    }


def _payment(order):
    if not order.payment_required:
        return {"outcome": "not_required", "provider_status": None,
                "checked_at": None}
    try:
        attempt = order.payment_attempt
    except ObjectDoesNotExist:
        return {"outcome": "unknown", "provider_status": None,
                "checked_at": None}
    return {
        "outcome": attempt.outcome, "provider_status": attempt.provider_status or None,
        "checked_at": attempt.checked_at.isoformat() if attempt.checked_at else None,
    }


def _ledger(event):
    tickets = list(Ticket.objects.filter(
        order__performance__event=event, order__status=Order.Status.ISSUED,
    ).select_related("order__performance", "order__payment_attempt")
                   .order_by("order__issued_at", "order_id", "position"))
    grouped = {}
    for ticket in tickets:
        grouped.setdefault(ticket.order_id, []).append(ticket)
    rows = []
    payment_by_order = {}
    for order_tickets in grouped.values():
        order = order_tickets[0].order
        if len(order_tickets) != order.quantity:
            raise ReportIntegrityError("La cantidad de entradas emitidas no coincide con la venta.")
        original = _parts(order.original_price, order.quantity)
        discount = _parts(order.discount, order.quantity)
        fee = _parts(order.service_fee, order.quantity)
        payment = _payment(order)
        payment_by_order[str(order.id)] = payment
        for index, ticket in enumerate(order_tickets):
            # Total is derived per ticket, so each row reconciles exactly.
            total = original[index] - discount[index] + fee[index]
            rows.append({
                "ticket_id": str(ticket.id), "order_id": str(order.id),
                "performance_id": str(order.performance_id),
                "sale_at": (order.issued_at or ticket.issued_at).isoformat(),
                "sale_on": None, "recorded_at": None,
                "channel": "online" if order.payment_required else "invitation",
                "buyer_name": order.buyer_name, "buyer_email": order.buyer_email,
                "original_price": original[index], "discount": discount[index],
                "service_fee": fee[index], "total": total,
                "payment_outcome": payment["outcome"],
                "provenance": None,
            })
        if sum(row["total"] for row in rows if row["order_id"] == str(order.id)) != order.total:
            raise ReportIntegrityError("Los importes de la venta no concilian.")
    cash_by_sale = {}
    for admission in CashAdmission.objects.filter(sale__performance__event=event).select_related("sale").order_by(
        "sale__recorded_at", "sale_id", "position",
    ):
        cash_by_sale.setdefault(admission.sale_id, []).append(admission)
    for admissions in cash_by_sale.values():
        sale = admissions[0].sale
        if len(admissions) != sale.quantity:
            raise ReportIntegrityError("La cantidad de ingresos en efectivo no coincide con la venta.")
        prices = _parts(sale.collected, sale.quantity)
        for index, admission in enumerate(admissions):
            rows.append({
                "ticket_id": str(admission.id), "order_id": str(sale.id),
                "performance_id": str(sale.performance_id),
                "sale_at": admission.admitted_at.isoformat() if admission.admitted_at else None,
                "sale_on": admission.admitted_on.isoformat() if admission.admitted_on else None,
                "recorded_at": sale.recorded_at.isoformat(),
                "channel": "cash", "provenance": sale.provenance,
                "buyer_name": "", "buyer_email": "",
                "original_price": prices[index], "discount": 0,
                "service_fee": 0, "total": prices[index],
                "payment_outcome": "cash_collected",
            })
    rows.sort(key=lambda item: (item["sale_on"] or item["sale_at"] or "", item["order_id"], item["ticket_id"]))
    return rows, payment_by_order


def _report(event, *, performance_id=None, channel=None, now=None):
    now = now or timezone.now()
    performances = list(Performance.objects.filter(event=event).order_by("starts_at", "id"))
    allowed_performances = {str(performance.id) for performance in performances}
    errors = {}
    if performance_id and performance_id not in allowed_performances:
        errors["performance_id"] = "Elegí una función de este evento."
    if channel not in (None, "", "online", "invitation", "cash"):
        errors["channel"] = "Elegí online, invitación o efectivo."
    if errors:
        raise ReportValidationError(errors)
    rows, payments = _ledger(event)
    attendance = [{
        "kind": "paper", "performance_id": str(item.ticket.order.performance_id),
        "ticket_id": str(item.ticket_id), "order_id": str(item.ticket.order_id),
        "quantity": 1, "admitted_at": item.admitted_at.isoformat(),
        "recorded_at": item.recorded_at.isoformat(),
    } for item in PaperAdmission.objects.filter(ticket__order__performance__event=event)
        .select_related("ticket__order").order_by("admitted_at", "id")]
    attendance.extend({
        "kind": "pending_buyer", "performance_id": str(item.order.performance_id),
        "ticket_id": None, "order_id": str(item.order_id),
        "quantity": item.admitted_quantity, "admitted_at": item.admitted_at.isoformat(),
        "recorded_at": item.admitted_at.isoformat(),
    } for item in PendingBuyerDoorAdmission.objects.filter(order__performance__event=event)
        .select_related("order").order_by("admitted_at", "id"))
    attendance = [item for item in attendance if not performance_id or item["performance_id"] == performance_id]
    pending_attempts = list(PaymentAttempt.objects.filter(
        order__performance__event=event,
        outcome__in=[PaymentAttempt.Outcome.UNKNOWN, PaymentAttempt.Outcome.PENDING],
    ).values_list("checked_at", flat=True))
    selected = [row for row in rows
                if (not performance_id or row["performance_id"] == performance_id)
                and (not channel or row["channel"] == channel)]
    exceptions = list(PaymentException.objects.filter(
        order__performance__event=event,
    ).select_related("order").order_by("created_at", "id"))
    selected_exceptions = [case for case in exceptions
                           if (not performance_id or str(case.order.performance_id) == performance_id)
                           and channel not in {"invitation", "cash"}]
    unresolved = [payment for payment in payments.values() if payment["outcome"] in {"unknown", "pending"}]
    stale_before = now - timedelta(minutes=15)
    stale = any(checked_at is None or checked_at < stale_before for checked_at in pending_attempts)
    stale = stale or any(payment["checked_at"] is None or
                datetime.fromisoformat(payment["checked_at"]) < stale_before
                for payment in unresolved)
    adjustment_scope = ProviderAdjustment.objects.filter(attempt__order__performance__event=event)
    if performance_id:
        adjustment_scope = adjustment_scope.filter(attempt__order__performance_id=performance_id)
    if channel in {"invitation", "cash"}:
        adjustment_scope = adjustment_scope.none()
    adjustments = [{
        "order_id": str(item.attempt.order_id), "kind": item.kind,
        "amount": money_string(item.amount), "currency": item.currency,
        "provider_status": item.provider_status or None,
        "observed_at": item.observed_at.isoformat(),
    } for item in adjustment_scope.select_related("attempt").order_by("observed_at", "id")]
    return {
        "event": {"id": str(event.id), "title": event.title,
                  "venue_id": str(event.venue_id), "venue_name": event.venue.name,
                  "venue_timezone": event.venue.timezone},
        "generated_at": now.isoformat(),
        "freshness": "stale" if stale else "snapshot",
        "unresolved_payments": len(pending_attempts),
        "filters": {"performance_id": performance_id or None, "channel": channel or None},
        "performances": [{"id": str(performance.id), "starts_at": performance.starts_at.isoformat(),
                          "rendered_at": performance.rendered_at.isoformat() if performance.rendered_at else None}
                         for performance in performances],
        "event_totals": _totals(rows),
        "filtered_totals": _totals(selected),
        "performance_totals": [{"performance_id": str(performance.id),
                                **_totals([row for row in rows if row["performance_id"] == str(performance.id)])}
                               for performance in performances],
        "rows": [
            {**row, **{field: money_string(row[field])
                       for field in ("original_price", "discount", "service_fee", "total")}}
            for row in selected
        ],
        "attendance": attendance,
        "payment_adjustments": adjustments,
        "payment_exceptions": [{
            "order_id": str(case.order_id), "performance_id": str(case.order.performance_id),
            "reason": case.reason, "quantity": case.order.quantity,
            "total": money_string(case.order.total),
            "created_at": case.created_at.isoformat(),
            "resolved_at": case.resolved_at.isoformat() if case.resolved_at else None,
        } for case in selected_exceptions],
        "unavailable_channels": [],
    }


def artist_report(*, user, event_id, performance_id=None, channel=None):
    event = require_artist_event(user=user, event_id=event_id)
    return _report(event, performance_id=performance_id, channel=channel)


def venue_report(*, actor, venue_id, event_id, active_venue_id, performance_id=None, channel=None):
    event = get_event(actor=actor, venue_id=venue_id, event_id=event_id,
                      active_venue_id=active_venue_id)
    return _report(event, performance_id=performance_id, channel=channel)
