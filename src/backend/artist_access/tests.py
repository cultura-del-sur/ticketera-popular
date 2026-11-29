import json
import uuid
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from catalog.models import Event, Performance, SalesStage
from coupons.models import Coupon

from .models import ArtistAssignment
from .services import require_artist_event


class ArtistAccessTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.platform = users.objects.create_superuser("platform", "platform@example.com", "safe-pass-123")
        self.manager = users.objects.create_user("manager", "manager@example.com", "safe-pass-123")
        self.other_manager = users.objects.create_user("other-manager", "other@example.com", "safe-pass-123")
        self.artist = users.objects.create_user("artist", "artist@example.com", "safe-pass-123")
        self.unassigned = users.objects.create_user("unassigned", "unassigned@example.com", "safe-pass-123")
        self.venue = Venue.objects.create(name="El Taller")
        self.other_venue = Venue.objects.create(name="Otra sala")
        access_services.grant_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        access_services.grant_venue_admin(actor=self.platform, user=self.other_manager, venue=self.other_venue)
        self.event = Event.objects.create(venue=self.venue, title="Obra", description="Descripción privada", service_charge="10.00")
        self.secret = Event.objects.create(venue=self.other_venue, title="Evento secreto", description="No revelar")
        self.performance = Performance.objects.create(
            event=self.event, starts_at=timezone.now() + timedelta(days=5), capacity=20, base_price="1000.00",
        )
        SalesStage.objects.create(performance=self.performance, position=0,
                                  opens_at=timezone.now() + timedelta(days=1), price="1000.00", allocation=20)
        Coupon.objects.create(event=self.event, code="ARTISTA", kind="percent", value=1000, max_ticket_uses=5)
        self.manage_url = f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/artist-access/"
        self.artist_list = "/api/v1/artists/events/"
        self.artist_detail = f"{self.artist_list}{self.event.id}/"

    def login(self, user, venue=None):
        self.client.force_login(user)
        session = self.client.session
        if venue:
            session["active_venue_id"] = str(venue.id)
        else:
            session.pop("active_venue_id", None)
        session.save()

    def post(self, path, data):
        return self.client.post(path, data=json.dumps(data), content_type="application/json")

    def test_grant_read_only_configuration_and_revoke_on_next_request(self):
        self.login(self.manager, self.venue)
        granted = self.post(self.manage_url, {"username": self.artist.username})
        self.assertEqual(granted.status_code, 201)
        assignment_id = granted.json()["id"]
        self.assertEqual(len(self.client.get(self.manage_url).json()), 1)
        self.login(self.artist)
        self.assertEqual([row["id"] for row in self.client.get(self.artist_list).json()], [str(self.event.id)])
        detail = self.client.get(self.artist_detail)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["title"], "Obra")
        self.assertTrue(detail.json()["read_only"])
        self.assertEqual(detail.json()["performances"][0]["stages"][0]["allocation"], 20)
        self.assertEqual(detail.json()["coupons"][0]["code"], "ARTISTA")
        self.assertEqual(require_artist_event(user=self.artist, event_id=self.event.id), self.event)
        self.login(self.manager, self.venue)
        revoked = self.post(f"{self.manage_url}{assignment_id}/revoke/", {})
        self.assertEqual(revoked.status_code, 200)
        self.assertFalse(revoked.json()["active"])
        self.assertEqual(self.client.get(self.manage_url).json(), [])
        self.login(self.artist)
        self.assertEqual(self.client.get(self.artist_list).json(), [])
        self.assertEqual(self.client.get(self.artist_detail).status_code, 403)
        self.assertEqual(ArtistAssignment.objects.count(), 1)

    def test_regrant_is_idempotent_and_reuses_assignment(self):
        self.login(self.manager, self.venue)
        first = self.post(self.manage_url, {"username": self.artist.username}).json()
        second = self.post(self.manage_url, {"username": self.artist.username}).json()
        self.assertEqual(first["id"], second["id"])
        self.post(f"{self.manage_url}{first['id']}/revoke/", {})
        third = self.post(self.manage_url, {"username": self.artist.username}).json()
        self.assertEqual(first["id"], third["id"])
        self.assertTrue(third["active"])
        self.assertEqual(ArtistAssignment.objects.count(), 1)

    def test_other_venue_admin_and_invalid_user_cannot_assign(self):
        self.login(self.other_manager, self.other_venue)
        self.assertEqual(self.post(self.manage_url, {"username": "artist"}).status_code, 403)
        self.assertEqual(self.client.get(self.manage_url).status_code, 403)
        self.login(self.manager, self.venue)
        invalid = self.post(self.manage_url, {"username": "missing"})
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("username", invalid.json()["fields"])
        self.assertFalse(ArtistAssignment.objects.exists())

    def test_unassigned_unknown_and_other_event_have_same_denial(self):
        self.login(self.artist)
        self.assertEqual(self.client.get(self.artist_list).json(), [])
        unknown = self.client.get(f"{self.artist_list}{uuid.uuid4()}/")
        secret = self.client.get(f"{self.artist_list}{self.secret.id}/")
        local = self.client.get(self.artist_detail)
        self.assertEqual(unknown.status_code, 403)
        self.assertEqual(unknown.json(), secret.json())
        self.assertEqual(unknown.json(), local.json())
        self.assertNotIn("Evento secreto", str(secret.json()))

    def test_artist_cannot_write_existing_admin_routes(self):
        self.login(self.manager, self.venue)
        self.post(self.manage_url, {"username": self.artist.username})
        self.login(self.artist)
        base = f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/"
        attempts = [
            self.client.patch(base, data=json.dumps({"title": "Cambiada"}), content_type="application/json"),
            self.post(f"{base}performances/", {"starts_at_local": "2026-12-20T20:00", "capacity": 1, "base_price": "0.01"}),
            self.client.put(f"{base}performances/{self.performance.id}/sales-stages/", data="{}", content_type="application/json"),
            self.post(f"{base}coupons/", {"code": "NO", "kind": "percent", "value": 1000, "max_ticket_uses": 1}),
            self.post(self.manage_url, {"username": self.unassigned.username}),
        ]
        self.assertTrue(all(response.status_code == 403 for response in attempts))
        self.event.refresh_from_db()
        self.assertEqual(self.event.title, "Obra")
        self.assertFalse(ArtistAssignment.objects.filter(user=self.unassigned).exists())
