import csv
import io
import uuid
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from catalog.models import Event, Performance, SalesStage
from checkout.models import Order, Ticket
from payments.models import PaymentAttempt, PaymentDestination, ProviderAdjustment

from .models import ArtistAssignment


class SalesExportTests(TestCase):
    def setUp(self):
        users = get_user_model()
        platform = users.objects.create_superuser("export-platform", "ep@example.com", "safe-pass-123")
        self.manager = users.objects.create_user("export-manager", "em@example.com", "safe-pass-123")
        self.artist = users.objects.create_user("export-artist", "ea@example.com", "safe-pass-123")
        self.other = users.objects.create_user("export-other", "eo@example.com", "safe-pass-123")
        self.venue = Venue.objects.create(name="El Taller")
        self.other_venue = Venue.objects.create(name="Otro espacio")
        access_services.grant_venue_admin(actor=platform, user=self.manager, venue=self.venue)
        self.event = Event.objects.create(venue=self.venue, title="Obra", description="Obra")
        self.secret = Event.objects.create(venue=self.other_venue, title="Secreto", description="Secreto")
        self.performance = Performance.objects.create(event=self.event, starts_at=timezone.now() + timedelta(days=5),
                                                      capacity=10, base_price_minor=101)
        self.stage = SalesStage.objects.create(performance=self.performance, position=0, opens_at=timezone.now(),
                                               price_minor=101, allocation=10)
        ArtistAssignment.objects.create(event=self.event, user=self.artist,
                                        granted_at=timezone.now(), granted_by=self.manager)
        self.artist_report = f"/api/v1/artists/events/{self.event.id}/sales/"
        self.artist_export = self.artist_report + "export/"
        self.venue_report = f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/sales/"
        self.venue_export = self.venue_report + "export/"

    def login(self, user, venue=None):
        self.client.force_login(user)
        session = self.client.session
        if venue:
            session["active_venue_id"] = str(venue.id)
        else:
            session.pop("active_venue_id", None)
        session.save()

    def csv_rows(self, response):
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertIn("attachment;", response["Content-Disposition"])
        return list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))

    def issue(self, *, invitation=False, buyer_name="Comprador"):
        now = timezone.now()
        original, discount, fee, total = (202, 202, 0, 0) if invitation else (202, 1, 20, 221)
        order = Order.objects.create(
            performance=self.performance, stage=self.stage, stage_id_snapshot=self.stage.id,
            idempotency_key=uuid.uuid4(), request_fingerprint="x" * 64,
            buyer_name=buyer_name, buyer_email="comprador@example.com", quantity=2,
            unit_original_price_minor=101, original_price_minor=original,
            discount_minor=discount, service_fee_minor=fee, total_minor=total,
            fee_kind="fixed", fee_value=10, payment_required=not invitation,
            status=Order.Status.ISSUED, expires_at=now + timedelta(minutes=10), issued_at=now,
        )
        for position in (1, 2):
            Ticket.objects.create(order=order, position=position,
                                  human_code=uuid.uuid4().hex[:8].upper(),
                                  qr_token=uuid.uuid4().hex, issued_at=now)
        if not invitation:
            destination = PaymentDestination.objects.create(
                venue=self.venue, environment="test", expected_seller_id="seller", credential_ref="TEST_TOKEN")
            attempt = PaymentAttempt.objects.create(
                order=order, destination=destination, credential_fingerprint="x" * 64,
                amount_minor=total, outcome=PaymentAttempt.Outcome.APPROVED,
                checked_at=now, started_at=now)
            ProviderAdjustment.objects.create(attempt=attempt, kind="refund", provider_resource_id="refund-1",
                                              amount_minor=50, currency="ARS")
        return order

    def test_artist_and_admin_csv_match_report_ticket_and_summary_facts(self):
        self.issue()
        self.login(self.artist)
        report = self.client.get(self.artist_report).json()
        artist_response = self.client.get(self.artist_export)
        artist_rows = self.csv_rows(artist_response)
        tickets = [row for row in artist_rows if row["tipo_fila"] == "entrada"]
        self.assertEqual(len(tickets), 2)
        self.assertEqual({row["entrada_id"] for row in tickets}, {row["ticket_id"] for row in report["rows"]})
        for row in tickets:
            source = next(item for item in report["rows"] if item["ticket_id"] == row["entrada_id"])
            self.assertEqual(int(row["precio_original_centavos"]), source["original_price_minor"])
            self.assertEqual(int(row["descuento_centavos"]), source["discount_minor"])
            self.assertEqual(int(row["tarifa_servicio_centavos"]), source["service_fee_minor"])
            self.assertEqual(int(row["total_centavos"]), source["total_minor"])
            self.assertEqual(row["estado_pago"], source["payment_outcome"])
            self.assertEqual(row["fecha_venta"], source["sale_at"])
            self.assertEqual(row["funcion_id"], source["performance_id"])
        self.assertEqual(sum(int(row["total_centavos"]) for row in tickets), report["filtered_totals"]["total_minor"])
        total = next(row for row in artist_rows if row["tipo_fila"] == "total_evento")
        self.assertEqual(int(total["total_centavos"]), report["event_totals"]["total_minor"])
        self.assertEqual(int(total["cantidad_entradas"]), report["event_totals"]["tickets"])
        self.assertEqual(next(row for row in artist_rows if row["tipo_fila"] == "ajuste")["importe_ajuste_centavos"], "50")
        self.assertNotIn("qr_token", artist_response.content.decode())
        self.assertNotIn("access_token", artist_response.content.decode())
        self.login(self.manager, self.venue)
        admin_rows = self.csv_rows(self.client.get(self.venue_export))
        self.assertEqual([{key: value for key, value in row.items() if key not in {"generado_en"}}
                          for row in artist_rows],
                         [{key: value for key, value in row.items() if key not in {"generado_en"}}
                          for row in admin_rows])

    def test_filters_and_empty_export_keep_event_totals(self):
        self.issue()
        self.issue(invitation=True)
        self.login(self.artist)
        report = self.client.get(self.artist_report, {"channel": "invitation"}).json()
        rows = self.csv_rows(self.client.get(self.artist_export, {"channel": "invitation"}))
        tickets = [row for row in rows if row["tipo_fila"] == "entrada"]
        self.assertEqual(len(tickets), 2)
        self.assertTrue(all(row["canal"] == "invitation" for row in tickets))
        self.assertEqual(int(next(row for row in rows if row["tipo_fila"] == "total_filtrado")["total_centavos"]),
                         report["filtered_totals"]["total_minor"])
        self.assertEqual(int(next(row for row in rows if row["tipo_fila"] == "total_evento")["total_centavos"]),
                         report["event_totals"]["total_minor"])
        self.assertFalse(any(row["tipo_fila"] == "ajuste" for row in rows))
        self.assertEqual(self.client.get(self.artist_export, {"channel": "cash"}).status_code, 400)

    def test_denied_unknown_revoked_and_write_method(self):
        self.login(self.other)
        unknown = self.client.get(f"/api/v1/artists/events/{uuid.uuid4()}/sales/export/")
        secret = self.client.get(f"/api/v1/artists/events/{self.secret.id}/sales/export/")
        self.assertEqual(unknown.status_code, 403)
        self.assertEqual(unknown.json(), secret.json())
        self.assertEqual(self.client.get(self.venue_export).status_code, 403)
        self.login(self.artist)
        self.assertEqual(self.client.post(self.artist_export).status_code, 405)
        assignment = ArtistAssignment.objects.get(event=self.event, user=self.artist)
        assignment.revoked_at = timezone.now()
        assignment.revoked_by = self.manager
        assignment.save(update_fields=["revoked_at", "revoked_by"])
        self.assertEqual(self.client.get(self.artist_export).json(), unknown.json())

    def test_formula_text_is_safe_and_inconsistent_report_is_retryable(self):
        order = self.issue(buyer_name=" =SUM(1,2)")
        self.login(self.artist)
        rows = self.csv_rows(self.client.get(self.artist_export))
        self.assertTrue(all(row["nombre_comprador"].startswith("' =") for row in rows if row["tipo_fila"] == "entrada"))
        Ticket.objects.filter(order=order).first().delete()
        response = self.client.get(self.artist_export)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["code"], "report_unavailable")

    def test_no_sales_still_exports_zero_totals_and_unavailable_cash_note(self):
        self.login(self.artist)
        rows = self.csv_rows(self.client.get(self.artist_export))
        self.assertEqual([row["tipo_fila"] for row in rows],
                         ["total_filtrado", "total_evento", "total_funcion", "canal_no_disponible"])
        self.assertEqual(next(row for row in rows if row["tipo_fila"] == "total_evento")["total_centavos"], "0")
