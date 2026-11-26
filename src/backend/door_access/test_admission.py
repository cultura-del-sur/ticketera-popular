import json
import uuid
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from access.models import Venue
from catalog.models import Event, Performance
from checkout.models import Order, Ticket

from .admission import admit_ticket
from .models import Admission, DoorAssignment, DoorControl


def issued_order(performance, *, buyer_name="Javi", status=Order.Status.ISSUED,
                 human_code="ABC23456", qr_token="opaque-Qr-Token-123"):
    now = timezone.now()
    order = Order.objects.create(
        performance=performance, stage_id_snapshot=uuid.uuid4(),
        idempotency_key=uuid.uuid4(), request_fingerprint="x" * 64,
        buyer_name=buyer_name, buyer_email="javi@example.com", status=status,
        quantity=2, currency="ARS", unit_original_price_minor=10000,
        original_price_minor=20000, service_fee_minor=0, total_minor=20000,
        fee_kind="fixed", fee_value=0, payment_required=True,
        expires_at=now + timedelta(minutes=15), issued_at=now if status == Order.Status.ISSUED else None,
    )
    ticket = Ticket.objects.create(
        order=order, position=0, human_code=human_code, qr_token=qr_token,
        issued_at=now,
    )
    return order, ticket


class AdmissionTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.manager = users.objects.create_user("admit_manager", "manager@example.com", "safe-pass-123")
        self.worker = users.objects.create_user("admit_worker", "worker@example.com", "safe-pass-123")
        self.outsider = users.objects.create_user("admit_outsider", "outsider@example.com", "safe-pass-123")
        venue = Venue.objects.create(name="El Taller")
        event = Event.objects.create(venue=venue, title="Concierto", description="En vivo")
        self.performance = Performance.objects.create(
            event=event, starts_at=timezone.now() + timedelta(days=1), capacity=20,
            base_price_minor=10000,
        )
        self.other = Performance.objects.create(
            event=event, starts_at=timezone.now() + timedelta(days=2), capacity=20,
            base_price_minor=10000,
        )
        DoorAssignment.objects.create(
            user=self.worker, performance=self.performance,
            granted_by=self.manager, granted_at=timezone.now(),
        )
        self.order, self.ticket = issued_order(self.performance)
        self.url = f"/api/v1/door/performances/{self.performance.id}/admissions/"
        self.client.force_login(self.worker)

    def admit(self, code):
        return self.client.post(self.url, data=json.dumps({"code": code}), content_type="application/json")

    def test_human_code_admits_once_and_locks_digital_mode(self):
        first = self.admit(self.ticket.human_code.lower())
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["result"], "admitted")
        self.assertEqual(first.json()["performance_id"], str(self.performance.id))
        self.assertNotIn("buyer_name", first.json())
        self.assertEqual(first["Cache-Control"], "no-store")
        control = DoorControl.objects.get(performance=self.performance)
        self.assertEqual(control.mode, DoorControl.Mode.DIGITAL)
        self.assertIsNotNone(control.locked_at)

        duplicate = self.admit(self.ticket.qr_token)
        self.assertEqual(duplicate.json()["result"], "already_admitted")
        self.assertEqual(duplicate.json()["admitted_at"], first.json()["admitted_at"])
        self.assertEqual(duplicate.json()["buyer_name"], "Javi")
        self.assertEqual(duplicate.json()["order_ticket_count"], 2)
        self.assertEqual(Admission.objects.filter(ticket=self.ticket).count(), 1)

    def test_invalid_wrong_pending_and_paper_never_admit(self):
        for code, expected in (("", "invalid_code"), ("nonexistent", "unknown_ticket")):
            result = self.admit(code)
            self.assertEqual(result.json()["code"], expected)
            self.assertNotIn("buyer_name", result.json())

        _, other_ticket = issued_order(self.other, buyer_name="Otra persona",
                                       human_code="XYZ23456", qr_token="another-opaque-qr")
        result = self.admit(other_ticket.human_code)
        self.assertEqual(result.json()["code"], "wrong_performance")
        self.assertNotIn("Otra persona", str(result.json()))

        self.order.status = Order.Status.HELD
        self.order.save(update_fields=["status"])
        result = self.admit(self.ticket.human_code)
        self.assertEqual(result.json()["code"], "pending_payment")
        self.assertFalse(Admission.objects.exists())
        self.order.status = Order.Status.ISSUED
        self.order.save(update_fields=["status"])

        DoorControl.objects.create(performance=self.performance, mode=DoorControl.Mode.PAPER)
        result = self.admit(self.ticket.human_code)
        self.assertEqual(result.json()["code"], "paper_mode")
        self.assertFalse(Admission.objects.exists())

    def test_scope_and_revocation_denied_before_ticket_lookup(self):
        self.client.force_login(self.outsider)
        denied = self.admit(self.ticket.human_code)
        self.assertEqual(denied.status_code, 403)
        self.assertNotIn("Javi", str(denied.json()))
        self.client.force_login(self.worker)
        assignment = DoorAssignment.objects.get(user=self.worker)
        assignment.revoked_at = timezone.now()
        assignment.revoked_by = self.manager
        assignment.save(update_fields=["revoked_at", "revoked_by"])
        denied = self.admit(self.ticket.human_code)
        self.assertEqual(denied.status_code, 403)
        self.assertEqual(Admission.objects.count(), 0)

    def test_invalid_ticket_status_is_rejected(self):
        Ticket.objects.filter(pk=self.ticket.pk).update(status="void")
        result = self.admit(self.ticket.human_code)
        self.assertEqual(result.json()["code"], "invalid_ticket")
        self.assertFalse(Admission.objects.exists())
