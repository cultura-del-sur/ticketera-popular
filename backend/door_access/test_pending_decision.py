import json
import uuid
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from checkout.models import Order, Ticket
from payments.models import PaymentAttempt
from payments.services import PaymentError

from . import pending_decision
from .models import PendingBuyerDecision, PendingBuyerDoorAdmission, PaperSnapshot


class PendingBuyerDecisionTests(TestCase):
    def setUp(self):
        from .test_paper import PaperAdmissionTests
        PaperAdmissionTests.setUp(self)
        self.pending = self._order(buyer="Pablo", quantity=2)
        self.attempt = PaymentAttempt.objects.create(
            order=self.pending, destination=self.destination, amount_minor=self.pending.total_minor,
            credential_fingerprint=self.destination.credential_fingerprint,
            started_at=timezone.now(), status=PaymentAttempt.Status.REDIRECT_READY,
            provider_order_id="mp-pending-decision", outcome=PaymentAttempt.Outcome.PENDING,
            provider_status="processing", checked_at=timezone.now(),
        )
        self.assertEqual(self._post("closure/", self._confirm()).status_code, 200)
        self.assertEqual(self._post("snapshot/", self._confirm()).status_code, 200)
        self.case_url = self.base + f"pending/{self.pending.id}/"

    def _post(self, suffix, body):
        from .test_paper import PaperAdmissionTests
        return PaperAdmissionTests._post(self, suffix, body)

    def _confirm(self):
        from .test_paper import PaperAdmissionTests
        return PaperAdmissionTests._confirm(self)

    def _order(self, **kwargs):
        from .test_paper import PaperAdmissionTests
        return PaperAdmissionTests._order(self, **kwargs)

    def post_case(self, body, *, url=None):
        return self.client.post(url or self.case_url, data=json.dumps(body), content_type="application/json")

    def decision(self, *, key=None, choice="admit", quantity=1, context="Pago pendiente; se autorizó ingreso en puerta"):
        return {"idempotency_key": str(key or uuid.uuid4()), "choice": choice,
                "entered_quantity": quantity, "context": context}

    def test_status_keeps_snapshot_separate_and_refreshes_provider_explicitly(self):
        snapshot_before = PaperSnapshot.objects.get().document
        before = self.client.get(self.case_url)
        self.assertEqual(before.status_code, 200)
        self.assertEqual(before.json()["snapshot_payment_state"], "pending")
        self.assertEqual(before.json()["current_payment_state"], "pending")
        self.assertIsNotNone(before.json()["snapshot_generated_at"])
        self.assertIsNotNone(before.json()["current_checked_at"])

        class FailedProvider:
            def get_order(self, **kwargs):
                return {"id": "mp-pending-decision", "external_reference": str(self_order_id),
                        "user_id": "seller-1", "currency": "ARS", "type": "online",
                        "processing_mode": "manual", "total_amount": "200.00",
                        "status": "failed", "status_detail": "rejected"}

        self_order_id = self.pending.id
        current = pending_decision.refresh_case(
            actor=self.manager, venue_id=self.venue.id, event_id=self.event.id,
            performance_id=self.performance.id, active_venue_id=self.venue.id,
            order_id=self.pending.id, provider=FailedProvider(),
        )
        self.assertEqual(current["current_payment_state"], "failed")
        self.assertEqual(current["snapshot_payment_state"], "pending")
        self.assertEqual(PaperSnapshot.objects.get().document, snapshot_before)
        self.assertEqual(self.client.get(self.base + "closure/").json()["pending_attempts"][0]["order_id"], str(self.pending.id))
        self.assertEqual(Ticket.objects.count(), 0)

    def test_decision_and_actual_entry_are_separate_idempotent_audit_facts(self):
        key = uuid.uuid4()
        data = self.decision(key=key)
        first = self.post_case(data)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.json()["choice"], "admit")
        self.assertEqual(first.json()["actual_admission"]["quantity"], 1)
        self.assertEqual(self.post_case(data).json()["id"], first.json()["id"])
        self.assertEqual(PendingBuyerDecision.objects.count(), 1)
        self.assertEqual(PendingBuyerDoorAdmission.objects.count(), 1)
        self.assertEqual(Ticket.objects.count(), 0)
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.status, Order.Status.HELD)
        conflict = self.post_case(self.decision(key=key, choice="deny", quantity=0))
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(conflict.json()["code"], "idempotency_conflict")
        another = self.post_case(self.decision())
        self.assertEqual(another.status_code, 201)
        self.assertEqual(PendingBuyerDoorAdmission.objects.count(), 2)
        excess = self.post_case(self.decision())
        self.assertEqual(excess.status_code, 409)
        self.assertEqual(excess.json()["code"], "quantity_exceeded")

        self.attempt.outcome = PaymentAttempt.Outcome.FAILED
        self.attempt.save(update_fields=["outcome"])
        self.assertEqual(PendingBuyerDoorAdmission.objects.count(), 2)
        after = self.client.get(self.case_url).json()
        self.assertEqual(after["current_payment_state"], "failed")
        self.assertEqual(after["decisions"][0]["observed_payment_state"], "pending")

    def test_denial_records_no_actual_entry_and_worker_cannot_write(self):
        denied = self.post_case(self.decision(choice="deny", quantity=0, context="No se pudo confirmar el pago"))
        self.assertEqual(denied.status_code, 201)
        self.assertIsNone(denied.json()["actual_admission"])
        self.assertEqual(PendingBuyerDoorAdmission.objects.count(), 0)
        self.client.force_login(self.worker)
        self.assertEqual(self.client.get(self.case_url).status_code, 403)
        self.assertEqual(self.post_case(self.decision()).status_code, 403)
        self.assertEqual(self.post_case({}, url=self.case_url + "refresh/").status_code, 403)
        self.assertEqual(PendingBuyerDecision.objects.count(), 1)

    def test_invalid_input_and_unknown_case_do_not_create_decision(self):
        for data in [self.decision(choice="deny", quantity=1), self.decision(quantity=3),
                     self.decision(context="x"), {"choice": "admit", "entered_quantity": 1}]:
            response = self.post_case(data)
            self.assertEqual(response.status_code, 400)
        unknown = self.post_case(self.decision(), url=self.base + f"pending/{uuid.uuid4()}/")
        self.assertEqual(unknown.status_code, 404)
        self.assertFalse(PendingBuyerDecision.objects.exists())

    def test_failed_status_refresh_preserves_snapshot_and_decisions(self):
        self.post_case(self.decision())
        document = PaperSnapshot.objects.get().document
        with patch("door_access.pending_decision.reconcile_attempt", side_effect=PaymentError(
            "provider_unavailable", "No pudimos consultar el pago.", status=503,
        )):
            response = self.post_case({}, url=self.case_url + "refresh/")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(PaperSnapshot.objects.get().document, document)
        self.assertEqual(PendingBuyerDecision.objects.count(), 1)

    def test_later_approval_preserves_manual_admission_and_printed_snapshot(self):
        decision = self.post_case(self.decision())
        self.assertEqual(decision.status_code, 201)
        printed = PaperSnapshot.objects.get().document
        order_id = self.pending.id

        class ApprovedProvider:
            def get_order(self, **kwargs):
                return {"id": "mp-pending-decision", "external_reference": str(order_id),
                        "user_id": "seller-1", "currency": "ARS", "type": "online",
                        "processing_mode": "manual", "total_amount": "200.00",
                        "total_paid_amount": "200.00", "status": "processed", "status_detail": "accredited"}

        current = pending_decision.refresh_case(
            actor=self.manager, venue_id=self.venue.id, event_id=self.event.id,
            performance_id=self.performance.id, active_venue_id=self.venue.id,
            order_id=self.pending.id, provider=ApprovedProvider(),
        )
        self.assertEqual(current["current_payment_state"], "approved")
        self.assertEqual(current["snapshot_payment_state"], "pending")
        self.assertEqual(PaperSnapshot.objects.get().document, printed)
        self.assertEqual(PendingBuyerDoorAdmission.objects.count(), 1)
        self.assertEqual(PendingBuyerDecision.objects.count(), 1)
