import json
import uuid

from django.contrib.auth import get_user_model
from django.test import TestCase

from access import services as access_services
from access.models import Venue
from platform_config.models import ConfigEntry

from . import performances, services
from .models import Event, EventArtist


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
            "service_charge": "125.00",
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

    def test_create_draft_with_artists_and_fixed_charge(self):
        self.login(self.manager, self.venue)
        response = self.post(self.list_url, self.payload)
        self.assertEqual(response.status_code, 201)
        result = response.json()
        self.assertEqual(result["venue_id"], str(self.venue.id))
        self.assertEqual(result["status"], "draft")
        self.assertEqual(result["service_charge"], "125.00")
        self.assertEqual(result["artists"], self.payload["artists"])
        self.assertIsNone(result["image"])
        self.assertEqual(Event.objects.count(), 1)
        self.assertEqual(EventArtist.objects.count(), 2)

    def test_create_without_artists_then_add_them_later(self):
        self.login(self.manager, self.venue)
        response = self.post(self.list_url, {**self.payload, "artists": []})
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["artists"], [])
        self.assertEqual(EventArtist.objects.count(), 0)
        detail = f"{self.list_url}{response.json()['id']}/"
        self.assertEqual(self.client.get(detail).json()["artists"], [])
        self.assertEqual(self.client.get(f"{detail}preview/").json()["artists"], [])

        added = [{"name": "Lula", "email": ""}]
        response = self.patch(detail, {"artists": added})
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["artists"], added)
        self.assertEqual(self.client.get(detail).json()["artists"], added)
        self.assertEqual(EventArtist.objects.count(), 1)

    def test_added_artist_requires_name_but_not_email(self):
        self.login(self.manager, self.venue)
        response = self.post(self.list_url, {**self.payload, "artists": [{"name": "", "email": ""}]})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()["fields"]), {"artists.0.name"})
        self.assertFalse(Event.objects.exists())
        response = self.post(self.list_url, {**self.payload, "artists": [{"name": "Lula", "email": "bad"}]})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()["fields"]), {"artists.0.email"})
        self.assertFalse(Event.objects.exists())

    def test_default_is_shown_before_create_and_snapshotted_on_each_event(self):
        self.login(self.manager, self.venue)
        defaults = self.client.get(f"{self.list_url}defaults/")
        self.assertEqual(defaults.status_code, 200)
        self.assertEqual(defaults.json(), {"service_charge": "1000.00", "max_tickets_per_order": 6})
        self.assertEqual(defaults["Cache-Control"], "no-store")
        without_charge = {key: value for key, value in self.payload.items() if key != "service_charge"}
        first = self.post(self.list_url, without_charge)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.json()["service_charge"], "1000.00")
        ConfigEntry.objects.filter(key="DEFAULT_SERVICE_CHARGE").update(value="250.00")
        self.assertEqual(self.client.get(f"{self.list_url}defaults/").json()["service_charge"], "250.00")
        second = self.post(self.list_url, without_charge)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(second.json()["service_charge"], "250.00")
        detail = f"{self.list_url}{first.json()['id']}/"
        self.assertEqual(self.patch(detail, {"title": "Nuevo título"}).json()["service_charge"], "1000.00")

    def test_defaults_endpoint_obeys_venue_access(self):
        self.login(self.other, self.other_venue)
        self.assertEqual(self.client.get(f"{self.list_url}defaults/").status_code, 403)

    def test_update_and_deactivate_reflect_on_authorized_read(self):
        event = services.save_event(actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id, data=self.payload)
        self.login(self.manager, self.venue)
        detail = f"{self.list_url}{event.id}/"
        response = self.patch(detail, {
            "title": "Nueva noche", "is_active": False,
            "service_charge": "250.00",
            "artists": [{"name": "Lula", "email": "nuevo@example.com"}],
        })
        self.assertEqual(response.status_code, 200)
        result = self.client.get(detail).json()
        self.assertEqual(result["title"], "Nueva noche")
        self.assertFalse(result["is_active"])
        self.assertEqual(result["status"], "hidden")
        self.assertEqual(result["service_charge"], "250.00")
        self.assertEqual(result["artists"], [{"name": "Lula", "email": "nuevo@example.com"}])
        self.assertIsNone(result["image"])

    def test_charge_requires_an_explicit_decimal_string(self):
        event = services.save_event(actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id, data=self.payload)
        self.login(self.manager, self.venue)
        detail = f"{self.list_url}{event.id}/"
        for changes, field in (({"service_charge": 25000}, "service_charge"), ({"fee_kind": "percent"}, "fee_kind"), ({"fee_value": "250.00"}, "fee_value")):
            with self.subTest(changes=changes):
                response = self.patch(detail, changes)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.json()["fields"])
        self.assertEqual(self.client.get(detail).json()["service_charge"], "125.00")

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
            "title": "", "service_charge": "-0.01",
            "artists": [{"name": "", "email": "bad"}],
            "images": [{"url": "broken", "alt": ""}],
        })
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "invalid_request")
        self.assertEqual(set(response.json()["fields"]), {
            "title", "service_charge", "artists.0.name", "artists.0.email", "images",
        })
        event.refresh_from_db()
        self.assertEqual(event.title, self.payload["title"])
        self.assertEqual(event.service_charge, 125)
        self.assertEqual(event.artists.count(), 2)
        self.assertFalse(event.image)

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
            services.save_event(actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id, data={**self.payload, "artists": ""})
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


class EventEditTests(TestCase):
    """Bug 6.20: editing an event saves, or names the failing field."""

    EDITABLE = ("title", "description", "service_charge", "default_price", "artists", "is_active")

    def setUp(self):
        users = get_user_model()
        platform = users.objects.create_superuser("platform3", "platform3@example.com", "safe-pass-123")
        self.manager = users.objects.create_user("manager3", "manager3@example.com", "safe-pass-123")
        self.venue = Venue.objects.create(name="El Taller", timezone="America/Argentina/Buenos_Aires")
        access_services.grant_venue_admin(actor=platform, user=self.manager, venue=self.venue)
        self.event = services.save_event(
            actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id,
            data={
                "title": "Noche de música", "description": "Encuentro en El Taller",
                "artists": [{"name": "Lula", "email": "lula@example.com"}],
                "service_charge": "250.00", "default_price": "5000.00", },
        )
        self.performance = performances.save_performance(
            actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id, event_id=self.event.id,
            data={"starts_at_local": "2026-12-20T21:00", "capacity": 80, "base_price": "5000.00"},
        )
        self.url = f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/"
        self.preview_url = f"{self.url}preview/"
        self.client.force_login(self.manager)
        session = self.client.session
        session["active_venue_id"] = str(self.venue.id)
        session.save()

    def patch(self, body):
        return self.client.patch(self.url, data=json.dumps(body), content_type="application/json")

    def editable(self, **changes):
        read = self.client.get(self.preview_url).json()
        body = {key: read[key] for key in self.EDITABLE if key in read}
        body.update(changes)
        return body

    def performance_state(self):
        self.performance.refresh_from_db()
        return (self.performance.starts_at, self.performance.capacity, self.performance.base_price, self.performance.status)

    def test_event_api_has_no_order_limit_field(self):
        read = self.client.get(self.preview_url).json()
        self.assertNotIn("max_tickets_per_order", read)
        rejected = self.patch({"max_tickets_per_order": 7})
        self.assertEqual(rejected.status_code, 400)
        self.assertIn("max_tickets_per_order", rejected.json()["fields"])

    def test_echoing_the_preview_body_names_every_read_only_key(self):
        read = self.client.get(self.preview_url).json()
        response = self.patch({**read, "title": "Noche de música II"})
        self.assertEqual(response.status_code, 400)
        rejected = set(response.json()["fields"])
        self.assertTrue(rejected)
        self.assertFalse(rejected & set(self.EDITABLE), rejected)
        self.assertTrue({"id", "status", "publication_status", "performances"} <= rejected, rejected)
        self.event.refresh_from_db()
        self.assertEqual(self.event.title, "Noche de música")

    def test_the_editable_body_saves_each_change_alone_and_together(self):
        before = self.client.get(self.preview_url).json()["publication_status"]
        performance = self.performance_state()
        for changes in (
            {"title": "Noche de música II"},
            {"description": "Otra descripción"},
            {"service_charge": "100.00"},
            {"default_price": "6500.00"},
            {"default_price": None},
            {"artists": [{"name": "Lula", "email": ""}, {"name": "Banda Sur", "email": "banda@example.com"}]},
            {
                "title": "Todo junto", "description": "Todo cambia", "service_charge": "300.00",
                "default_price": "7000.00", "artists": [{"name": "Sola", "email": ""}],
            },
        ):
            with self.subTest(changes=changes):
                response = self.patch(self.editable(**changes))
                self.assertEqual(response.status_code, 200, response.content)
                reloaded = self.client.get(self.preview_url).json()
                for key, value in changes.items():
                    self.assertEqual(reloaded[key], value)
                self.assertEqual(reloaded["publication_status"], before)
                self.assertEqual(len(reloaded["performances"]), 1)
                self.assertEqual(self.performance_state(), performance)

    def test_each_invalid_edit_is_a_field_error_and_saves_nothing(self):
        saved = self.editable()
        for changes, field in (
            ({"title": ""}, "title"),
            ({"title": "   "}, "title"),
            ({"description": ""}, "description"),
            ({"artists": [{"name": "", "email": ""}]}, "artists.0.name"),
            ({"artists": [{"name": "Lula", "email": "no-es-correo"}]}, "artists.0.email"),
            ({"artists": ""}, "artists"),
            ({"images": [{"url": "no-es-url", "alt": "Cartel"}]}, "images"),
            ({"service_charge": "-0.01"}, "service_charge"),
            ({"service_charge": "10000000000.00"}, "service_charge"),
            ({"default_price": "0.00"}, "default_price"),
            ({"default_price": "-1.00"}, "default_price"),
            ({"is_active": "si"}, "is_active"),
        ):
            with self.subTest(changes=changes):
                response = self.patch(self.editable(**changes))
                self.assertEqual(response.status_code, 400)
                self.assertEqual(set(response.json()["fields"]), {field})
                self.assertTrue(response.json()["fields"][field])
                self.assertEqual(self.editable(), saved)
