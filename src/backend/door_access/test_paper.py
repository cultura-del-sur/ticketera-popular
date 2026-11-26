import hashlib
import json
import uuid
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from catalog.models import Event, Performance, SalesStage
from checkout import services as checkout_services
from checkout.models import Order, Ticket
from payments.models import PaymentAttempt, PaymentDestination
from pricing import services as pricing_services

from . import admission, paper
from .models import Admission, DoorAssignment, DoorControl, PaperSnapshot


@override_settings(PAYMENT_ENV="test", PAYMENT_RETURN_BASE_URL="http://localhost:3000")
class PaperAdmissionTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.platform = users.objects.create_superuser("paper_platform", "platform@example.com", "safe-pass-123")
        self.manager = users.objects.create_user("paper_manager", "manager@example.com", "safe-pass-123")
        self.worker = users.objects.create_user("paper_worker", "worker@example.com", "safe-pass-123")
        self.outsider = users.objects.create_user("paper_outsider", "outsider@example.com", "safe-pass-123")
        self.venue = Venue.objects.create(name="El Taller")
        access_services.grant_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        now = timezone.now()
        self.event = Event.objects.create(
            venue=self.venue, title="Concierto", description="En vivo", status="public",
            publication_at=now - timedelta(days=1), max_tickets_per_order=4,
        )
        self.performance = Performance.objects.create(
            event=self.event, starts_at=now + timedelta(days=1), capacity=20,
            base_price_minor=10000, status="public", publication_at=now - timedelta(days=1),
        )
        SalesStage.objects.create(performance=self.performance, position=0,
                                  opens_at=now - timedelta(days=1), price_minor=10000, allocation=20)
        DoorAssignment.objects.create(user=self.worker, performance=self.performance,
                                      granted_at=now, granted_by=self.manager)
        token = "paper-test-token"
        self.env = patch.dict("os.environ", {"TICKETERA_PAPER_MP_TOKEN": token})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.destination = PaymentDestination.objects.create(
            venue=self.venue, environment="test", expected_seller_id="seller-1",
            credential_ref="TICKETERA_PAPER_MP_TOKEN", verified_seller_id="seller-1",
            credential_fingerprint=hashlib.sha256(token.encode()).hexdigest(), verified_at=now,
        )
        self.base = f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/performances/{self.performance.id}/paper/"
        self.client.force_login(self.manager)
        session = self.client.session
        session["active_venue_id"] = str(self.venue.id)
        session.save()

    def _post(self, suffix, body):
        return self.client.post(self.base + suffix, data=json.dumps(body), content_type="application/json")

    def _confirm(self):
        return {"performance_id": str(self.performance.id), "confirm": True}

    def _order(self, *, status=Order.Status.HELD, buyer="Javi", quantity=1):
        now = timezone.now()
        return Order.objects.create(
            performance=self.performance, stage_id_snapshot=uuid.uuid4(),
            idempotency_key=uuid.uuid4(), request_fingerprint="x" * 64,
            buyer_name=buyer, buyer_email="javi@example.com", status=status,
            quantity=quantity, currency="ARS", unit_original_price_minor=10000,
            original_price_minor=10000 * quantity, service_fee_minor=0, total_minor=10000 * quantity,
            fee_kind="fixed", fee_value=0, payment_required=True,
            expires_at=now + timedelta(minutes=15),
            issued_at=now if status == Order.Status.ISSUED else None,
        )

    def test_close_blocks_new_quote_reservation_and_first_payment_attempt(self):
        quote = pricing_services.quote(performance_id=self.performance.id, quantity=1)
        held = self._order(buyer="Pendiente")
        preview = self.client.get(self.base + "closure/")
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview.json()["event_title"], "Concierto")
        self.assertEqual(self._post("closure/", {"confirm": True}).json()["code"], "confirmation_required")
        closed = self._post("closure/", self._confirm())
        self.assertEqual(closed.status_code, 200)
        self.assertEqual(closed.json()["mode"], "digital")
        self.assertEqual(self._post("closure/", self._confirm()).status_code, 200)
        control = DoorControl.objects.get(performance=self.performance)
        self.assertIsNotNone(control.online_sales_closed_at)
        self.assertIsNone(control.locked_at)
        from catalog.public import offer_availability
        self.assertEqual(offer_availability(performance=self.performance)["state"], "closed")
        held.refresh_from_db()
        self.assertEqual(held.status, Order.Status.HELD)
        with self.assertRaises(pricing_services.QuoteError) as quoted:
            pricing_services.quote(performance_id=self.performance.id, quantity=1)
        self.assertEqual(quoted.exception.code, "sales_closed")
        with self.assertRaises(checkout_services.OrderError) as reserved:
            checkout_services.reserve_order(performance_id=self.performance.id, data={
                "quote_token": quote["quote_token"], "buyer_name": "Nueva",
                "buyer_email": "new@example.com", "idempotency_key": str(uuid.uuid4()),
            })
        self.assertEqual(reserved.exception.code, "sales_closed")
        from payments.services import PaymentError, start_payment
        with self.assertRaises(PaymentError) as payment:
            start_payment(order_id=held.id, access_token=held.access_token)
        self.assertEqual(payment.exception.code, "sales_closed")
        self.assertFalse(PaymentAttempt.objects.exists())

    def test_existing_attempt_survives_closure_and_snapshot_is_immutable(self):
        issued = self._order(status=Order.Status.ISSUED, buyer="Ana", quantity=2)
        Ticket.objects.create(order=issued, position=0, human_code="ANA23456", qr_token="qr-ana-1", issued_at=timezone.now())
        Ticket.objects.create(order=issued, position=1, human_code="ANA23457", qr_token="qr-ana-2", issued_at=timezone.now())
        pending = self._order(buyer="Pablo")
        attempt = PaymentAttempt.objects.create(
            order=pending, destination=self.destination, amount_minor=pending.total_minor,
            credential_fingerprint=self.destination.credential_fingerprint,
            started_at=timezone.now(), status=PaymentAttempt.Status.REDIRECT_READY,
            checkout_url="https://www.mercadopago.com.ar/checkout/v1/redirect",
            outcome=PaymentAttempt.Outcome.PENDING,
        )
        preview = self.client.get(self.base + "closure/").json()
        self.assertEqual([row["order_id"] for row in preview["pending_attempts"]], [str(pending.id)])
        self.assertEqual(self._post("closure/", self._confirm()).status_code, 200)
        attempt.refresh_from_db()
        self.assertEqual(attempt.outcome, PaymentAttempt.Outcome.PENDING)
        from payments.services import start_payment
        self.assertEqual(start_payment(order_id=pending.id, access_token=pending.access_token)["redirect_url"],
                         attempt.checkout_url)
        first = self._post("snapshot/", self._confirm())
        self.assertEqual(first.status_code, 200)
        document = first.json()
        self.assertEqual(document["snapshot_status"], "paper_locked")
        self.assertEqual(len(document["confirmed_tickets"]), 2)
        self.assertEqual(len(document["pending_attempts"]), 1)
        self.assertEqual({row["buyer_name"] for row in document["confirmed_tickets"]}, {"Ana"})
        self.assertEqual(document["pending_attempts"][0]["buyer_name"], "Pablo")
        self.assertNotIn("@", json.dumps(document))
        self.assertEqual(self.client.get(self.base + "snapshot/").json(), document)
        self.assertEqual(PaperSnapshot.objects.count(), 1)
        control = DoorControl.objects.get(performance=self.performance)
        self.assertIsNotNone(control.locked_at)
        self.assertEqual(control.mode, DoorControl.Mode.PAPER)
        with self.assertRaises(admission.AdmissionError) as denied:
            admission.admit_ticket(actor=self.worker, performance_id=self.performance.id, code="ANA23456")
        self.assertEqual(denied.exception.code, "paper_mode")
        self.assertFalse(Admission.objects.exists())
        pending.status = Order.Status.ISSUED
        pending.save(update_fields=["status"])
        self.assertEqual(self._post("snapshot/", self._confirm()).json(), document)

    def test_digital_lock_and_scope_deny_paper_transition(self):
        issued = self._order(status=Order.Status.ISSUED)
        ticket = Ticket.objects.create(order=issued, position=0, human_code="DIG23456", qr_token="qr-digital", issued_at=timezone.now())
        self.assertEqual(admission.admit_ticket(actor=self.worker, performance_id=self.performance.id,
                                                code=ticket.human_code)["result"], "admitted")
        denied = self._post("closure/", self._confirm())
        self.assertEqual(denied.status_code, 409)
        self.assertEqual(denied.json()["code"], "digital_mode_locked")
        self.assertEqual(DoorControl.objects.get(performance=self.performance).mode, "digital")
        self.assertFalse(PaperSnapshot.objects.exists())
        self.assertEqual(Admission.objects.count(), 1)
        self.client.force_login(self.outsider)
        self.assertEqual(self.client.get(self.base + "closure/").status_code, 403)
        self.assertEqual(self._post("closure/", self._confirm()).status_code, 403)

    def test_digital_admission_between_closure_and_print_blocks_paper(self):
        issued = self._order(status=Order.Status.ISSUED)
        Ticket.objects.create(order=issued, position=0, human_code="MID23456",
                              qr_token="qr-between", issued_at=timezone.now())
        self.assertEqual(self._post("closure/", self._confirm()).status_code, 200)
        self.assertIsNone(DoorControl.objects.get(performance=self.performance).locked_at)
        self.assertEqual(admission.admit_ticket(actor=self.worker, performance_id=self.performance.id,
                                                code="MID23456")["result"], "admitted")
        denied = self._post("snapshot/", self._confirm())
        self.assertEqual(denied.status_code, 409)
        self.assertEqual(denied.json()["code"], "digital_mode_locked")
        self.assertFalse(PaperSnapshot.objects.exists())
