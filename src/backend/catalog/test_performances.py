import json
import uuid
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from checkout.models import Order

from . import performances, services
from .models import Performance


class PerformanceTestBase(TestCase):
    def setUp(self):
        users = get_user_model()
        self.platform = users.objects.create_superuser("platform2", "platform2@example.com", "safe-pass-123")
        self.manager = users.objects.create_user("manager2", "manager2@example.com", "safe-pass-123")
        self.other = users.objects.create_user("other2", "other2@example.com", "safe-pass-123")
        self.venue = Venue.objects.create(name="El Taller", timezone="America/Argentina/Buenos_Aires")
        self.other_venue = Venue.objects.create(name="Otra sala")
        access_services.grant_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        access_services.grant_venue_admin(actor=self.platform, user=self.other, venue=self.other_venue)
        self.event = services.save_event(
            actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id,
            data={
                "title": "Noche de música", "description": "Una noche en El Taller",
                "artists": [{"name": "Lula"}], "images": [],
                "default_price": "1250.00", },
        )
        self.list_url = f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/performances/"
        self.login(self.manager, self.venue)

    def login(self, user, venue):
        self.client.force_login(user)
        session = self.client.session
        session["active_venue_id"] = str(venue.id)
        session.save()

    def post(self, url, body):
        return self.client.post(url, data=json.dumps(body), content_type="application/json")

    def patch(self, url, body):
        return self.client.patch(url, data=json.dumps(body), content_type="application/json")


class PerformanceManagementTests(PerformanceTestBase):
    def test_prefill_is_snapshotted_and_venue_local_time_is_explicit(self):
        response = self.post(self.list_url, {"starts_at_local": "2026-12-05T21:30", "capacity": 100})
        self.assertEqual(response.status_code, 201)
        item = response.json()
        self.assertEqual(item["base_price"], "1250.00")
        self.assertEqual(item["starts_at"], "2026-12-06T00:30:00Z")
        self.assertEqual(item["starts_at_local"], "2026-12-05T21:30")
        self.assertEqual(item["venue_timezone"], "America/Argentina/Buenos_Aires")
        self.assertEqual(item["status"], "draft")
        detail = f"{self.list_url}{item['id']}/"
        change_default = self.patch(
            f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/",
            {"default_price": "2000.00"},
        )
        self.assertEqual(change_default.status_code, 200)
        self.assertEqual(self.client.get(detail).json()["base_price"], "1250.00")

    def test_new_performance_of_published_event_starts_private(self):
        self.event.status = "public"
        self.event.save(update_fields=["status"])
        response = self.post(self.list_url, {
            "starts_at_local": "2026-12-06T22:00", "capacity": 50, "base_price": "900.00",
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["status"], "draft")
        self.assertEqual(self.client.get(self.list_url).json()[0]["status"], "draft")

    def test_invalid_capacity_price_limit_and_time_are_field_errors(self):
        response = self.post(self.list_url, {
            "starts_at_local": "2026-12-05T21:30", "capacity": 3, "base_price": "0.00",
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()["fields"]), {"capacity", "base_price"})
        self.assertFalse(Performance.objects.exists())
        response = self.post(self.list_url, {
            "starts_at_local": "2026-02-30T21:30", "capacity": 30,
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn("starts_at_local", response.json()["fields"])

    def test_capacity_uses_global_order_limit(self):
        from platform_config.models import ConfigEntry
        ConfigEntry.objects.filter(key="MAX_TICKETS_PER_ORDER").update(value="8")
        rejected = self.post(self.list_url, {"starts_at_local": "2026-12-05T21:30", "capacity": 7})
        self.assertEqual(rejected.status_code, 400)
        self.assertIn("8", rejected.json()["fields"]["capacity"])
        accepted = self.post(self.list_url, {"starts_at_local": "2026-12-05T21:30", "capacity": 8})
        self.assertEqual(accepted.status_code, 201)

    def test_unchanged_capacity_can_be_saved_after_global_limit_rises(self):
        from platform_config.models import ConfigEntry
        created = self.post(self.list_url, {"starts_at_local": "2026-12-05T21:30", "capacity": 6})
        self.assertEqual(created.status_code, 201)
        detail = f"{self.list_url}{created.json()['id']}/"
        ConfigEntry.objects.filter(key="MAX_TICKETS_PER_ORDER").update(value="8")
        updated = self.patch(detail, {"capacity": 6, "base_price": "1300.00"})
        self.assertEqual(updated.status_code, 200, updated.content)
        rejected = self.patch(detail, {"capacity": 7})
        self.assertEqual(rejected.status_code, 400)
        self.assertIn("8", rejected.json()["fields"]["capacity"])

    def test_unauthorized_venue_and_performance_are_denied_in_service_and_api(self):
        performance = performances.save_performance(
            actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id,
            event_id=self.event.id, data={"starts_at_local": "2026-12-05T21:30", "capacity": 20},
        )
        self.login(self.other, self.other_venue)
        response = self.client.get(f"{self.list_url}{performance.id}/")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "access_denied")
        with self.assertRaises(access_services.AccessDenied):
            performances.save_performance(
                actor=self.other, venue_id=self.venue.id, active_venue_id=self.other_venue.id,
                event_id=self.event.id, performance_id=performance.id, data={"capacity": 30},
            )

    def test_ambiguous_and_nonexistent_local_times_are_rejected(self):
        self.venue.timezone = "America/New_York"
        self.venue.save(update_fields=["timezone"])
        for local_time in ("2026-03-08T02:30", "2026-11-01T01:30"):
            response = self.post(self.list_url, {"starts_at_local": local_time, "capacity": 20})
            self.assertEqual(response.status_code, 400)
            self.assertIn("starts_at_local", response.json()["fields"])
        self.assertFalse(Performance.objects.exists())


class PerformanceEditTests(PerformanceTestBase):
    """Story 6.1: editing a performance saves, or names the failing field."""

    def setUp(self):
        super().setUp()
        self.performance = performances.save_performance(
            actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id, event_id=self.event.id,
            data={"starts_at_local": "2026-12-20T21:00", "capacity": 80, "base_price": "5000.00"},
        )
        self.sibling = performances.save_performance(
            actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id, event_id=self.event.id,
            data={"starts_at_local": "2026-12-21T21:00", "capacity": 40, "base_price": "3000.00"},
        )
        self.url = f"{self.list_url}{self.performance.id}/"

    def editable(self, **changes):
        body = {key: self.client.get(self.url).json()[key] for key in ("starts_at_local", "sales_open_at_local", "capacity", "base_price")}
        body.update(changes)
        return body

    def test_echoing_the_read_body_names_every_read_only_key(self):
        read = self.client.get(self.url).json()
        response = self.patch(self.url, {**read, "capacity": 90})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            set(response.json()["fields"]),
            {"id", "event_id", "starts_at", "sales_open_at", "status", "venue_timezone", "publication_status"},
        )
        self.performance.refresh_from_db()
        self.assertEqual(self.performance.capacity, 80)

    def test_the_editable_body_saves_each_change_alone_and_together(self):
        before = self.client.get(self.url).json()["publication_status"]
        sibling = (self.sibling.starts_at, self.sibling.capacity, self.sibling.base_price)
        for changes, expected in (
            ({"capacity": 90}, {"capacity": 90}),
            ({"base_price": "6500.00"}, {"base_price": "6500.00"}),
            ({"starts_at_local": "2026-12-22T20:30"}, {"starts_at_local": "2026-12-22T20:30"}),
            (
                {"starts_at_local": "2026-12-23T22:00", "capacity": 120, "base_price": "7000.00"},
                {"starts_at_local": "2026-12-23T22:00", "capacity": 120, "base_price": "7000.00"},
            ),
        ):
            with self.subTest(changes=changes):
                response = self.patch(self.url, self.editable(**changes))
                self.assertEqual(response.status_code, 200, response.content)
                reloaded = self.client.get(self.url).json()
                for key, value in expected.items():
                    self.assertEqual(reloaded[key], value)
                self.assertEqual(reloaded["publication_status"], before)
        self.sibling.refresh_from_db()
        self.assertEqual((self.sibling.starts_at, self.sibling.capacity, self.sibling.base_price), sibling)

    def test_optional_opening_saves_in_utc_and_can_be_cleared(self):
        self.assertIsNone(self.client.get(self.url).json()["sales_open_at"])
        response = self.patch(self.url, {"sales_open_at_local": "2026-12-18T18:00"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["sales_open_at"], "2026-12-18T21:00:00Z")
        self.assertEqual(response.json()["sales_open_at_local"], "2026-12-18T18:00")
        self.patch(self.url, {"capacity": 90})
        self.assertEqual(self.client.get(self.url).json()["sales_open_at_local"], "2026-12-18T18:00")
        response = self.patch(self.url, {"sales_open_at_local": None})
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(self.client.get(self.url).json()["sales_open_at_local"])

    def test_cannot_move_start_before_saved_opening(self):
        opening = "2026-12-18T18:00"
        response = self.patch(self.url, {"sales_open_at_local": opening})
        self.assertEqual(response.status_code, 200)
        response = self.patch(self.url, {"starts_at_local": "2026-12-18T17:59"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()["fields"]), {"sales_open_at_local"})
        saved = self.client.get(self.url).json()
        self.assertEqual(saved["starts_at_local"], "2026-12-20T21:00")
        self.assertEqual(saved["sales_open_at_local"], opening)

    def test_capacity_reduction_counts_only_current_claims(self):
        order = Order.objects.create(
            performance=self.performance, idempotency_key=uuid.uuid4(),
            request_fingerprint="x" * 64, buyer_name="Lula", buyer_email="lula@example.com",
            quantity=7, unit_original_price="5000.00", original_price="35000.00",
            discount="0.00", service_fee="0.00", total="35000.00",
            service_charge="0.00", payment_required=True,
            expires_at=timezone.now() + timedelta(minutes=15),
        )
        response = self.patch(self.url, {"capacity": 6})
        self.assertEqual(response.status_code, 400)
        self.assertIn("capacity", response.json()["fields"])
        self.assertEqual(self.client.get(self.url).json()["capacity"], 80)

        Order.objects.filter(pk=order.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
        response = self.patch(self.url, {"capacity": 6})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["capacity"], 6)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.EXPIRED)

    def test_each_invalid_edit_is_a_field_error_and_saves_nothing(self):
        saved = self.client.get(self.url).json()
        for field, value in (
            ("capacity", 0),
            ("capacity", 3),  # below the event's per-order maximum of 4
            ("capacity", "90"),
            ("base_price", 0),
            ("base_price", -100),
            ("starts_at_local", ""),
            ("starts_at_local", "2026-12-20 21:00"),
            ("starts_at_local", "2026-02-30T21:00"),
            ("sales_open_at_local", "2026-02-30T21:00"),
            ("sales_open_at_local", "9999-12-31T23:59"),
            ("sales_open_at_local", "2026-12-20T21:00"),
            ("sales_open_at_local", "2026-12-20T22:00"),
        ):
            with self.subTest(field=field, value=value):
                response = self.patch(self.url, self.editable(**{field: value}))
                self.assertEqual(response.status_code, 400)
                self.assertEqual(set(response.json()["fields"]), {field})
                self.assertTrue(response.json()["fields"][field])
                reloaded = self.client.get(self.url).json()
                for key in ("starts_at_local", "sales_open_at_local", "capacity", "base_price"):
                    self.assertEqual(reloaded[key], saved[key])
