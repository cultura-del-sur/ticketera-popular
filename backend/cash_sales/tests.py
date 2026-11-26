import csv
import io
import json
import uuid
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import TestCase
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from artist_access.models import ArtistAssignment
from catalog.models import Event, Performance, SalesStage
from catalog.stages import stage_availability
from checkout.models import Order
from door_access.models import (DoorAssignment, DoorControl, PaperSnapshot,
                                PendingBuyerDecision, PendingBuyerDoorAdmission)
from payments.models import PaymentException
from payments.reconciliation import _reacquire_or_except

from .models import CashAdmission, CashSale
from .services import occupied_capacity, record_connected_sale


class ConnectedCashSaleTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.platform = users.objects.create_superuser("cash-platform", "platform@example.com", "safe-pass-123")
        self.manager = users.objects.create_user("cash-manager", "manager@example.com", "safe-pass-123")
        self.worker = users.objects.create_user("cash-worker", "worker@example.com", "safe-pass-123")
        self.other = users.objects.create_user("cash-other", "other@example.com", "safe-pass-123")
        self.artist = users.objects.create_user("cash-artist", "artist@example.com", "safe-pass-123")
        self.venue = Venue.objects.create(name="El Taller", timezone="America/Argentina/Buenos_Aires")
        access_services.grant_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        self.event = Event.objects.create(venue=self.venue, title="Obra", description="Obra")
        now = timezone.now()
        self.performance = Performance.objects.create(event=self.event, starts_at=now + timedelta(hours=2),
                                                      capacity=3, base_price_minor=100)
        self.stage = SalesStage.objects.create(performance=self.performance, position=0,
                                               opens_at=now - timedelta(days=1), price_minor=100, allocation=3)
        DoorAssignment.objects.create(user=self.worker, performance=self.performance,
                                      granted_at=now, granted_by=self.manager)
        ArtistAssignment.objects.create(user=self.artist, event=self.event,
                                        granted_at=now, granted_by=self.manager)
        self.url = f"/api/v1/door/performances/{self.performance.id}/cash-sales/"
        self.today = self.performance.starts_at
        self.client.force_login(self.worker)

    def post(self, data):
        return self.client.post(self.url, data=json.dumps(data), content_type="application/json")

    def _manual_pending_admission(self, *, status):
        order = Order.objects.create(
            performance=self.performance, stage=self.stage, stage_id_snapshot=self.stage.id,
            idempotency_key=uuid.uuid4(), request_fingerprint="x" * 64,
            buyer_name="Pendiente", buyer_email="pendiente@example.com",
            status=status, quantity=1, unit_original_price_minor=100,
            original_price_minor=100, discount_minor=0, service_fee_minor=0,
            total_minor=100, fee_kind="fixed", fee_value=0, payment_required=True,
            expires_at=self.today - timedelta(hours=1),
            released_at=self.today - timedelta(minutes=30) if status == Order.Status.EXPIRED else None,
        )
        snapshot = PaperSnapshot.objects.create(performance=self.performance,
                                                generated_at=self.today - timedelta(hours=2),
                                                generated_by=self.manager, document={})
        decision = PendingBuyerDecision.objects.create(
            snapshot=snapshot, order=order, idempotency_key=uuid.uuid4(),
            request_fingerprint="x" * 64, choice="admit", context="Ingreso manual en puerta",
            observed_payment_state="pending", observed_order_status=status,
            decided_by=self.manager, decided_at=self.today,
        )
        PendingBuyerDoorAdmission.objects.create(
            order=order, decision=decision, admitted_quantity=1,
            admitted_by=self.manager, admitted_at=self.today,
        )
        if status == Order.Status.HELD:
            self.stage.claimed_quantity = 1
            self.stage.save(update_fields=["claimed_quantity"])
        return order

    def test_live_hold_and_manual_admission_share_one_place(self):
        self._manual_pending_admission(status=Order.Status.HELD)
        self.assertEqual(occupied_capacity(self.performance), 1)
        with patch("cash_sales.services.timezone.now", return_value=self.today):
            response = self.post({"idempotency_key": str(uuid.uuid4()), "quantity": 2,
                                  "collected_minor": 200})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(occupied_capacity(self.performance), 3)

    def test_released_hold_manual_admission_still_occupies_place(self):
        self._manual_pending_admission(status=Order.Status.EXPIRED)
        self.assertEqual(occupied_capacity(self.performance), 1)
        with patch("cash_sales.services.timezone.now", return_value=self.today):
            saved = self.post({"idempotency_key": str(uuid.uuid4()), "quantity": 2,
                               "collected_minor": 200})
            denied = self.post({"idempotency_key": str(uuid.uuid4()), "quantity": 1,
                                "collected_minor": 100})
        self.assertEqual(saved.status_code, 201)
        self.assertEqual(denied.json()["code"], "capacity_exhausted")

    def test_late_approval_replaces_manual_admission_without_double_counting(self):
        self.performance.capacity = 1
        self.performance.starts_at = timezone.now() + timedelta(days=2)
        self.performance.status = "public"
        self.performance.publication_at = timezone.now() - timedelta(days=1)
        self.performance.save(update_fields=["capacity", "starts_at", "status", "publication_at"])
        self.stage.allocation = 1
        self.stage.save(update_fields=["allocation"])
        self.event.status = "public"
        self.event.publication_at = timezone.now() - timedelta(days=1)
        self.event.save(update_fields=["status", "publication_at"])
        order = self._manual_pending_admission(status=Order.Status.EXPIRED)
        approval_time = self.performance.starts_at - timedelta(hours=1)
        self.assertEqual(occupied_capacity(self.performance), 1)
        with transaction.atomic():
            locked = Performance.objects.select_for_update().get(pk=self.performance.pk)
            _reacquire_or_except(order=order, performance=locked, now=approval_time)
        order.refresh_from_db()
        self.stage.refresh_from_db()
        self.assertEqual(order.status, Order.Status.ISSUED)
        self.assertEqual(order.tickets.count(), 1)
        self.assertEqual(self.stage.claimed_quantity, 1)
        self.assertEqual(occupied_capacity(self.performance), 1)
        self.assertEqual(PendingBuyerDoorAdmission.objects.filter(order=order).count(), 1)

    def test_sale_admits_each_entry_atomically_and_retry_is_idempotent(self):
        key = str(uuid.uuid4())
        payload = {"idempotency_key": key, "quantity": 2, "collected_minor": 101}
        with patch("cash_sales.services.timezone.now", return_value=self.today):
            created = self.post(payload)
            retry = self.post(payload)
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json(), retry.json())
        self.assertEqual(created.json()["provenance"], "connected")
        self.assertEqual(len(created.json()["admissions"]), 2)
        self.assertEqual(CashSale.objects.count(), 1)
        self.assertEqual(CashAdmission.objects.count(), 2)
        self.assertEqual(self.client.get(self.url).json()[0]["id"], created.json()["id"])
        conflict = self.post({**payload, "collected_minor": 102})
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(conflict.json()["code"], "idempotency_conflict")
        self.assertEqual(CashSale.objects.count(), 1)

    def test_online_and_cash_share_physical_capacity(self):
        self.stage.claimed_quantity = 1
        self.stage.save(update_fields=["claimed_quantity"])
        with patch("cash_sales.services.timezone.now", return_value=self.today):
            self.assertEqual(self.post({"idempotency_key": str(uuid.uuid4()), "quantity": 2,
                                        "collected_minor": 201}).status_code, 201)
            denied = self.post({"idempotency_key": str(uuid.uuid4()), "quantity": 1,
                                "collected_minor": 100})
        self.assertEqual(denied.status_code, 409)
        self.assertEqual(denied.json()["code"], "capacity_exhausted")
        self.assertEqual(CashAdmission.objects.count(), 2)
        self.assertEqual(stage_availability(performance=self.performance, now=self.today)["available_quantity"], 0)

    def test_pending_buyer_admission_also_occupies_physical_capacity(self):
        order = Order.objects.create(
            performance=self.performance, stage=self.stage, stage_id_snapshot=self.stage.id,
            idempotency_key=uuid.uuid4(), request_fingerprint="x" * 64,
            buyer_name="Pendiente", buyer_email="pendiente@example.com",
            status=Order.Status.EXPIRED, quantity=1, unit_original_price_minor=100,
            original_price_minor=100, discount_minor=0, service_fee_minor=0,
            total_minor=100, fee_kind="fixed", fee_value=0, payment_required=True,
            expires_at=self.today - timedelta(minutes=1),
        )
        snapshot = PaperSnapshot.objects.create(performance=self.performance,
                                                generated_at=self.today, generated_by=self.manager,
                                                document={})
        decision = PendingBuyerDecision.objects.create(
            snapshot=snapshot, order=order, idempotency_key=uuid.uuid4(),
            request_fingerprint="x" * 64, choice="admit", context="Decisión de prueba",
            observed_payment_state="pending", observed_order_status="expired",
            decided_by=self.manager, decided_at=self.today,
        )
        PendingBuyerDoorAdmission.objects.create(
            order=order, decision=decision, admitted_quantity=1,
            admitted_by=self.manager, admitted_at=self.today,
        )
        with patch("cash_sales.services.timezone.now", return_value=self.today):
            created = self.post({"idempotency_key": str(uuid.uuid4()), "quantity": 2,
                                 "collected_minor": 200})
            denied = self.post({"idempotency_key": str(uuid.uuid4()), "quantity": 1,
                                "collected_minor": 100})
        self.assertEqual(created.status_code, 201)
        self.assertEqual(denied.status_code, 409)
        self.assertEqual(denied.json()["code"], "capacity_exhausted")
        self.assertEqual(stage_availability(performance=self.performance, now=self.today)["available_quantity"], 0)

    def test_wrong_date_revoked_assignment_and_other_performance_are_denied(self):
        # The test's performance is two hours in the future; use a definite
        # separate local date to avoid midnight-dependent behavior.
        with patch("cash_sales.services.timezone.now", return_value=self.today - timedelta(days=1)):
            wrong_date = self.post({"idempotency_key": str(uuid.uuid4()), "quantity": 1,
                                    "collected_minor": 100})
        self.assertEqual(wrong_date.status_code, 409)
        self.assertEqual(wrong_date.json()["code"], "wrong_date")
        other_performance = Performance.objects.create(event=self.event, starts_at=self.today,
                                                       capacity=2, base_price_minor=100)
        denied = self.client.post(f"/api/v1/door/performances/{other_performance.id}/cash-sales/",
                                  data=json.dumps({"idempotency_key": str(uuid.uuid4()), "quantity": 1,
                                                   "collected_minor": 100}), content_type="application/json")
        unknown = self.client.post(f"/api/v1/door/performances/{uuid.uuid4()}/cash-sales/",
                                   data="{}", content_type="application/json")
        self.assertEqual(denied.status_code, 403)
        self.assertEqual(denied.json(), unknown.json())
        assignment = DoorAssignment.objects.get(user=self.worker, performance=self.performance)
        assignment.revoked_at = timezone.now()
        assignment.revoked_by = self.manager
        assignment.save(update_fields=["revoked_at", "revoked_by"])
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.post({"idempotency_key": str(uuid.uuid4()), "quantity": 1,
                                    "collected_minor": 100}).status_code, 403)
        self.assertFalse(CashSale.objects.exists())

    def test_invalid_amount_and_admission_failure_leave_no_sale(self):
        invalid = self.post({"idempotency_key": str(uuid.uuid4()), "quantity": 1,
                             "collected_minor": 0})
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("collected_minor", invalid.json()["fields"])
        with patch("cash_sales.services.CashAdmission.objects.bulk_create", side_effect=RuntimeError("write failed")):
            with self.assertRaises(RuntimeError):
                record_connected_sale(actor=self.worker, performance_id=self.performance.id,
                                      data={"idempotency_key": str(uuid.uuid4()), "quantity": 1,
                                            "collected_minor": 100}, now=self.today)
        self.assertFalse(CashSale.objects.exists())
        self.assertFalse(CashAdmission.objects.exists())

    def test_paper_mode_cash_sale_needs_no_qr_or_paper_mark(self):
        DoorControl.objects.create(performance=self.performance, mode=DoorControl.Mode.PAPER,
                                   locked_at=self.today)
        with patch("cash_sales.services.timezone.now", return_value=self.today):
            response = self.post({"idempotency_key": str(uuid.uuid4()), "quantity": 1,
                                  "collected_minor": 100})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(CashAdmission.objects.count(), 1)
        self.assertNotIn("qr", str(response.json()))

    def test_late_approval_cannot_reacquire_cash_occupied_capacity(self):
        future = timezone.now().replace(hour=20, minute=0, second=0, microsecond=0)
        if future <= timezone.now() + timedelta(hours=1):
            future += timedelta(days=1)
        self.performance.starts_at = future
        self.performance.status = "public"
        self.performance.publication_at = future - timedelta(days=2)
        self.performance.save(update_fields=["starts_at", "status", "publication_at"])
        self.event.status = "public"
        self.event.publication_at = future - timedelta(days=2)
        self.event.save(update_fields=["status", "publication_at"])
        sale_time = future - timedelta(minutes=30)
        with patch("cash_sales.services.timezone.now", return_value=sale_time):
            self.assertEqual(self.post({"idempotency_key": str(uuid.uuid4()), "quantity": 3,
                                        "collected_minor": 300}).status_code, 201)
        order = Order.objects.create(
            performance=self.performance, stage=self.stage, stage_id_snapshot=self.stage.id,
            idempotency_key=uuid.uuid4(), request_fingerprint="x" * 64,
            buyer_name="Pago tardío", buyer_email="tardio@example.com",
            status=Order.Status.EXPIRED, quantity=1, unit_original_price_minor=100,
            original_price_minor=100, discount_minor=0, service_fee_minor=0,
            total_minor=100, fee_kind="fixed", fee_value=0, payment_required=True,
            expires_at=sale_time - timedelta(hours=1),
        )
        with transaction.atomic():
            locked = Performance.objects.select_for_update().get(pk=self.performance.pk)
            _reacquire_or_except(order=order, performance=locked, now=sale_time)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.PAID_UNFULFILLED)
        self.assertEqual(PaymentException.objects.get(order=order).reason, "capacity_unavailable")
        self.assertEqual(order.tickets.count(), 0)
        self.stage.refresh_from_db()
        self.assertEqual(self.stage.claimed_quantity, 0)

    def test_shared_report_and_csv_include_cash_without_buyer_data(self):
        with patch("cash_sales.services.timezone.now", return_value=self.today):
            self.post({"idempotency_key": str(uuid.uuid4()), "quantity": 2,
                       "collected_minor": 101})
        self.client.force_login(self.artist)
        report_url = f"/api/v1/artists/events/{self.event.id}/sales/"
        report = self.client.get(report_url, {"channel": "cash"}).json()
        self.assertEqual(report["event_totals"]["tickets"], 2)
        self.assertEqual(report["event_totals"]["total_minor"], 101)
        self.assertEqual(sorted(row["total_minor"] for row in report["rows"]), [50, 51])
        self.assertTrue(all(row["provenance"] == "connected" for row in report["rows"]))
        self.assertTrue(all(not row["buyer_name"] and not row["buyer_email"] for row in report["rows"]))
        self.client.force_login(self.manager)
        session = self.client.session
        session["active_venue_id"] = str(self.venue.id)
        session.save()
        venue_report = self.client.get(
            f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/sales/",
            {"channel": "cash"},
        ).json()
        self.assertEqual(venue_report["rows"], report["rows"])
        self.assertEqual(venue_report["event_totals"], report["event_totals"])
        self.client.force_login(self.artist)
        exported = self.client.get(report_url + "export/", {"channel": "cash"})
        rows = list(csv.DictReader(io.StringIO(exported.content.decode("utf-8-sig"))))
        tickets = [row for row in rows if row["tipo_fila"] == "entrada"]
        self.assertEqual(sorted(int(row["total_centavos"]) for row in tickets), [50, 51])
        self.assertTrue(all(row["procedencia"] == "connected" for row in tickets))
