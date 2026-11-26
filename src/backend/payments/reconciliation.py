"""Authoritative, idempotent Mercado Pago Orders reconciliation."""

import hashlib
import hmac
import os
import re
import uuid
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

from access import services as access_services
from catalog import publication, stages
from catalog.models import Performance, SalesStage
from checkout.issuance import issue_tickets_locked
from checkout.models import Order
from checkout.services import expire_holds_for_performance
from coupons.models import Coupon

from .models import PaymentAttempt, PaymentException, ProviderAdjustment
from .provider import ProviderError
from .services import PaymentError, _fingerprint, get_provider


def _minor(value):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise PaymentError("provider_mismatch", "La orden del proveedor no coincide con el pedido.") from None
    if not amount.is_finite() or amount < 0 or amount.as_tuple().exponent < -2:
        raise PaymentError("provider_mismatch", "La orden del proveedor no coincide con el pedido.")
    return int(amount * 100)


def _validated_observation(attempt, result):
    order = attempt.order
    if not isinstance(result, dict) or any([
        result.get("id") != attempt.provider_order_id,
        result.get("external_reference") != str(order.id),
        str(result.get("user_id")) != attempt.destination.expected_seller_id,
        result.get("currency") != order.currency,
        result.get("type") != "online",
        result.get("processing_mode") != "manual",
    ]) or _minor(result.get("total_amount")) != order.total_minor:
        raise PaymentError("provider_mismatch", "La orden del proveedor no coincide con el pedido.")
    status, detail = result.get("status"), result.get("status_detail")
    if not isinstance(status, str) or not isinstance(detail, str) or len(status) > 40 or len(detail) > 80:
        raise PaymentError("provider_mismatch", "El estado del proveedor no es válido.")
    if status == "processed" and detail == "accredited":
        outcome = PaymentAttempt.Outcome.APPROVED
    elif status in {"created", "processing", "action_required"}:
        outcome = PaymentAttempt.Outcome.PENDING
    elif status in {"failed", "canceled", "refunded"} or detail == "partially_refunded":
        outcome = PaymentAttempt.Outcome.FAILED
    else:
        raise PaymentError("provider_unknown_status", "El estado del proveedor requiere revisión.")
    paid_value = result.get("total_paid_amount")
    paid = _minor(paid_value) if paid_value is not None else 0
    if outcome == PaymentAttempt.Outcome.APPROVED and paid_value is None:
        raise PaymentError("provider_mismatch", "Falta el importe acreditado del proveedor.")
    if outcome == PaymentAttempt.Outcome.APPROVED and paid != order.total_minor:
        raise PaymentError("provider_mismatch", "El importe acreditado no coincide con el pedido.")
    deduction = result.get("marketplace_fee")
    payments = result.get("transactions", {}).get("payments", []) if isinstance(result.get("transactions", {}), dict) else []
    payment_id = ""
    if isinstance(payments, list) and payments and isinstance(payments[0], dict):
        candidate = payments[0].get("id")
        if candidate is not None:
            payment_id = str(candidate)[:128]
    return outcome, status, detail, paid, _minor(deduction) if deduction is not None else None, payment_id


def reconcile_attempt(*, attempt_id, provider=None):
    attempt = PaymentAttempt.objects.select_related(
        "order", "destination", "order__performance__event__venue",
    ).filter(pk=attempt_id).first()
    if attempt is None or not attempt.provider_order_id:
        raise PaymentError("not_found", "El pago no está disponible.", status=404)
    token = os.environ.get(attempt.destination.credential_ref)
    if not token or _fingerprint(token) != attempt.credential_fingerprint:
        raise PaymentError("payment_not_ready", "La cuenta de cobro requiere verificación.")
    provider = provider or get_provider()
    try:
        result = provider.get_order(access_token=token, provider_order_id=attempt.provider_order_id)
    except ProviderError as error:
        raise PaymentError("provider_unavailable", "No pudimos consultar el pago. Reintentá.", status=503) from error
    outcome, status, detail, paid, marketplace_fee, payment_id = _validated_observation(attempt, result)
    with transaction.atomic():
        performance = Performance.objects.select_for_update().get(pk=attempt.order.performance_id)
        now = timezone.now()
        # Release every elapsed hold while the performance lock is held, then
        # inspect current inventory. This includes the late paid order itself.
        expire_holds_for_performance(performance_id=performance.id, now=now)
        order = Order.objects.select_for_update().get(pk=attempt.order_id)
        attempt = PaymentAttempt.objects.select_for_update().get(pk=attempt.pk)
        _import_adjustments(attempt=attempt, result=result, status=status, now=now)
        # Approval is monotonic: a later refund/chargeback is a separate fact,
        # never a reason to silently revoke issued admission rights.
        if attempt.outcome != PaymentAttempt.Outcome.APPROVED:
            attempt.outcome = outcome
        attempt.provider_status = status
        attempt.provider_status_detail = detail
        if outcome == PaymentAttempt.Outcome.APPROVED:
            attempt.confirmed_amount_minor = paid
        attempt.provider_marketplace_fee_minor = marketplace_fee
        if payment_id:
            attempt.provider_payment_id = payment_id
        attempt.checked_at = now
        attempt.save(update_fields=["outcome", "provider_status", "provider_status_detail", "confirmed_amount_minor", "provider_marketplace_fee_minor", "provider_payment_id", "checked_at", "updated_at"])
        if outcome == PaymentAttempt.Outcome.APPROVED and order.status == Order.Status.HELD and order.expires_at > now:
            issue_tickets_locked(order=order, now=now)
        elif outcome == PaymentAttempt.Outcome.APPROVED and order.status == Order.Status.EXPIRED:
            _reacquire_or_except(order=order, performance=performance, now=now)
        return _result(order, attempt)


def _reacquire_or_except(*, order, performance, now):
    if PaymentException.objects.filter(order=order).exists():
        order.status = Order.Status.PAID_UNFULFILLED
        return
    try:
        publication.public_performance(performance_id=performance.id, now=now)
    except publication.PublicNotFound:
        return _paid_unfulfilled(order, PaymentException.Reason.SALES_CLOSED)
    if now >= performance.starts_at:
        return _paid_unfulfilled(order, PaymentException.Reason.SALES_CLOSED)
    stage_rows = list(SalesStage.objects.select_for_update().filter(performance=performance).order_by("id"))
    if not stage_rows:
        return _paid_unfulfilled(order, PaymentException.Reason.STAGE_UNAVAILABLE)
    from cash_sales.services import occupied_capacity
    if performance.capacity - occupied_capacity(
        performance, replacing_manual_order_id=order.id,
    ) < order.quantity:
        return _paid_unfulfilled(order, PaymentException.Reason.CAPACITY_UNAVAILABLE)
    availability = stages.stage_availability(
        performance=performance, now=now, replacing_manual_order_id=order.id,
    )
    if availability["state"] != "available" or availability["available_quantity"] < order.quantity:
        return _paid_unfulfilled(order, PaymentException.Reason.STAGE_UNAVAILABLE)
    coupon = None
    if order.coupon_id:
        coupon = Coupon.objects.select_for_update().get(pk=order.coupon_id)
        if not coupon.is_active or coupon.remaining_uses < order.quantity:
            return _paid_unfulfilled(order, PaymentException.Reason.COUPON_UNAVAILABLE)
    active = next(row for row in stage_rows if row.id == availability["active_stage_id"])
    active.claimed_quantity += order.quantity
    active.save(update_fields=["claimed_quantity"])
    if coupon:
        coupon.reserved_uses += order.quantity
        coupon.save(update_fields=["reserved_uses", "updated_at"])
    # Preserve original sale-time stage and amounts; only allocation moves.
    order.stage = active
    order.late_reacquired_at = now
    order.status = Order.Status.HELD
    order.save(update_fields=["stage", "late_reacquired_at", "status"])
    issue_tickets_locked(order=order, now=now, late_reacquired=True)


def _paid_unfulfilled(order, reason):
    order.status = Order.Status.PAID_UNFULFILLED
    order.save(update_fields=["status"])
    PaymentException.objects.get_or_create(order=order, defaults={"reason": reason})


def _import_adjustments(*, attempt, result, status, now):
    transactions = result.get("transactions")
    transactions = transactions if isinstance(transactions, dict) else {}
    saw_refund_resource = False
    for kind, key in ((ProviderAdjustment.Kind.REFUND, "refunds"),
                      (ProviderAdjustment.Kind.CHARGEBACK, "chargebacks")):
        resources = transactions.get(key)
        if not isinstance(resources, list):
            continue
        for resource in resources:
            if not isinstance(resource, dict) or not isinstance(resource.get("id"), str) or not resource["id"]:
                continue
            if kind == ProviderAdjustment.Kind.REFUND:
                saw_refund_resource = True
            resource_id = resource["id"][:128]
            amount = resource.get("amount")
            ProviderAdjustment.objects.get_or_create(
                attempt=attempt, kind=kind, provider_resource_id=resource_id,
                defaults={"amount_minor": _minor(amount) if amount is not None else None,
                          "currency": attempt.currency,
                          "provider_status": str(resource.get("status") or "")[:40]},
            )
    if not saw_refund_resource and (status == "refunded" or result.get("status_detail") == "partially_refunded"):
        # A state transition is still an auditable provider observation when
        # the Orders response omits the individual refund resource list.
        key = f"{attempt.provider_order_id}:{status}:{result.get('status_detail')}"
        stable_id = "order-state:" + hashlib.sha256(key.encode()).hexdigest()
        ProviderAdjustment.objects.get_or_create(
            attempt=attempt, kind=ProviderAdjustment.Kind.REFUND,
            provider_resource_id=stable_id,
            defaults={"amount_minor": None, "currency": attempt.currency,
                      "provider_status": status},
        )
    if status == "canceled":
        ProviderAdjustment.objects.get_or_create(
            attempt=attempt, kind=ProviderAdjustment.Kind.CANCELLATION,
            provider_resource_id=attempt.provider_order_id,
            defaults={"amount_minor": None, "currency": attempt.currency,
                      "provider_status": status},
        )


def _result(order, attempt):
    return {"order_id": str(order.id), "payment_status": attempt.outcome,
            "order_status": order.status, "tickets_issued": order.tickets.count()}


def reconcile_staff(*, actor, venue_id, active_venue_id, order_id, provider=None):
    venue = access_services.selected_venue(user=actor, venue_id=venue_id, active_venue_id=active_venue_id)
    attempt = PaymentAttempt.objects.filter(order_id=order_id, order__performance__event__venue=venue).first()
    if attempt is None:
        raise PaymentError("not_found", "El pago no está disponible.", status=404)
    return reconcile_attempt(attempt_id=attempt.id, provider=provider)


def list_payment_exceptions(*, actor, venue_id, active_venue_id, order_id=None):
    venue = access_services.selected_venue(user=actor, venue_id=venue_id, active_venue_id=active_venue_id)
    cases = PaymentException.objects.select_related("order").filter(
        order__performance__event__venue=venue, resolved_at__isnull=True,
    ).order_by("created_at", "id")
    if order_id is not None:
        try:
            order_uuid = uuid.UUID(str(order_id))
        except (TypeError, ValueError, AttributeError):
            raise PaymentError("invalid_order_id", "Ingresá un pedido válido.", status=400) from None
        cases = cases.filter(order_id=order_uuid)
    return {"exceptions": [
        {"id": str(case.id), "order_id": str(case.order_id), "reason": case.reason,
         "status": "unresolved", "created_at": case.created_at.isoformat(),
         "quantity": case.order.quantity, "performance_id": str(case.order.performance_id),
         "buyer_email": case.order.buyer_email, "total_minor": case.order.total_minor,
         "currency": case.order.currency}
        for case in cases
    ]}


def verify_webhook(*, provider_order_id, topic, signature, request_id):
    if topic != "order" or not isinstance(provider_order_id, str) or not provider_order_id:
        raise PaymentError("invalid_webhook", "Notificación no válida.", status=400)
    attempt = PaymentAttempt.objects.select_related("destination").filter(provider_order_id=provider_order_id).first()
    if attempt is None:
        raise PaymentError("invalid_webhook", "Notificación no válida.", status=401)
    secret_ref = attempt.destination.webhook_secret_ref
    secret = os.environ.get(secret_ref) if secret_ref else None
    parts = dict(part.strip().split("=", 1) for part in signature.split(",") if "=" in part) if isinstance(signature, str) else {}
    timestamp, digest = parts.get("ts"), parts.get("v1")
    if (not secret or not isinstance(request_id, str) or not request_id
            or not timestamp or not re.fullmatch(r"[0-9]{10,16}", timestamp)
            or not digest or not re.fullmatch(r"[a-fA-F0-9]{64}", digest)):
        raise PaymentError("invalid_webhook", "Notificación no válida.", status=401)
    # MP currently sends millisecond epoch timestamps. Accept seconds too, but
    # reject stale/future signed deliveries to bound replay of a captured body.
    seconds = int(timestamp) / (1000 if len(timestamp) >= 13 else 1)
    if abs(timezone.now().timestamp() - seconds) > 600:
        raise PaymentError("invalid_webhook", "Notificación no válida.", status=401)
    manifest = f"id:{provider_order_id};request-id:{request_id};ts:{timestamp};"
    expected = hmac.new(secret.encode(), manifest.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, digest.lower()):
        raise PaymentError("invalid_webhook", "Notificación no válida.", status=401)
    return attempt.id
