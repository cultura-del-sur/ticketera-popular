from decimal import Decimal
import uuid
from datetime import timedelta

from pricing.money import CENT


from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from catalog.models import Event, Performance, SalesStage
from checkout.models import Order, Ticket
from payments.models import PaymentAttempt, PaymentDestination, PaymentException, ProviderAdjustment

from .models import ArtistAssignment


class ArtistSalesReportTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.platform = users.objects.create_superuser("report-platform", "rp@example.com", "safe-pass-123")
        self.manager = users.objects.create_user("report-manager", "rm@example.com", "safe-pass-123")
        self.artist = users.objects.create_user("report-artist", "ra@example.com", "safe-pass-123")
        self.other = users.objects.create_user("report-other", "ro@example.com", "safe-pass-123")
        self.venue = Venue.objects.create(name="El Taller")
        self.other_venue = Venue.objects.create(name="Sala secreta")
        access_services.grant_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        self.event = Event.objects.create(venue=self.venue, title="Obra", description="Obra de teatro")
        self.secret = Event.objects.create(venue=self.other_venue, title="Secreto", description="No revelar")
        self.first = Performance.objects.create(event=self.event, starts_at=timezone.now() + timedelta(days=1),
                                                capacity=20, base_price="1.01")
        self.second = Performance.objects.create(event=self.event, starts_at=timezone.now() + timedelta(days=2),
                                                 capacity=20, base_price="1.00")
        self.first_stage = SalesStage.objects.create(performance=self.first, position=0, opens_at=timezone.now(),
                                                     price="1.01", allocation=20)
        self.second_stage = SalesStage.objects.create(performance=self.second, position=0, opens_at=timezone.now(),
                                                      price="1.00", allocation=20)
        ArtistAssignment.objects.create(event=self.event, user=self.artist, granted_at=timezone.now(), granted_by=self.manager)
        self.destination = PaymentDestination.objects.create(venue=self.venue, environment="test",
                                                             expected_seller_id="seller", credential_ref="TEST_TOKEN")
        self.artist_url = f"/api/v1/artists/events/{self.event.id}/sales/"
        self.admin_url = f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/sales/"

    def login(self, user, venue=None):
        self.client.force_login(user)
        session = self.client.session
        if venue:
            session["active_venue_id"] = str(venue.id)
        else:
            session.pop("active_venue_id", None)
        session.save()

    def issue(self, performance, stage, *, quantity, original, discount, fee, paid, payment_required,
              buyer="Comprador", email="comprador@example.com"):
        now = timezone.now()
        order = Order.objects.create(
            performance=performance, stage=stage, stage_id_snapshot=stage.id,
            idempotency_key=uuid.uuid4(), request_fingerprint="x" * 64,
            buyer_name=buyer, buyer_email=email, status=Order.Status.ISSUED,
            quantity=quantity, unit_original_price=(original // (quantity * CENT)) * CENT,
            original_price=original, discount=discount,
            service_fee=fee, total=paid, fee_kind="fixed", fee_value=(fee // (quantity * CENT)) * CENT,
            payment_required=payment_required, expires_at=now + timedelta(minutes=10), issued_at=now,
        )
        for index in range(quantity):
            Ticket.objects.create(order=order, position=index + 1,
                                  human_code=f"{uuid.uuid4().hex[:8].upper()}",
                                  qr_token=uuid.uuid4().hex, issued_at=now)
        if payment_required:
            PaymentAttempt.objects.create(order=order, destination=self.destination,
                                          credential_fingerprint="x" * 64, amount=paid,
                                          status=PaymentAttempt.Status.REDIRECT_READY,
                                          outcome=PaymentAttempt.Outcome.APPROVED,
                                          checked_at=now, started_at=now)
        return order

    def test_same_ticket_facts_for_artist_and_admin_with_exact_cent_totals(self):
        self.issue(self.first, self.first_stage, quantity=3, original=Decimal("3.03"), discount=Decimal("1.00"), fee=Decimal("0.30"),
                   paid=Decimal("2.33"), payment_required=True)
        self.issue(self.second, self.second_stage, quantity=2, original=Decimal("2.00"), discount=Decimal("2.00"), fee=Decimal("0.00"),
                   paid=Decimal("0.00"), payment_required=False)
        self.login(self.artist)
        artist = self.client.get(self.artist_url).json()
        self.login(self.manager, self.venue)
        admin = self.client.get(self.admin_url).json()
        self.assertEqual(artist["rows"], admin["rows"])
        self.assertEqual(artist["event_totals"], admin["event_totals"])
        self.assertEqual(artist["event_totals"], {
            "tickets": 5, "original_price": "5.03", "discount": "3.00",
            "service_fee": "0.30", "total": "2.33",
        })
        self.assertEqual(sum(Decimal(row["total"]) for row in artist["rows"]), Decimal("2.33"))
        self.assertEqual({row["channel"] for row in artist["rows"]}, {"online", "invitation"})
        self.assertEqual({row["payment_outcome"] for row in artist["rows"]}, {"approved", "not_required"})
        self.assertTrue(all(row["buyer_email"] == "comprador@example.com" for row in artist["rows"]))
        self.assertNotIn("qr_token", str(artist))
        self.assertNotIn("access_token", str(artist))

    def test_filters_preserve_unfiltered_event_and_performance_totals(self):
        self.issue(self.first, self.first_stage, quantity=1, original=Decimal("1.01"), discount=Decimal("0.00"), fee=Decimal("0.10"),
                   paid=Decimal("1.11"), payment_required=True)
        self.issue(self.second, self.second_stage, quantity=1, original=Decimal("1.00"), discount=Decimal("1.00"), fee=Decimal("0.00"),
                   paid=Decimal("0.00"), payment_required=False)
        self.login(self.artist)
        report = self.client.get(self.artist_url, {"performance_id": str(self.first.id), "channel": "online"}).json()
        self.assertEqual(report["filtered_totals"]["tickets"], 1)
        self.assertEqual(report["event_totals"]["tickets"], 2)
        self.assertEqual([item["tickets"] for item in report["performance_totals"]], [1, 1])
        self.assertEqual(report["rows"][0]["performance_id"], str(self.first.id))
        invalid = self.client.get(self.artist_url, {"performance_id": str(uuid.uuid4())})
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("performance_id", invalid.json()["fields"])

    def test_revocation_unrelated_event_and_no_sales(self):
        self.login(self.artist)
        empty = self.client.get(self.artist_url)
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(empty.json()["rows"], [])
        self.assertEqual(empty.json()["event_totals"]["tickets"], 0)
        unknown = self.client.get(f"/api/v1/artists/events/{uuid.uuid4()}/sales/")
        secret = self.client.get(f"/api/v1/artists/events/{self.secret.id}/sales/")
        self.assertEqual(unknown.status_code, 403)
        self.assertEqual(unknown.json(), secret.json())
        assignment = ArtistAssignment.objects.get(event=self.event, user=self.artist)
        assignment.revoked_at = timezone.now()
        assignment.revoked_by = self.manager
        assignment.save(update_fields=["revoked_at", "revoked_by"])
        self.assertEqual(self.client.get(self.artist_url).json(), unknown.json())
        self.login(self.other)
        self.assertEqual(self.client.get(self.admin_url).status_code, 403)

    def test_later_pricing_edit_and_payment_observation_do_not_rewrite_sale(self):
        order = self.issue(self.first, self.first_stage, quantity=1, original=Decimal("1.01"), discount=Decimal("0.01"), fee=Decimal("0.10"),
                           paid=Decimal("1.10"), payment_required=True)
        self.first_stage.price = Decimal("9.00")
        self.first_stage.save(update_fields=["price"])
        self.first.base_price = Decimal("9.00")
        self.first.save(update_fields=["base_price"])
        attempt = order.payment_attempt
        attempt.provider_status = "refunded"
        attempt.save(update_fields=["provider_status"])
        ProviderAdjustment.objects.create(attempt=attempt, kind="refund", provider_resource_id="refund-1",
                                          amount="1.10", currency="ARS", provider_status="processed")
        ProviderAdjustment.objects.create(attempt=attempt, kind="processor_deduction",
                                          provider_resource_id="deduction-1", amount="0.04", currency="ARS")
        self.login(self.artist)
        report = self.client.get(self.artist_url).json()
        self.assertEqual(report["rows"][0]["original_price"], "1.01")
        self.assertEqual(report["rows"][0]["total"], "1.10")
        self.assertEqual({row["kind"] for row in report["payment_adjustments"]}, {"refund", "processor_deduction"})
        self.assertEqual(sum(Decimal(row["amount"]) for row in report["payment_adjustments"]), Decimal("1.14"))

    def test_stale_unresolved_payment_is_explicit_and_inconsistent_issuance_retries(self):
        order = self.issue(self.first, self.first_stage, quantity=2, original=Decimal("2.02"), discount=Decimal("0.00"), fee=Decimal("0.20"),
                           paid=Decimal("2.22"), payment_required=True)
        attempt = order.payment_attempt
        attempt.outcome = PaymentAttempt.Outcome.PENDING
        attempt.checked_at = timezone.now() - timedelta(hours=1)
        attempt.save(update_fields=["outcome", "checked_at"])
        self.login(self.artist)
        self.assertEqual(self.client.get(self.artist_url).json()["freshness"], "stale")
        Ticket.objects.filter(order=order).first().delete()
        unavailable = self.client.get(self.artist_url)
        self.assertEqual(unavailable.status_code, 503)
        self.assertEqual(unavailable.json()["code"], "report_unavailable")

    def test_pending_payment_without_ticket_marks_empty_report_stale(self):
        now = timezone.now()
        order = Order.objects.create(
            performance=self.first, stage=self.first_stage, stage_id_snapshot=self.first_stage.id,
            idempotency_key=uuid.uuid4(), request_fingerprint="x" * 64,
            buyer_name="Pendiente", buyer_email="pendiente@example.com", quantity=1,
            unit_original_price="1.01", original_price="1.01",
            discount="0.00", service_fee="0.10", total="1.11",
            fee_kind="fixed", fee_value="0.10", payment_required=True,
            expires_at=now + timedelta(minutes=10),
        )
        PaymentAttempt.objects.create(order=order, destination=self.destination,
                                      credential_fingerprint="x" * 64, amount="1.11",
                                      outcome=PaymentAttempt.Outcome.PENDING,
                                      checked_at=now - timedelta(hours=1), started_at=now)
        self.login(self.artist)
        report = self.client.get(self.artist_url).json()
        self.assertEqual(report["rows"], [])
        self.assertEqual(report["freshness"], "stale")
        self.assertEqual(report["unresolved_payments"], 1)

    def test_paid_unfulfilled_is_separate_from_sold_ticket_totals(self):
        now = timezone.now()
        order = Order.objects.create(
            performance=self.first, stage=self.first_stage, stage_id_snapshot=self.first_stage.id,
            idempotency_key=uuid.uuid4(), request_fingerprint="x" * 64,
            buyer_name="Sin entrada", buyer_email="sin@example.com", quantity=1,
            unit_original_price="1.01", original_price="1.01", discount="0.00",
            service_fee="0.10", total="1.11", fee_kind="fixed", fee_value="0.10",
            payment_required=True, status=Order.Status.PAID_UNFULFILLED,
            expires_at=now - timedelta(minutes=1),
        )
        PaymentException.objects.create(order=order, reason=PaymentException.Reason.CAPACITY_UNAVAILABLE)
        self.login(self.artist)
        report = self.client.get(self.artist_url).json()
        self.assertEqual(report["event_totals"]["tickets"], 0)
        self.assertEqual(report["event_totals"]["total"], "0.00")
        self.assertEqual(report["payment_exceptions"][0]["total"], "1.11")
        self.assertEqual(report["payment_exceptions"][0]["reason"], "capacity_unavailable")
