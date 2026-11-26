import json

from django.contrib.auth import get_user_model
from django.test import TestCase

from access import services as access_services
from access.models import Venue

from . import performances, services
from .models import Performance


class PerformanceManagementTests(TestCase):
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
                "default_price_minor": 125000, "max_tickets_per_order": 4,
            },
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

    def test_prefill_is_snapshotted_and_venue_local_time_is_explicit(self):
        response = self.post(self.list_url, {"starts_at_local": "2026-12-05T21:30", "capacity": 100})
        self.assertEqual(response.status_code, 201)
        item = response.json()
        self.assertEqual(item["base_price_minor"], 125000)
        self.assertEqual(item["starts_at"], "2026-12-06T00:30:00Z")
        self.assertEqual(item["starts_at_local"], "2026-12-05T21:30")
        self.assertEqual(item["venue_timezone"], "America/Argentina/Buenos_Aires")
        self.assertEqual(item["status"], "draft")
        detail = f"{self.list_url}{item['id']}/"
        change_default = self.patch(
            f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/",
            {"default_price_minor": 200000},
        )
        self.assertEqual(change_default.status_code, 200)
        self.assertEqual(self.client.get(detail).json()["base_price_minor"], 125000)

    def test_new_performance_of_published_event_starts_private(self):
        self.event.status = "public"
        self.event.save(update_fields=["status"])
        response = self.post(self.list_url, {
            "starts_at_local": "2026-12-06T22:00", "capacity": 50, "base_price_minor": 90000,
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["status"], "draft")
        self.assertEqual(self.client.get(self.list_url).json()[0]["status"], "draft")

    def test_invalid_capacity_price_limit_and_time_are_field_errors(self):
        response = self.post(self.list_url, {
            "starts_at_local": "2026-12-05T21:30", "capacity": 3, "base_price_minor": 0,
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()["fields"]), {"capacity", "base_price_minor"})
        self.assertFalse(Performance.objects.exists())
        response = self.post(self.list_url, {
            "starts_at_local": "2026-02-30T21:30", "capacity": 30,
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn("starts_at_local", response.json()["fields"])
        bad_limit = self.patch(
            f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/",
            {"max_tickets_per_order": 0},
        )
        self.assertEqual(bad_limit.status_code, 400)
        self.assertIn("max_tickets_per_order", bad_limit.json()["fields"])

    def test_event_limit_cannot_exceed_existing_performance_capacity(self):
        created = self.post(self.list_url, {"starts_at_local": "2026-12-05T21:30", "capacity": 5})
        self.assertEqual(created.status_code, 201)
        response = self.patch(
            f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/",
            {"max_tickets_per_order": 6},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("max_tickets_per_order", response.json()["fields"])
        self.event.refresh_from_db()
        self.assertEqual(self.event.max_tickets_per_order, 4)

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
