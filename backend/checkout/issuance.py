"""Single ticket-issuance boundary shared by invitations and paid fulfillment."""

import secrets
import uuid

from django.db import IntegrityError, transaction
from django.utils import timezone

from catalog.models import Performance
from coupons.models import Coupon

from .models import Order, Ticket
from .services import OrderError, expire_holds_for_performance


HUMAN_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
IDENTIFIER_ATTEMPTS = 10


def _new_human_code():
    return "".join(secrets.choice(HUMAN_ALPHABET) for _ in range(8))


def _new_qr_token():
    return secrets.token_urlsafe(32)


def ticket_data(ticket):
    return {
        "id": str(ticket.id), "human_code": ticket.human_code,
        "qr_token": ticket.qr_token, "status": ticket.status,
        "issued_at": ticket.issued_at.isoformat(),
    }


def _create_ticket(*, order, position, now):
    for _ in range(IDENTIFIER_ATTEMPTS):
        try:
            # A savepoint keeps the outer issuance transaction usable after a
            # uniqueness collision on either identifier.
            with transaction.atomic():
                return Ticket.objects.create(
                    order=order, position=position, human_code=_new_human_code(),
                    qr_token=_new_qr_token(), issued_at=now,
                )
        except IntegrityError:
            continue
    raise RuntimeError("No se pudo generar un identificador único de entrada.")


def issue_tickets_locked(*, order, now, late_reacquired=False):
    """Issue under a locked performance/order transaction, once per order.

    Paid reconciliation must establish authoritative approval before calling
    this internal command. Public callers use ``confirm_invitation`` only.
    """
    if order.status == Order.Status.ISSUED:
        tickets = list(order.tickets.order_by("position"))
        if len(tickets) != order.quantity:
            raise RuntimeError("El pedido emitido tiene una cantidad de entradas inconsistente.")
        return tickets
    if order.status != Order.Status.HELD or (order.expires_at <= now and not late_reacquired):
        raise OrderError("expired_order", "La reserva venció. Iniciá un pedido nuevo.", status=409)
    if late_reacquired and order.late_reacquired_at is None:
        raise RuntimeError("La emisión tardía requiere cupo recuperado en esta transacción.")

    coupon = None
    if order.coupon_id:
        coupon = Coupon.objects.select_for_update().get(pk=order.coupon_id)
        if coupon.reserved_uses < order.quantity:
            raise RuntimeError("La reserva de cupón tiene un contador inconsistente.")

    tickets = [_create_ticket(order=order, position=position, now=now)
               for position in range(order.quantity)]
    if coupon is not None:
        coupon.reserved_uses -= order.quantity
        coupon.redeemed_uses += order.quantity
        coupon.save(update_fields=["reserved_uses", "redeemed_uses", "updated_at"])
    order.status = Order.Status.ISSUED
    order.issued_at = now
    order.save(update_fields=["status", "issued_at"])
    from payments.outbox import enqueue_issued_order
    enqueue_issued_order(order)
    return tickets


def _invitation_order(order):
    return (
        order.coupon_id is not None and order.coupon_kind == Coupon.Kind.PERCENT
        and order.coupon_value == 10000 and not order.payment_required
        and order.total_minor == 0 and order.service_fee_minor == 0
        and order.discount_minor == order.original_price_minor
    )


def confirm_invitation(*, order_id, access_token):
    try:
        identifier = uuid.UUID(str(order_id))
    except (TypeError, ValueError, AttributeError):
        raise OrderError("not_found", "El pedido no está disponible.", status=404) from None
    order_ref = Order.objects.filter(pk=identifier).values("performance_id", "access_token").first()
    if (order_ref is None or not isinstance(access_token, str)
            or not secrets.compare_digest(order_ref["access_token"], access_token)):
        raise OrderError("not_found", "El pedido no está disponible.", status=404)

    # Expiry commits independently, even when this confirmation is rejected.
    expire_holds_for_performance(performance_id=order_ref["performance_id"])
    with transaction.atomic():
        Performance.objects.select_for_update().get(pk=order_ref["performance_id"])
        order = Order.objects.select_for_update().get(pk=identifier)
        if not secrets.compare_digest(order.access_token, access_token):
            raise OrderError("not_found", "El pedido no está disponible.", status=404)
        if not _invitation_order(order):
            raise OrderError("payment_required", "Este pedido no es una invitación gratuita.", status=409)
        tickets = issue_tickets_locked(order=order, now=timezone.now())
        return order, tickets
