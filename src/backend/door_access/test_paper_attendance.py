import json
import uuid
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from catalog.models import Event, Performance
from checkout.models import Order, Ticket

from .models import DoorAssignment, DoorControl, PaperAdmission, PaperBackfillBatch, PaperSnapshot


class PaperAttendanceTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.platform = users.objects.create_superuser("attendance_platform", "platform@example.com", "pass")
        self.manager = users.objects.create_user("attendance_manager", "manager@example.com", "pass")
        self.worker = users.objects.create_user("attendance_worker", "worker@example.com", "pass")
        self.artist = users.objects.create_user("attendance_artist", "artist@example.com", "pass")
        self.venue = Venue.objects.create(name="El Taller")
        access_services.grant_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        self.event = Event.objects.create(venue=self.venue, title="Concierto", description="En vivo")
        self.performance = Performance.objects.create(
            event=self.event, starts_at=timezone.now() + timedelta(days=1), capacity=20, base_price_minor=10000,
        )
        self.now = timezone.now()
        DoorControl.objects.create(performance=self.performance, mode=DoorControl.Mode.PAPER,
                                   locked_at=self.now, online_sales_closed_at=self.now, closed_by=self.manager)
        DoorAssignment.objects.create(user=self.worker, performance=self.performance,
                                      granted_at=self.now, granted_by=self.manager)
        self.order = Order.objects.create(
            performance=self.performance, stage_id_snapshot=uuid.uuid4(), idempotency_key=uuid.uuid4(),
            request_fingerprint="x" * 64, buyer_name="Ana", buyer_email="ana@example.com",
            status=Order.Status.ISSUED, quantity=2, currency="ARS", unit_original_price_minor=10000,
            original_price_minor=20000, service_fee_minor=0, total_minor=20000,
            fee_kind="fixed", fee_value=0, payment_required=True,
            expires_at=self.now + timedelta(minutes=15), issued_at=self.now,
        )
        self.tickets = [Ticket.objects.create(order=self.order, position=index,
                                             human_code=f"ANA1234{index}", qr_token=f"qr-{index}",
                                             issued_at=self.now) for index in range(2)]
        self.snapshot = PaperSnapshot.objects.create(performance=self.performance, generated_at=self.now,
            generated_by=self.manager, document={"event_title": "Concierto", "confirmed_tickets": [
                {"ticket_id": str(ticket.id), "human_code": ticket.human_code,
                 "buyer_name": "Ana", "position": index + 1, "order_quantity": 2}
                for index, ticket in enumerate(self.tickets)]})
        self.base = f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/performances/{self.performance.id}/paper/attendance/"
        self.client.force_login(self.manager)
        session = self.client.session
        session["active_venue_id"] = str(self.venue.id)
        session.save()

    def body(self, ids=None, key=None):
        return {"idempotency_key": str(key or uuid.uuid4()),
                "ticket_ids": ids or [str(self.tickets[0].id)],
                "actual_entry_at": (self.now + timedelta(seconds=1)).isoformat()}

    def post(self, body):
        return self.client.post(self.base, data=json.dumps(body), content_type="application/json")

    def test_records_snapshot_rows_as_separate_audited_facts(self):
        before = self.order.status
        result = self.post(self.body(ids=[str(ticket.id) for ticket in self.tickets]))
        self.assertEqual(result.status_code, 201)
        self.assertEqual([item["result"] for item in result.json()["outcomes"]], ["saved", "saved"])
        self.assertEqual(PaperAdmission.objects.count(), 2)
        self.assertEqual(PaperBackfillBatch.objects.count(), 1)
        self.assertEqual(self.client.get(self.base).json()["rows"][0]["admission"]["recorded_by"],
                         self.manager.username)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, before)
        self.assertEqual(self.tickets[0].status, Ticket.Status.VALID)

    def test_duplicate_invalid_and_retry_preserve_prior_saves(self):
        key = uuid.uuid4()
        first = self.body(ids=[str(self.tickets[0].id), str(uuid.uuid4()), str(self.tickets[0].id)], key=key)
        result = self.post(first)
        self.assertEqual([item["result"] for item in result.json()["outcomes"]],
                         ["saved", "invalid", "duplicate_in_batch"])
        self.assertEqual(self.post(first).json(), result.json())
        self.assertEqual(self.post(self.body(ids=[str(self.tickets[1].id)], key=key)).json()["code"],
                         "idempotency_conflict")
        second = self.post(self.body(ids=[str(self.tickets[0].id), str(self.tickets[1].id)]))
        self.assertEqual([item["result"] for item in second.json()["outcomes"]],
                         ["already_recorded", "saved"])
        self.assertEqual(PaperAdmission.objects.count(), 2)

    def test_unprinted_ticket_and_invalid_time_rejected(self):
        other_order = Order.objects.get(pk=self.order.pk)
        other_order.pk = uuid.uuid4()
        other_order.idempotency_key = uuid.uuid4()
        other_order.access_token = uuid.uuid4()
        other_order.save(force_insert=True)
        unprinted = Ticket.objects.create(order=other_order, position=0, human_code="NOTPRINT", qr_token="qr-extra",
                                          issued_at=self.now)
        result = self.post(self.body(ids=[str(unprinted.id), str(self.tickets[0].id)]))
        self.assertEqual([item["result"] for item in result.json()["outcomes"]], ["invalid", "saved"])
        bad = self.body(ids=[str(self.tickets[1].id)])
        bad["actual_entry_at"] = (self.now - timedelta(seconds=1)).isoformat()
        self.assertEqual(self.post(bad).status_code, 400)
        bad["actual_entry_at"] = "2026-13-99T25:99:00+00:00"
        self.assertEqual(self.post(bad).status_code, 400)
        self.assertEqual(PaperAdmission.objects.count(), 1)

    def test_worker_artist_and_wrong_venue_denied(self):
        for user in [self.worker, self.artist]:
            self.client.force_login(user)
            self.assertEqual(self.client.get(self.base).status_code, 403)
            self.assertEqual(self.post(self.body()).status_code, 403)
        self.client.force_login(self.manager)
        wrong = self.base.replace(str(self.venue.id), str(uuid.uuid4()))
        self.assertEqual(self.client.get(wrong).status_code, 403)
        self.assertEqual(PaperAdmission.objects.count(), 0)

    def test_superuser_without_membership_records_attendance(self):
        self.client.force_login(self.platform)
        session = self.client.session
        session["active_venue_id"] = str(self.venue.id)
        session.save()
        self.assertEqual(self.client.get(self.base).status_code, 200)
        self.assertEqual(self.post(self.body()).status_code, 201)
        self.assertEqual(PaperAdmission.objects.count(), 1)

    def test_paper_mode_required_and_failure_rolls_back_for_retry(self):
        body = self.body()
        control = DoorControl.objects.get(performance=self.performance)
        control.mode = DoorControl.Mode.DIGITAL
        control.save(update_fields=["mode"])
        self.assertEqual(self.post(body).json()["code"], "paper_mode_required")
        control.mode = DoorControl.Mode.PAPER
        control.save(update_fields=["mode"])
        with patch.object(PaperAdmission.objects, "create", side_effect=RuntimeError("storage failed")):
            with self.assertRaises(RuntimeError):
                self.post(body)
        self.assertFalse(PaperBackfillBatch.objects.exists())
        self.assertEqual(self.post(body).json()["outcomes"][0]["result"], "saved")
