import json
import uuid

from django.contrib.auth import get_user_model
from django.test import TestCase

from access import services as access_services
from access.models import Venue

from . import services
from .models import Event, EventArtist, EventImage


class EventManagementTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.platform = users.objects.create_superuser("platform", "platform@example.com", "safe-pass-123")
        self.manager = users.objects.create_user("manager", "manager@example.com", "safe-pass-123")
        self.other = users.objects.create_user("other", "other@example.com", "safe-pass-123")
        self.venue = Venue.objects.create(name="El Taller")
        self.other_venue = Venue.objects.create(name="Otra sala")
        access_services.grant_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        access_services.grant_venue_admin(actor=self.platform, user=self.other, venue=self.other_venue)
        self.payload = {
            "title": "Noche de música",
            "description": "Encuentro en El Taller",
            "artists": [{"name": "Lula", "email": "lula@example.com"}, {"name": "Banda Sur", "email": ""}],
            "images": [{"url": "https://example.com/cartel.jpg", "alt": "Cartel de la noche"}],
            "fee_kind": "percent",
            "fee_value": 1000,
        }
        self.list_url = f"/api/v1/venues/{self.venue.id}/events/"

    def login(self, user, venue):
        self.client.force_login(user)
        session = self.client.session
        session["active_venue_id"] = str(venue.id)
        session.save()

    def post(self, url, payload):
        return self.client.post(url, data=json.dumps(payload), content_type="application/json")

    def patch(self, url, payload):
        return self.client.patch(url, data=json.dumps(payload), content_type="application/json")

    def test_create_draft_with_artists_images_and_separate_fee(self):
        self.login(self.manager, self.venue)
        response = self.post(self.list_url, self.payload)
        self.assertEqual(response.status_code, 201)
        result = response.json()
        self.assertEqual(result["venue_id"], str(self.venue.id))
        self.assertEqual(result["status"], "draft")
        self.assertEqual(result["fee_kind"], "percent")
        self.assertEqual(result["fee_value"], 1000)
        self.assertEqual(result["artists"], self.payload["artists"])
        self.assertEqual(result["images"], self.payload["images"])
        self.assertEqual(Event.objects.count(), 1)
        self.assertEqual(EventArtist.objects.count(), 2)
        self.assertEqual(EventImage.objects.count(), 1)

    def test_update_and_deactivate_reflect_on_authorized_read(self):
        event = services.save_event(actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id, data=self.payload)
        self.login(self.manager, self.venue)
        detail = f"{self.list_url}{event.id}/"
        response = self.patch(detail, {
            "title": "Nueva noche", "is_active": False,
            "fee_kind": "fixed", "fee_value": 25000,
            "artists": [{"name": "Lula", "email": "nuevo@example.com"}],
        })
        self.assertEqual(response.status_code, 200)
        result = self.client.get(detail).json()
        self.assertEqual(result["title"], "Nueva noche")
        self.assertFalse(result["is_active"])
        self.assertEqual(result["status"], "hidden")
        self.assertEqual(result["fee_value"], 25000)
        self.assertEqual(result["artists"], [{"name": "Lula", "email": "nuevo@example.com"}])
        self.assertEqual(result["images"], self.payload["images"])

    def test_other_venue_and_unknown_event_have_same_denial(self):
        event = services.save_event(actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id, data=self.payload)
        self.login(self.other, self.other_venue)
        other_detail = f"/api/v1/venues/{self.other_venue.id}/events/{event.id}/"
        unknown_detail = f"/api/v1/venues/{self.other_venue.id}/events/{uuid.uuid4()}/"
        response = self.patch(other_detail, {"title": "Robado"})
        unknown = self.patch(unknown_detail, {"title": "Robado"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json(), unknown.json())
        self.assertEqual(self.client.get(other_detail).status_code, 403)
        self.assertEqual(self.client.get(self.list_url).status_code, 403)
        self.assertEqual(Event.objects.get(pk=event.pk).title, self.payload["title"])

    def test_invalid_fields_do_not_replace_saved_data(self):
        event = services.save_event(actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id, data=self.payload)
        self.login(self.manager, self.venue)
        detail = f"{self.list_url}{event.id}/"
        response = self.patch(detail, {
            "title": "", "fee_kind": "percent", "fee_value": 12000,
            "artists": [{"name": "", "email": "bad"}],
            "images": [{"url": "broken", "alt": ""}],
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "invalid_request")
        self.assertEqual(set(response.json()["fields"]), {
            "title", "fee_value", "artists.0.name", "artists.0.email", "images.0.url", "images.0.alt",
        })
        event.refresh_from_db()
        self.assertEqual(event.title, self.payload["title"])
        self.assertEqual(event.fee_value, 1000)
        self.assertEqual(event.artists.count(), 2)
        self.assertEqual(event.images.count(), 1)

    def test_revocation_is_checked_on_next_event_request(self):
        event = services.save_event(actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id, data=self.payload)
        self.login(self.manager, self.venue)
        self.assertEqual(self.client.get(f"{self.list_url}{event.id}/").status_code, 200)
        access_services.revoke_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        response = self.client.get(f"{self.list_url}{event.id}/")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "access_denied")

    def test_service_itself_enforces_scope_and_validation(self):
        with self.assertRaises(access_services.AccessDenied):
            services.save_event(actor=self.other, venue_id=self.venue.id, active_venue_id=self.other_venue.id, data=self.payload)
        with self.assertRaises(services.EventValidationError):
            services.save_event(actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id, data={**self.payload, "artists": []})
        self.assertFalse(Event.objects.exists())

    def test_assigned_but_inactive_venue_is_denied_by_service_and_api(self):
        access_services.grant_venue_admin(actor=self.platform, user=self.manager, venue=self.other_venue)
        with self.assertRaises(access_services.AccessDenied):
            services.save_event(
                actor=self.manager, venue_id=self.other_venue.id,
                active_venue_id=self.venue.id, data=self.payload,
            )
        self.login(self.manager, self.venue)
        response = self.post(f"/api/v1/venues/{self.other_venue.id}/events/", self.payload)
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Event.objects.exists())
