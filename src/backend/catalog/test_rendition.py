from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from artist_access.models import ArtistAssignment

from .models import Event, Performance


class PerformanceRenditionTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.platform = users.objects.create_superuser("render-platform", "platform@example.com", "pass")
        self.manager = users.objects.create_user("render-manager", "manager@example.com", "pass")
        self.artist = users.objects.create_user("render-artist", "artist@example.com", "pass")
        self.other = users.objects.create_user("render-other", "other@example.com", "pass")
        self.venue = Venue.objects.create(name="El Taller")
        access_services.grant_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        self.event = Event.objects.create(venue=self.venue, title="Obra", description="Teatro")
        self.performance = Performance.objects.create(
            event=self.event, starts_at=timezone.now() - timedelta(days=1),
            capacity=20, base_price_minor=1000,
        )
        ArtistAssignment.objects.create(event=self.event, user=self.artist,
                                        granted_at=timezone.now(), granted_by=self.manager)
        self.url = (f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/"
                    f"performances/{self.performance.id}/rendered/")

    def login(self, user, venue=None):
        self.client.force_login(user)
        session = self.client.session
        if venue:
            session["active_venue_id"] = str(venue.id)
        else:
            session.pop("active_venue_id", None)
        session.save()

    def test_admin_marks_once_and_artist_report_sees_timestamp(self):
        self.login(self.manager, self.venue)
        first = self.client.post(self.url, {"performance_id": str(self.performance.id)})
        second = self.client.post(self.url, {"performance_id": str(self.performance.id)})
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json(), second.json())
        self.performance.refresh_from_db()
        self.assertEqual(self.performance.rendered_by, self.manager)
        self.login(self.artist)
        report = self.client.get(f"/api/v1/artists/events/{self.event.id}/sales/")
        self.assertEqual(report.status_code, 200)
        self.assertEqual(report.json()["performances"][0]["rendered_at"], first.json()["rendered_at"])
        self.assertEqual(self.client.post(self.url, {"performance_id": str(self.performance.id)}).status_code, 403)

    def test_cross_venue_and_wrong_confirmation_do_not_change_state(self):
        self.login(self.other, self.venue)
        self.assertEqual(self.client.post(self.url, {"performance_id": str(self.performance.id)}).status_code, 403)
        self.login(self.manager, self.venue)
        self.assertEqual(self.client.post(self.url, {"performance_id": "another"}).status_code, 403)
        self.performance.refresh_from_db()
        self.assertIsNone(self.performance.rendered_at)

    def test_future_performance_cannot_be_marked_rendered(self):
        self.performance.starts_at = timezone.now() + timedelta(days=1)
        self.performance.save(update_fields=["starts_at"])
        self.login(self.manager, self.venue)
        response = self.client.post(self.url, {"performance_id": str(self.performance.id)})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["code"], "not_started")
        self.performance.refresh_from_db()
        self.assertIsNone(self.performance.rendered_at)

    def test_save_failure_keeps_previous_state(self):
        self.login(self.manager, self.venue)
        with patch("catalog.rendition.Performance.save", side_effect=RuntimeError("database unavailable")):
            with self.assertRaises(RuntimeError):
                self.client.post(self.url, {"performance_id": str(self.performance.id)})
        self.performance.refresh_from_db()
        self.assertIsNone(self.performance.rendered_at)
