import json

from django.test import TestCase
from django.utils import timezone

from checkout.models import Order

from .admission import admit_ticket
from .models import DoorAssignment, DoorControl
from .test_admission import AdmissionTests, issued_order


class DoorSearchTests(TestCase):
    """Use the admission fixture while testing the separate scoped lookup."""

    setUp = AdmissionTests.setUp

    def test_name_code_and_current_admission_status(self):
        url = f"/api/v1/door/performances/{self.performance.id}/tickets/"
        by_name = self.client.get(url, {"q": "jav"})
        self.assertEqual(by_name.status_code, 200)
        self.assertEqual(by_name["Cache-Control"], "no-store")
        self.assertEqual(len(by_name.json()), 1)
        item = by_name.json()[0]
        self.assertEqual(item["status"], "unused")
        self.assertEqual(item["performance_id"], str(self.performance.id))
        self.assertNotIn("javi@example.com", json.dumps(item))
        self.assertNotIn(self.ticket.qr_token, json.dumps(item))
        self.assertEqual(self.client.get(url, {"q": "abc2"}).json()[0]["ticket_id"], str(self.ticket.id))

        result = admit_ticket(actor=self.worker, performance_id=self.performance.id, code=self.ticket.human_code)
        self.assertEqual(result["result"], "admitted")
        admitted = self.client.get(url, {"q": "Javi"}).json()[0]
        self.assertEqual(admitted["status"], "admitted")
        self.assertEqual(admitted["admitted_at"], result["admitted_at"])

    def test_other_performance_and_revoked_scope_are_not_searchable(self):
        issued_order(self.other, buyer_name="Secreto", human_code="XYZ23456", qr_token="other-qr")
        url = f"/api/v1/door/performances/{self.performance.id}/tickets/"
        self.assertEqual(self.client.get(url, {"q": "Secreto"}).json(), [])
        other_url = f"/api/v1/door/performances/{self.other.id}/tickets/"
        self.assertEqual(self.client.get(other_url, {"q": "Secreto"}).status_code, 403)
        assignment = DoorAssignment.objects.get(user=self.worker)
        assignment.revoked_at = timezone.now()
        assignment.revoked_by = self.manager
        assignment.save(update_fields=["revoked_at", "revoked_by"])
        self.assertEqual(self.client.get(url, {"q": "Javi"}).status_code, 403)

    def test_empty_invalid_pending_and_paper_states(self):
        url = f"/api/v1/door/performances/{self.performance.id}/tickets/"
        self.assertEqual(self.client.get(url, {"q": "zz"}).json(), [])
        self.assertEqual(self.client.get(url, {"q": "a"}).json()["code"], "invalid_query")
        self.order.status = Order.Status.HELD
        self.order.save(update_fields=["status"])
        self.assertEqual(self.client.get(url, {"q": "Javi"}).json()[0]["status"], "pending_payment")
        DoorControl.objects.create(performance=self.performance, mode=DoorControl.Mode.PAPER)
        self.assertEqual(self.client.get(url, {"q": "Javi"}).json()["code"], "paper_mode")
