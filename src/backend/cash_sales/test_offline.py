import csv
import io
import json
import uuid
from datetime import timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from access.services import grant_venue_admin
from access.models import Venue
from artist_access.models import ArtistAssignment
from catalog.models import Event, Performance, SalesStage
from checkout.models import Order
from door_access.models import (PaperSnapshot, PendingBuyerDecision,
                                PendingBuyerDoorAdmission)
from .models import CashAdmission, CashSale
from .services import record_offline_sale


class OfflineCashSaleTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.platform = users.objects.create_superuser("offline-platform", "platform@example.com", "password")
        self.manager = users.objects.create_user("offline-manager", "manager@example.com", "password")
        self.other = users.objects.create_user("offline-other", "other@example.com", "password")
        self.artist = users.objects.create_user("offline-artist", "artist@example.com", "password")
        self.venue = Venue.objects.create(name="Taller", timezone="America/Argentina/Buenos_Aires")
        grant_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        self.event = Event.objects.create(venue=self.venue, title="Obra", description="Obra")
        self.performance = Performance.objects.create(
            event=self.event, starts_at=timezone.now() - timedelta(days=1),
            capacity=2, base_price_minor=100,
        )
        self.day = self.performance.starts_at.astimezone(ZoneInfo(self.venue.timezone)).date().isoformat()
        ArtistAssignment.objects.create(user=self.artist, event=self.event,
                                        granted_by=self.manager, granted_at=timezone.now())
        self.url = (f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/"
                    f"performances/{self.performance.id}/offline-cash-sales/")
        self.client.force_login(self.manager)
        session = self.client.session
        session["active_venue_id"] = str(self.venue.id)
        session.save()

    def payload(self, **changes):
        return {"idempotency_key": str(uuid.uuid4()), "quantity": 2,
                "collected_minor": 101, "occurred_on": self.day, **changes}

    def post(self, payload):
        return self.client.post(self.url, data=json.dumps(payload), content_type="application/json")

    def test_offline_saved_with_date_audit_and_idempotent_retry(self):
        payload = self.payload()
        first = self.post(payload)
        retry = self.post(payload)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.json(), retry.json())
        self.assertEqual(CashSale.objects.count(), 1)
        self.assertEqual(CashAdmission.objects.count(), 2)
        sale = CashSale.objects.get()
        self.assertEqual(sale.provenance, "offline")
        self.assertEqual(sale.occurred_on.isoformat(), self.day)
        self.assertGreater(sale.recorded_at.date(), sale.occurred_on)
        self.assertTrue(all(admission.admitted_by_id is None and admission.admitted_at is None
                            and admission.admitted_on == sale.occurred_on
                            for admission in sale.admissions.all()))
        self.assertEqual(self.client.get(self.url).json()[0]["id"], first.json()["id"])
        conflict = self.post({**payload, "collected_minor": 102})
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(conflict.json()["code"], "idempotency_conflict")

    def test_overage_is_saved_and_snapshot_stable(self):
        first = self.post(self.payload())
        payload = self.payload(quantity=1, collected_minor=80)
        second = self.post(payload)
        self.assertEqual(first.json()["over_capacity_by"], 0)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(second.json()["warning"], {"code": "historical_over_capacity", "over_capacity_by": 1})
        self.assertEqual(second.json()["occupied_before_recording"], 2)
        self.assertEqual(self.post(payload).json(), second.json())
        self.assertEqual(CashAdmission.objects.count(), 3)

    def test_validation_authority_and_atomicity(self):
        self.assertEqual(self.post(self.payload(occurred_on="2000-01-01")).status_code, 400)
        self.assertEqual(self.post(self.payload(collected_minor=0)).status_code, 400)
        with patch("cash_sales.services.CashAdmission.objects.bulk_create", side_effect=RuntimeError("failed")):
            with self.assertRaises(RuntimeError):
                record_offline_sale(actor=self.manager, venue_id=self.venue.id,
                    event_id=self.event.id, performance_id=self.performance.id,
                    active_venue_id=str(self.venue.id), data=self.payload())
        self.assertFalse(CashSale.objects.exists())
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.post(self.payload()).status_code, 403)

    def test_shared_report_and_csv_keep_actual_and_recorded_dates(self):
        self.assertEqual(self.post(self.payload()).status_code, 201)
        self.client.force_login(self.artist)
        report_url = f"/api/v1/artists/events/{self.event.id}/sales/"
        report = self.client.get(report_url, {"channel": "cash"}).json()
        self.assertEqual(report["filtered_totals"]["tickets"], 2)
        self.assertEqual(report["filtered_totals"]["total_minor"], 101)
        self.assertEqual(sorted(row["total_minor"] for row in report["rows"]), [50, 51])
        self.assertTrue(all(row["sale_on"] == self.day and row["sale_at"] is None
                            and row["recorded_at"] and row["provenance"] == "offline"
                            for row in report["rows"]))
        exported = self.client.get(report_url + "export/", {"channel": "cash"})
        self.assertEqual(exported.status_code, 200)
        rows = list(csv.DictReader(io.StringIO(exported.content.decode("utf-8-sig"))))
        admissions = [row for row in rows if row["tipo_fila"] == "entrada"]
        self.assertEqual(len(admissions), 2)
        self.assertTrue(all(row["fecha_venta"] == self.day and row["fecha_carga"]
                            and row["procedencia"] == "offline" for row in admissions))

    def test_manual_pending_admission_is_separate_from_sales(self):
        stage = SalesStage.objects.create(performance=self.performance, position=0,
                                          opens_at=timezone.now() - timedelta(days=2),
                                          price_minor=100, allocation=2)
        order = Order.objects.create(
            performance=self.performance, stage=stage, stage_id_snapshot=stage.id,
            idempotency_key=uuid.uuid4(), request_fingerprint="x" * 64,
            buyer_name="Pendiente", buyer_email="pending@example.com",
            status=Order.Status.EXPIRED, quantity=1, unit_original_price_minor=100,
            original_price_minor=100, discount_minor=0, service_fee_minor=0,
            total_minor=100, fee_kind="fixed", fee_value=0, payment_required=True,
            expires_at=timezone.now() - timedelta(days=1),
        )
        snapshot = PaperSnapshot.objects.create(performance=self.performance,
            generated_at=timezone.now(), generated_by=self.manager, document={})
        decision = PendingBuyerDecision.objects.create(
            snapshot=snapshot, order=order, idempotency_key=uuid.uuid4(),
            request_fingerprint="x" * 64, choice="admit", context="Decisión presencial",
            observed_payment_state="pending", observed_order_status="expired",
            decided_by=self.manager, decided_at=timezone.now(),
        )
        PendingBuyerDoorAdmission.objects.create(order=order, decision=decision,
            admitted_quantity=1, admitted_by=self.manager, admitted_at=timezone.now())
        self.client.force_login(self.artist)
        report_url = f"/api/v1/artists/events/{self.event.id}/sales/"
        report = self.client.get(report_url).json()
        self.assertEqual(report["event_totals"]["tickets"], 0)
        self.assertEqual(report["event_totals"]["total_minor"], 0)
        self.assertEqual(report["attendance"][0]["kind"], "pending_buyer")
        exported = self.client.get(report_url + "export/")
        rows = list(csv.DictReader(io.StringIO(exported.content.decode("utf-8-sig"))))
        self.assertEqual([row["tipo_fila"] for row in rows].count("asistencia"), 1)
