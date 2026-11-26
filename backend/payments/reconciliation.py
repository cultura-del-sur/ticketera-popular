"""Authoritative, idempotent Mercado Pago Orders reconciliation."""

import hashlib
import hmac
import os
import re
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone

from access import services as access_services
from catalog.models import Performance
from checkout.issuance import issue_tickets_locked
from checkout.models import Order

from .models import PaymentAttempt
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
        Performance.objects.select_for_update().get(pk=attempt.order.performance_id)
        order = Order.objects.select_for_update().get(pk=attempt.order_id)
        attempt = PaymentAttempt.objects.select_for_update().get(pk=attempt.pk)
        # A stale provider response must never undo an approval already observed.
        if attempt.outcome == PaymentAttempt.Outcome.APPROVED and outcome != PaymentAttempt.Outcome.APPROVED:
            return _result(order, attempt)
        now = timezone.now()
        attempt.outcome = outcome
        attempt.provider_status = status
        attempt.provider_status_detail = detail
        attempt.confirmed_amount_minor = paid
        attempt.provider_marketplace_fee_minor = marketplace_fee
        attempt.provider_payment_id = payment_id
        attempt.checked_at = now
        attempt.save(update_fields=["outcome", "provider_status", "provider_status_detail", "confirmed_amount_minor", "provider_marketplace_fee_minor", "provider_payment_id", "checked_at", "updated_at"])
        if outcome == PaymentAttempt.Outcome.APPROVED and order.status == Order.Status.HELD and order.expires_at > now:
            issue_tickets_locked(order=order, now=now)
        return _result(order, attempt)


def _result(order, attempt):
    return {"order_id": str(order.id), "payment_status": attempt.outcome,
            "order_status": order.status, "tickets_issued": order.tickets.count()}


def reconcile_staff(*, actor, venue_id, active_venue_id, order_id, provider=None):
    venue = access_services.selected_venue(user=actor, venue_id=venue_id, active_venue_id=active_venue_id)
    attempt = PaymentAttempt.objects.filter(order_id=order_id, order__performance__event__venue=venue).first()
    if attempt is None:
        raise PaymentError("not_found", "El pago no está disponible.", status=404)
    return reconcile_attempt(attempt_id=attempt.id, provider=provider)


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
