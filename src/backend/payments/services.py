"""Venue payment readiness and safe Checkout Pro attempt creation."""

import hashlib
import os
import re
import secrets
import uuid
from datetime import timedelta
from urllib.parse import urlparse

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from catalog.models import Performance
from checkout.models import Order
from checkout.services import expire_holds_for_performance

from .models import PaymentAttempt, PaymentDestination
from .provider import MercadoPagoOrdersProvider, ProviderError, trusted_checkout_url


class PaymentError(Exception):
    def __init__(self, code, message, *, status=409):
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


def get_provider():
    return MercadoPagoOrdersProvider()


def _environment():
    return getattr(settings, "PAYMENT_ENV", "test")


def _fingerprint(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def provision_destination(*, actor, venue, environment, expected_seller_id, credential_ref, webhook_secret_ref=""):
    access_services.require_platform_admin(actor)
    if environment not in PaymentDestination.Environment.values:
        raise ValueError("Elegí un ambiente de pago válido.")
    if not isinstance(expected_seller_id, str) or not expected_seller_id.strip():
        raise ValueError("Ingresá el identificador de la cuenta vendedora.")
    if not isinstance(credential_ref, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{2,127}", credential_ref):
        raise ValueError("Ingresá el nombre de una variable de entorno para la credencial.")
    if webhook_secret_ref and (not isinstance(webhook_secret_ref, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{2,127}", webhook_secret_ref)):
        raise ValueError("Ingresá el nombre de una variable de entorno para la firma webhook.")
    with transaction.atomic():
        destination, _ = PaymentDestination.objects.select_for_update().get_or_create(
            venue=venue, environment=environment,
            defaults={"expected_seller_id": expected_seller_id.strip(), "credential_ref": credential_ref,
                      "webhook_secret_ref": webhook_secret_ref},
        )
        if (destination.expected_seller_id != expected_seller_id.strip()
                or destination.credential_ref != credential_ref
                or (webhook_secret_ref and destination.webhook_secret_ref != webhook_secret_ref)):
            destination.expected_seller_id = expected_seller_id.strip()
            destination.credential_ref = credential_ref
            if webhook_secret_ref:
                destination.webhook_secret_ref = webhook_secret_ref
            destination.verified_seller_id = ""
            destination.credential_fingerprint = ""
            destination.verified_at = None
            destination.save()
        return destination


def _return_base_ready():
    base = getattr(settings, "PAYMENT_RETURN_BASE_URL", "")
    parsed = urlparse(base)
    if not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        return False
    return parsed.scheme == "https" or (_environment() == "test" and parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1"})


def _state_for_venue(venue):
    environment = _environment()
    destination = PaymentDestination.objects.filter(venue=venue, environment=environment).first()
    if destination is None:
        return {"ready": False, "reason": "not_configured", "environment": environment, "seller_id": None}, None, None
    result = {"ready": False, "reason": "unverified", "environment": environment,
              "seller_id": destination.expected_seller_id}
    token = os.environ.get(destination.credential_ref)
    if not token:
        result["reason"] = "missing_credentials"
    elif not _return_base_ready():
        result["reason"] = "return_url_missing"
    elif environment == "production" and not getattr(settings, "PAYMENTS_LIVE_ENABLED", False):
        result["reason"] = "live_disabled"
    elif destination.credential_fingerprint != _fingerprint(token):
        result["reason"] = "credential_changed"
    elif destination.verified_at is None or destination.verified_seller_id != destination.expected_seller_id:
        result["reason"] = "unverified"
    else:
        result["ready"] = True
        result["reason"] = "ready"
    return result, destination, token


def destination_status(*, actor, venue_id, active_venue_id):
    venue = access_services.selected_venue(
        user=actor, venue_id=venue_id, active_venue_id=active_venue_id,
    )
    return _state_for_venue(venue)[0]


def verify_destination(*, actor, venue_id, active_venue_id, provider=None):
    venue = access_services.selected_venue(
        user=actor, venue_id=venue_id, active_venue_id=active_venue_id,
    )
    state, destination, token = _state_for_venue(venue)
    if destination is None or not token:
        return state
    provider = provider or get_provider()
    try:
        actual_seller_id = provider.get_identity(access_token=token)
    except ProviderError as error:
        raise PaymentError("provider_unavailable", "No pudimos verificar la cuenta de cobro. Reintentá.", status=503) from error
    with transaction.atomic():
        destination = PaymentDestination.objects.select_for_update().get(pk=destination.pk)
        if str(actual_seller_id) != destination.expected_seller_id:
            destination.verified_seller_id = ""
            destination.credential_fingerprint = ""
            destination.verified_at = None
            destination.save(update_fields=["verified_seller_id", "credential_fingerprint", "verified_at", "updated_at"])
            return {"ready": False, "reason": "seller_mismatch", "environment": _environment(),
                    "seller_id": destination.expected_seller_id}
        destination.verified_seller_id = str(actual_seller_id)
        destination.credential_fingerprint = _fingerprint(token)
        destination.verified_at = timezone.now()
        destination.save(update_fields=["verified_seller_id", "credential_fingerprint", "verified_at", "updated_at"])
    return _state_for_venue(venue)[0]


def _authorized_order(*, order_id, access_token):
    try:
        identifier = uuid.UUID(str(order_id))
    except (TypeError, ValueError, AttributeError):
        raise PaymentError("not_found", "El pedido no está disponible.", status=404) from None
    order = Order.objects.select_related("performance__event__venue").filter(pk=identifier).first()
    if (order is None or not isinstance(access_token, str)
            or not secrets.compare_digest(order.access_token, access_token)):
        raise PaymentError("not_found", "El pedido no está disponible.", status=404)
    return order


def _live_paid_hold(order, now):
    if not order.payment_required or order.total_minor <= 0:
        raise PaymentError("payment_not_required", "Este pedido no requiere pago.")
    if order.status != Order.Status.HELD or order.expires_at <= now:
        raise PaymentError("hold_expired", "La reserva venció. Iniciá un pedido nuevo.")


def _claim_attempt(*, order_id, access_token):
    order_ref = _authorized_order(order_id=order_id, access_token=access_token)
    expire_holds_for_performance(performance_id=order_ref.performance_id)
    with transaction.atomic():
        Performance.objects.select_for_update().get(pk=order_ref.performance_id)
        order = Order.objects.select_for_update().select_related("performance__event__venue").get(pk=order_ref.pk)
        if not secrets.compare_digest(order.access_token, access_token):
            raise PaymentError("not_found", "El pedido no está disponible.", status=404)
        now = timezone.now()
        _live_paid_hold(order, now)
        state, destination, token = _state_for_venue(order.performance.event.venue)
        if not state["ready"]:
            raise PaymentError("payment_not_ready", "El cobro para este espacio todavía no está habilitado.")
        attempt = PaymentAttempt.objects.select_for_update().filter(order=order).first()
        if attempt is None:
            from door_access.paper import sales_closed
            if sales_closed(order.performance_id):
                raise PaymentError("sales_closed", "La venta online para esta función cerró.")
        if attempt is not None:
            if attempt.credential_fingerprint != destination.credential_fingerprint:
                raise PaymentError("payment_not_ready", "La cuenta de cobro cambió. Contactá al espacio.")
            if attempt.status == PaymentAttempt.Status.REDIRECT_READY:
                return order, attempt, token, False
            if (attempt.status == PaymentAttempt.Status.CREATING
                    and attempt.started_at > now - timedelta(seconds=30)):
                raise PaymentError("payment_starting", "Estamos preparando el pago. Reintentá en unos segundos.")
            attempt.status = PaymentAttempt.Status.CREATING
            attempt.started_at = now
            attempt.last_error_code = ""
            attempt.save(update_fields=["status", "started_at", "last_error_code", "updated_at"])
        else:
            attempt = PaymentAttempt.objects.create(
                order=order, destination=destination, amount_minor=order.total_minor,
                currency=order.currency, started_at=now,
                credential_fingerprint=destination.credential_fingerprint,
            )
        return order, attempt, token, True


def start_payment(*, order_id, access_token, provider=None):
    order, attempt, token, needs_provider = _claim_attempt(order_id=order_id, access_token=access_token)
    if not needs_provider:
        return {"attempt_id": str(attempt.id), "status": "pending", "redirect_url": attempt.checkout_url}
    provider = provider or get_provider()
    try:
        result = provider.create_checkout_order(
            access_token=token, idempotency_key=attempt.provider_idempotency_key,
            order_id=order.id, amount_minor=attempt.amount_minor,
            buyer_email=order.buyer_email, title=order.performance.event.title,
            return_base_url=settings.PAYMENT_RETURN_BASE_URL,
        )
        if (not isinstance(result, dict) or not isinstance(result.get("provider_order_id"), str)
                or not result["provider_order_id"] or not trusted_checkout_url(result.get("checkout_url"))):
            raise ProviderError("provider_invalid_response")
        if result.get("seller_id") is not None and str(result["seller_id"]) != attempt.destination.expected_seller_id:
            raise ProviderError("provider_seller_mismatch")
    except ProviderError as error:
        with transaction.atomic():
            saved = PaymentAttempt.objects.select_for_update().get(pk=attempt.pk)
            saved.status = PaymentAttempt.Status.PROVIDER_ERROR
            saved.last_error_code = error.code
            saved.save(update_fields=["status", "last_error_code", "updated_at"])
        raise PaymentError("provider_unavailable", "No pudimos iniciar el pago. Reintentá.", status=503) from error
    expired_after_provider = False
    destination_changed = False
    with transaction.atomic():
        Performance.objects.select_for_update().get(pk=order.performance_id)
        order = Order.objects.select_for_update().get(pk=order.pk)
        saved = PaymentAttempt.objects.select_for_update().get(pk=attempt.pk)
        saved.provider_order_id = result["provider_order_id"]
        saved.checkout_url = result["checkout_url"]
        if order.status != Order.Status.HELD or order.expires_at <= timezone.now():
            saved.status = PaymentAttempt.Status.HOLD_EXPIRED
            saved.save(update_fields=["provider_order_id", "checkout_url", "status", "updated_at"])
            expired_after_provider = True
        elif not _state_for_venue(order.performance.event.venue)[0]["ready"]:
            saved.status = PaymentAttempt.Status.PROVIDER_ERROR
            saved.last_error_code = "destination_changed"
            saved.save(update_fields=["provider_order_id", "checkout_url", "status", "last_error_code", "updated_at"])
            destination_changed = True
        else:
            saved.status = PaymentAttempt.Status.REDIRECT_READY
            saved.save(update_fields=["provider_order_id", "checkout_url", "status", "updated_at"])
    if expired_after_provider:
        raise PaymentError("hold_expired", "La reserva venció. Iniciá un pedido nuevo.")
    if destination_changed:
        raise PaymentError("payment_not_ready", "El cobro para este espacio todavía no está habilitado.")
    return {"attempt_id": str(saved.id), "status": "pending", "redirect_url": saved.checkout_url}


def order_status(*, order_id, access_token):
    order = _authorized_order(order_id=order_id, access_token=access_token)
    expire_holds_for_performance(performance_id=order.performance_id)
    order.refresh_from_db()
    attempt = PaymentAttempt.objects.filter(order=order).first()
    payment_state = "not_required" if not order.payment_required else "not_started"
    if attempt is not None:
        if attempt.outcome == PaymentAttempt.Outcome.APPROVED:
            payment_state = "approved"
        elif attempt.outcome == PaymentAttempt.Outcome.FAILED:
            payment_state = "failed"
        elif attempt.outcome == PaymentAttempt.Outcome.PENDING:
            payment_state = "pending"
        else:
            payment_state = {
                PaymentAttempt.Status.CREATING: "creating",
                PaymentAttempt.Status.REDIRECT_READY: "pending",
                PaymentAttempt.Status.PROVIDER_ERROR: "retry",
                PaymentAttempt.Status.HOLD_EXPIRED: "pending",
            }[attempt.status]
    from checkout.issuance import ticket_data
    from checkout.services import order_data
    data = order_data(order)
    data.pop("access_token", None)
    data["venue_id"] = str(order.performance.event.venue_id)
    data["venue_slug"] = order.performance.event.venue.slug
    data["event_id"] = str(order.performance.event_id)
    data["payment"] = {"status": payment_state,
                       "attempt_id": str(attempt.id) if attempt else None}
    if order.status == Order.Status.ISSUED:
        from base64 import b64encode
        from .delivery import _qr_png
        data["tickets"] = [
            {**ticket_data(ticket), "qr_png_data_uri": "data:image/png;base64," + b64encode(_qr_png(ticket.qr_token)).decode("ascii")}
            for ticket in order.tickets.all()
        ]
    else:
        data["tickets"] = []
    return data
