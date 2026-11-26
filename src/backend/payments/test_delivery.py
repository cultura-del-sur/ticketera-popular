"""Outbox delivery and authorized recovery contract."""

import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from django.core import mail
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import close_old_connections, connection
from django.test import TestCase, TransactionTestCase, override_settings

from checkout.issuance import confirm_invitation
from checkout.models import Order, Ticket
from checkout.services import reserve_order
from coupons.models import Coupon
from pricing.services import quote

from . import delivery
from .models import NotificationOutbox
from . import tests as payment_tests


MAIL = {
    "TICKETERA_MAIL_ENABLED": True,
    "EMAIL_HOST": "mail.test.local",
    "DEFAULT_FROM_EMAIL": "entradas@example.com",
    "EMAIL_BACKEND": "django.core.mail.backends.locmem.EmailBackend",
}


def issued_invitation(fixture):
    coupon = Coupon.objects.create(event=fixture.event, code="ENTRADAS", kind="percent",
                                   value=10000, max_ticket_uses=2)
    token = quote(performance_id=fixture.performance.id, quantity=2,
                  coupon_code=coupon.code)["quote_token"]
    order = reserve_order(performance_id=fixture.performance.id, data={
        "quote_token": token, "buyer_name": "Javi", "buyer_email": "javi@example.com",
        "idempotency_key": str(uuid.uuid4()),
    })
    confirm_invitation(order_id=order.id, access_token=order.access_token)
    return order


class DeliveryTests(TestCase):
    setUp = payment_tests.PaymentStartTests.setUp
    login = payment_tests.PaymentStartTests.login

    def test_disabled_transport_keeps_outbox_pending(self):
        order = issued_invitation(self)
        with override_settings(TICKETERA_MAIL_ENABLED=False):
            self.assertFalse(delivery.deliver_once())
            with self.assertRaises(CommandError):
                call_command("deliver_notifications", once=True)
        self.assertEqual(NotificationOutbox.objects.get(order=order, kind="buyer_confirmation").state, "pending")

    @override_settings(**MAIL)
    def test_email_contains_each_qr_code_and_locked_price_breakdown(self):
        order = issued_invitation(self)
        call_command("deliver_notifications", once=True, verbosity=0)
        self.assertFalse(delivery.deliver_once())
        self.assertEqual(len(mail.outbox), 1, NotificationOutbox.objects.get(order=order, kind="buyer_confirmation").last_error_class)
        message = mail.outbox[0]
        self.assertEqual(message.to, ["javi@example.com"])
        tickets = list(Ticket.objects.filter(order=order).order_by("position"))
        self.assertEqual(len(message.attachments), len(tickets))
        html = message.alternatives[0].content
        for ticket, attachment in zip(tickets, message.attachments, strict=True):
            self.assertIn(ticket.human_code, message.body)
            self.assertIn(ticket.human_code, html)
            self.assertIn(f"cid:ticket-{ticket.id}", html)
            self.assertEqual(attachment.get_payload(decode=True), delivery._qr_png(ticket.qr_token))
            self.assertTrue(attachment.get_payload(decode=True).startswith(b"\x89PNG"))
        for label, amount in (("Precio original", order.original_price_minor),
                              ("Descuento", order.discount_minor),
                              ("Cargo de servicio", order.service_fee_minor),
                              ("Total", order.total_minor)):
            self.assertIn(f"{label}: {delivery._money(amount)}", message.body)
        buyer = NotificationOutbox.objects.get(order=order, kind="buyer_confirmation")
        self.assertEqual(buyer.state, "sent")
        self.assertEqual(buyer.attempts, 1)
        self.assertIsNotNone(buyer.sent_at)
        self.assertFalse(NotificationOutbox.objects.filter(order=order).exclude(kind="buyer_confirmation").exclude(state="held_for_policy").exists())

    @override_settings(**MAIL)
    def test_failure_retry_reuses_existing_tickets_and_outbox(self):
        order = issued_invitation(self)
        ticket_ids = list(Ticket.objects.filter(order=order).values_list("id", flat=True))
        with self.assertLogs("ticketera.mail", level="INFO") as recorded, patch(
            "payments.delivery.EmailMultiAlternatives.send", side_effect=OSError("secret smtp string"),
        ):
            self.assertTrue(delivery.deliver_once())
        self.assertNotIn("secret smtp string", " ".join(recorded.output))
        self.assertNotIn(order.buyer_email, " ".join(recorded.output))
        self.assertIn(str(order.id), " ".join(recorded.output))
        buyer = NotificationOutbox.objects.get(order=order, kind="buyer_confirmation")
        self.assertEqual(buyer.state, "failed")
        self.assertEqual(buyer.last_error_class, "OSError")
        self.assertIsNotNone(buyer.next_attempt_at)
        self.assertIsNone(delivery.claim_next())
        self.assertNotIn("secret smtp", buyer.last_error_class)
        self.login(self.manager, self.venue)
        path = f"/api/v1/venues/{self.venue.id}/orders/{order.id}/delivery/{buyer.id}/retry/"
        retried = self.client.post(path, data=json.dumps({}), content_type="application/json")
        self.assertEqual(retried.status_code, 200)
        self.assertEqual(retried.json()["state"], "pending")
        self.assertTrue(delivery.deliver_once())
        self.assertEqual(len(mail.outbox), 1, NotificationOutbox.objects.get(order=order, kind="buyer_confirmation").last_error_class)
        self.assertEqual(list(Ticket.objects.filter(order=order).values_list("id", flat=True)), ticket_ids)
        self.assertEqual(NotificationOutbox.objects.filter(order=order, kind="buyer_confirmation").count(), 1)
        buyer.refresh_from_db()
        self.assertEqual(buyer.attempts, 2)
        self.assertEqual(buyer.state, "sent")

    def test_staff_scoping_and_buyer_recovery(self):
        order = issued_invitation(self)
        path = f"/api/v1/venues/{self.venue.id}/orders/{order.id}/delivery/"
        self.login(self.other, self.other_venue)
        self.assertEqual(self.client.get(path).status_code, 403)
        self.login(self.manager, self.venue)
        result = self.client.get(path)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(len(result.json()["tickets"]), 2)
        self.assertNotIn("qr_token", str(result.json()))
        artist = NotificationOutbox.objects.get(order=order, kind="venue_sale")
        denied = self.client.post(f"{path}{artist.id}/retry/")
        self.assertEqual(denied.status_code, 409)
        self.assertEqual(denied.json()["code"], "policy_pending")
        buyer_path = f"/api/v1/public/orders/{order.id}/"
        self.assertEqual(self.client.get(buyer_path).status_code, 404)
        response = self.client.get(buyer_path, HTTP_AUTHORIZATION=f"Bearer {order.access_token}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["tickets"]), 2)
        self.assertTrue(all(item["qr_png_data_uri"].startswith("data:image/png;base64,") for item in response.json()["tickets"]))


class ConcurrentClaimTests(TransactionTestCase):
    setUp = payment_tests.PaymentStartTests.setUp

    def test_two_workers_claim_one_buyer_notification(self):
        if connection.vendor != "postgresql":
            self.skipTest("SKIP LOCKED requires PostgreSQL")
        order = issued_invitation(self)
        barrier = Barrier(2)

        def claim():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                return delivery.claim_next()
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(claim) for _ in range(2)]
            claims = [future.result(timeout=15) for future in futures]
        self.assertEqual(sum(value is not None for value in claims), 1)
        buyer = NotificationOutbox.objects.get(order=order, kind="buyer_confirmation")
        self.assertEqual(buyer.state, "sending")
        self.assertEqual(buyer.attempts, 1)
