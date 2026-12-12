import json
import uuid
from datetime import datetime, timedelta, timezone as dt_timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from access import services as access_services
from access.models import Venue

from . import performances, publication, services
from .models import Performance


class PublicationTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.platform = users.objects.create_superuser("platform_pub", "platform@example.com", "safe-pass-123")
        self.manager = users.objects.create_user("manager_pub", "manager@example.com", "safe-pass-123")
        self.other = users.objects.create_user("other_pub", "other@example.com", "safe-pass-123")
        self.venue = Venue.objects.create(name="El Taller")
        self.other_venue = Venue.objects.create(name="Otra sala")
        access_services.grant_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        access_services.grant_venue_admin(actor=self.platform, user=self.other, venue=self.other_venue)
        self.event = services.save_event(
            actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id,
            data={
                "title": "Noche privada", "description": "Descripción actual",
                "artists": [{"name": "Lula", "email": "contacto@example.com"}],
            },
        )
        self.performance = performances.save_performance(
            actor=self.manager, venue_id=self.venue.id, event_id=self.event.id,
            active_venue_id=self.venue.id,
            data={"starts_at_local": "2027-01-01T21:00", "capacity": 20, "base_price": "1000.00"},
        )
        self.event_url = f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/"
        self.preview_url = f"{self.event_url}preview/"
        self.event_publication_url = f"{self.event_url}publication/"
        self.performance_publication_url = f"{self.event_url}performances/{self.performance.id}/publication/"
        self.public_url = f"/api/v1/public/venues/{self.venue.id}/events/{self.event.id}/"
        self.login(self.manager, self.venue)

    def login(self, user, venue):
        self.client.force_login(user)
        session = self.client.session
        session["active_venue_id"] = str(venue.id)
        session.save()

    def post(self, url, body):
        return self.client.post(url, data=json.dumps(body), content_type="application/json")

    def test_preview_marks_which_performances_are_upcoming(self):
        past = Performance.objects.create(
            event=self.event, starts_at=timezone.now() - timedelta(days=2), capacity=20, base_price="1000.00",
        )
        performances_by_id = {item["id"]: item for item in self.client.get(self.preview_url).json()["performances"]}
        self.assertFalse(performances_by_id[str(past.id)]["upcoming"])
        self.assertTrue(performances_by_id[str(self.performance.id)]["upcoming"])

    def test_preview_is_private_and_public_direct_link_hides_draft(self):
        response = self.client.get(self.preview_url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["private"])
        self.assertEqual(response.json()["status"], "draft")
        self.assertEqual(response.json()["performances"][0]["status"], "draft")
        self.assertEqual(self.client.get(self.public_url).status_code, 404)
        self.assertEqual(self.client.get(f"/api/v1/public/venues/{self.venue.id}/events/").json(), [])
        self.client.logout()
        self.assertEqual(self.client.get(self.preview_url).status_code, 403)
        self.login(self.other, self.other_venue)
        denied = self.client.get(self.preview_url)
        unknown = self.client.get(f"/api/v1/venues/{self.venue.id}/events/{uuid.uuid4()}/preview/")
        self.assertEqual(denied.status_code, 403)
        self.assertEqual(denied.json(), unknown.json())

    def test_event_and_performance_have_independent_effective_states(self):
        with patch("catalog.publication.timezone.now", return_value=datetime(2026, 11, 26, tzinfo=dt_timezone.utc)):
            scheduled = self.post(self.event_publication_url, {
                "action": "publish", "publish_at_local": "2026-12-01T12:00",
            })
            self.assertEqual(scheduled.status_code, 200)
            self.assertEqual(scheduled.json()["publication_status"]["state"], "scheduled")
            self.assertEqual(scheduled.json()["publication_status"]["effective_at"], "2026-12-01T15:00:00Z")
            performance = self.post(self.performance_publication_url, {"action": "publish"})
            self.assertEqual(performance.status_code, 200)
            self.assertEqual(performance.json()["status"], "hidden")
            self.assertEqual(performance.json()["publication_status"]["blocked_by"], "event")
            self.assertEqual(self.client.get(self.public_url).status_code, 404)
        with patch("catalog.publication.timezone.now", return_value=datetime(2026, 12, 2, tzinfo=dt_timezone.utc)):
            detail = self.client.get(self.public_url)
            self.assertEqual(detail.status_code, 200)
            self.assertEqual(detail["Cache-Control"], "no-store")
            self.assertEqual(detail.json()["performances"][0]["availability"]["state"], "available")
            self.assertNotIn("email", str(detail.json()))
            self.assertEqual(self.client.get(self.preview_url).json()["status"], "public")

    def test_invalid_publication_requests_name_despublicar(self):
        malformed = self.post(self.event_publication_url, {"action": []})
        self.assertEqual(malformed.status_code, 400)
        self.assertEqual(malformed.json()["fields"]["action"], "Elegí publicar o despublicar.")
        dated_hide = self.post(self.performance_publication_url, {
            "action": "hide", "publish_at": "2026-12-01T12:00:00Z",
        })
        self.assertEqual(dated_hide.status_code, 400)
        self.assertEqual(dated_hide.json()["fields"]["publish_at"], "Despublicar no lleva fecha de publicación.")

    def test_performance_publish_allows_no_opening_and_validates_scheduled_time(self):
        no_opening = self.post(self.performance_publication_url, {"action": "publish"})
        self.assertEqual(no_opening.status_code, 200)
        bad_time = self.post(self.performance_publication_url, {
            "action": "publish", "publish_at": "2020-01-01T12:00:00Z",
        })
        self.assertEqual(bad_time.status_code, 400)
        self.assertIn("publish_at", bad_time.json()["fields"])
        self.assertEqual(self.client.get(self.public_url).status_code, 404)
        unknown = self.client.get(f"/api/v1/public/venues/{self.venue.id}/events/{uuid.uuid4()}/")
        self.assertEqual(unknown.status_code, 404)
        self.assertEqual(self.client.get(self.public_url).json(), unknown.json())

    def test_hide_and_deactivate_block_public_without_rewriting_draft(self):
        self.assertEqual(self.post(self.event_publication_url, {"action": "publish"}).status_code, 200)
        self.assertEqual(self.post(self.performance_publication_url, {"action": "publish"}).status_code, 200)
        self.assertEqual(self.client.get(self.public_url).status_code, 200)
        hidden = self.post(self.event_publication_url, {"action": "hide"})
        self.assertEqual(hidden.json()["status"], "hidden")
        self.assertIsNotNone(hidden.json()["publication_status"]["effective_at"])
        self.assertEqual(self.client.get(self.public_url).status_code, 404)
        self.assertEqual(self.post(self.event_publication_url, {"action": "publish"}).status_code, 200)
        self.assertEqual(self.client.get(self.public_url).status_code, 200)
        self.assertEqual(self.client.patch(
            self.event_url, data=json.dumps({"is_active": False}), content_type="application/json",
        ).status_code, 200)
        self.assertEqual(self.client.get(self.public_url).status_code, 404)

    def test_public_availability_requires_both_publication_times(self):
        availability_url = f"/api/v1/public/performances/{self.performance.id}/availability/"
        with patch("catalog.publication.timezone.now", return_value=datetime(2026, 12, 1, tzinfo=dt_timezone.utc)):
            self.post(self.event_publication_url, {"action": "publish"})
            scheduled = self.post(self.performance_publication_url, {
                "action": "publish", "publish_at_local": "2026-12-10T12:00",
            })
            self.assertEqual(scheduled.status_code, 200)
            self.assertEqual(self.client.get(availability_url).status_code, 404)
        with patch("catalog.publication.timezone.now", return_value=datetime(2026, 12, 11, tzinfo=dt_timezone.utc)):
            self.assertEqual(self.client.get(availability_url).status_code, 200)

    def test_service_denies_other_venue_publication(self):
        with self.assertRaises(access_services.AccessDenied):
            publication.set_event_publication(
                actor=self.other, venue_id=self.venue.id, event_id=self.event.id,
                active_venue_id=self.other_venue.id, data={"action": "publish"},
            )
