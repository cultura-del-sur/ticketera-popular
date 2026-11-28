"""Durable buyer confirmation delivery from issued-order outbox rows."""

import io
import json
import logging
import uuid
from datetime import timedelta
from email.mime.image import MIMEImage

import segno
from pricing.money import money_string
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.mail import EmailMultiAlternatives
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.html import escape

from access import services as access_services
from checkout.models import Order, Ticket

from .models import NotificationOutbox
from .services import PaymentError


MAX_ATTEMPTS = 5
CLAIM_TIMEOUT = timedelta(minutes=15)
logger = logging.getLogger("ticketera.mail")


def mail_ready():
    if not getattr(settings, "TICKETERA_MAIL_ENABLED", False):
        return False
    if not getattr(settings, "EMAIL_HOST", "") or not getattr(settings, "DEFAULT_FROM_EMAIL", ""):
        return False
    try:
        validate_email(settings.DEFAULT_FROM_EMAIL)
    except ValidationError:
        return False
    return True


def _money(amount):
    major, cents = money_string(amount).split(".")
    return f"ARS {int(major):,}".replace(",", ".") + f",{cents}"


def _qr_png(token):
    buffer = io.BytesIO()
    segno.make_qr(token, error="M").save(buffer, kind="png", scale=6, border=4)
    return buffer.getvalue()


def buyer_message(item):
    order = Order.objects.select_related("performance__event").get(pk=item.order_id)
    tickets = list(Ticket.objects.filter(order=order).order_by("position"))
    if (item.kind != NotificationOutbox.Kind.BUYER_CONFIRMATION
            or order.status != Order.Status.ISSUED or len(tickets) != order.quantity
            or any(ticket.status != Ticket.Status.VALID for ticket in tickets)):
        raise ValueError("issued_ticket_mismatch")
    event_name = order.performance.event.title
    subject_name = " ".join(event_name.split())
    breakdown = [
        ("Precio original", order.original_price),
        ("Descuento", order.discount),
        ("Cargo de servicio", order.service_fee),
        ("Total", order.total),
    ]
    text_lines = [f"Tus entradas para {event_name}", f"Pedido {order.id}", "",
                  "Presentá el QR adjunto o el código de cada entrada:"]
    html_lines = [f"<h1>Tus entradas para {escape(event_name)}</h1>",
                  f"<p>Pedido {order.id}</p>", "<p>Presentá el QR o el código de cada entrada.</p>"]
    message = EmailMultiAlternatives(
        subject=f"Tus entradas · {subject_name}",
        body="", from_email=settings.DEFAULT_FROM_EMAIL, to=[item.recipient],
        headers={"X-Ticketera-Outbox-ID": str(item.id)},
    )
    for ticket in tickets:
        cid = f"ticket-{ticket.id}"
        text_lines.append(f"Entrada {ticket.position + 1}: {ticket.human_code} (QR adjunto)")
        html_lines.append(
            f'<p>Entrada {ticket.position + 1}: <strong>{escape(ticket.human_code)}</strong><br>'
            f'<img src="cid:{cid}" alt="QR de entrada {ticket.position + 1}"></p>'
        )
        image = MIMEImage(_qr_png(ticket.qr_token), _subtype="png")
        image.add_header("Content-ID", f"<{cid}>")
        image.add_header("Content-Disposition", "inline", filename=f"entrada-{ticket.position + 1}.png")
        message.attach(image)
    text_lines.extend(["", "Desglose de tu compra:"])
    html_lines.append("<h2>Desglose de tu compra</h2><ul>")
    for label, amount in breakdown:
        text_lines.append(f"{label}: {_money(amount)}")
        html_lines.append(f"<li>{label}: {_money(amount)}</li>")
    html_lines.append("</ul><p>Conservá este mensaje para el ingreso.</p>")
    text_lines.append("Conservá este mensaje para el ingreso.")
    message.body = "\n".join(text_lines)
    message.attach_alternative("\n".join(html_lines), "text/html")
    return message


def claim_next(*, now=None):
    now = now or timezone.now()
    stale = now - CLAIM_TIMEOUT
    with transaction.atomic():
        item = NotificationOutbox.objects.select_for_update(skip_locked=True).filter(
            kind=NotificationOutbox.Kind.BUYER_CONFIRMATION,
        ).filter(
            Q(state=NotificationOutbox.State.PENDING)
            | Q(state=NotificationOutbox.State.FAILED, next_attempt_at__lte=now)
            | Q(state=NotificationOutbox.State.SENDING, claimed_at__lte=stale),
        ).order_by("created_at", "id").first()
        if item is None:
            return None
        item.state = NotificationOutbox.State.SENDING
        item.attempts += 1
        item.claimed_at = now
        item.next_attempt_at = None
        item.claim_token = uuid.uuid4()
        item.last_error_class = ""
        item.save(update_fields=["state", "attempts", "claimed_at", "next_attempt_at", "claim_token", "last_error_class"])
        return item.id, item.claim_token


def _finish_claim(*, item_id, claim_token, error_class=None):
    with transaction.atomic():
        item = NotificationOutbox.objects.select_for_update().get(pk=item_id)
        if item.state != NotificationOutbox.State.SENDING or item.claim_token != claim_token:
            return
        if error_class is None:
            item.state = NotificationOutbox.State.SENT
            item.sent_at = timezone.now()
            item.next_attempt_at = None
            item.last_error_class = ""
        else:
            item.state = NotificationOutbox.State.FAILED
            item.last_error_class = error_class[:80]
            item.next_attempt_at = (
                timezone.now() + timedelta(seconds=min(3600, 60 * 2 ** (item.attempts - 1)))
                if item.attempts < MAX_ATTEMPTS else None
            )
        item.claim_token = None
        item.save(update_fields=["state", "sent_at", "next_attempt_at", "last_error_class", "claim_token"])


def deliver_once():
    if not mail_ready():
        return False
    claim = claim_next()
    if claim is None:
        return False
    item_id, token = claim
    try:
        item = NotificationOutbox.objects.get(pk=item_id)
        if buyer_message(item).send(fail_silently=False) != 1:
            raise RuntimeError("email_not_accepted")
    except Exception as error:
        _finish_claim(item_id=item_id, claim_token=token, error_class=type(error).__name__)
    else:
        _finish_claim(item_id=item_id, claim_token=token)
    item.refresh_from_db()
    logger.info(json.dumps({
        "event": "notification_delivery", "outbox_id": str(item.id),
        "order_id": str(item.order_id), "state": item.state,
        "attempts": item.attempts,
        "next_attempt_at": item.next_attempt_at.isoformat() if item.next_attempt_at else None,
        "error_class": item.last_error_class or None,
    }, separators=(",", ":")))
    return True


def _admin_order(*, actor, venue_id, active_venue_id, order_id):
    venue = access_services.selected_venue(user=actor, venue_id=venue_id,
                                           active_venue_id=active_venue_id)
    try:
        identifier = uuid.UUID(str(order_id))
    except (TypeError, ValueError, AttributeError):
        raise PaymentError("not_found", "El pedido no está disponible.", status=404) from None
    order = Order.objects.filter(pk=identifier, performance__event__venue=venue).first()
    if order is None:
        raise PaymentError("not_found", "El pedido no está disponible.", status=404)
    return order


def _item_data(item):
    return {"id": str(item.id), "kind": item.kind, "recipient": item.recipient,
            "state": item.state, "attempts": item.attempts,
            "next_attempt_at": item.next_attempt_at.isoformat() if item.next_attempt_at else None,
            "sent_at": item.sent_at.isoformat() if item.sent_at else None,
            "last_error_class": item.last_error_class or None}


def delivery_status(*, actor, venue_id, active_venue_id, order_id):
    order = _admin_order(actor=actor, venue_id=venue_id, active_venue_id=active_venue_id,
                         order_id=order_id)
    return {"order_id": str(order.id), "buyer_email": order.buyer_email,
            "order_status": order.status,
            "tickets": [{"id": str(ticket.id), "human_code": ticket.human_code,
                         "status": ticket.status} for ticket in order.tickets.all()]
            if order.status == Order.Status.ISSUED else [],
            "notifications": [_item_data(item) for item in order.notification_outbox.order_by("created_at", "id")]}


def retry_delivery(*, actor, venue_id, active_venue_id, order_id, item_id):
    order = _admin_order(actor=actor, venue_id=venue_id, active_venue_id=active_venue_id,
                         order_id=order_id)
    try:
        identifier = uuid.UUID(str(item_id))
    except (TypeError, ValueError, AttributeError):
        raise PaymentError("not_found", "El aviso no está disponible.", status=404) from None
    with transaction.atomic():
        item = NotificationOutbox.objects.select_for_update().filter(pk=identifier, order=order).first()
        if item is None:
            raise PaymentError("not_found", "El aviso no está disponible.", status=404)
        if item.kind != NotificationOutbox.Kind.BUYER_CONFIRMATION:
            raise PaymentError("policy_pending", "Este aviso espera una política de destinatarios.")
        if item.state == NotificationOutbox.State.FAILED:
            item.state = NotificationOutbox.State.PENDING
            item.next_attempt_at = None
            item.last_error_class = ""
            item.save(update_fields=["state", "next_attempt_at", "last_error_class"])
        return _item_data(item)
