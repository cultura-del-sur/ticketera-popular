import json
from datetime import datetime, timezone

from django.contrib.auth import get_user_model
from django.test import TestCase

from access import services as access_services
from access.models import Venue
from catalog.models import Event, Performance

from . import services
from .models import DoorAssignment


class DoorAccessTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.platform = users.objects.create_superuser("door_platform", "platform@example.com", "safe-pass-123")
        self.manager = users.objects.create_user("door_manager", "manager@example.com", "safe-pass-123")
        self.other_manager = users.objects.create_user("other_manager", "other@example.com", "safe-pass-123")
        self.worker = users.objects.create_user("door_worker", "worker@example.com", "safe-pass-123")
        self.other_worker = users.objects.create_user("other_worker", "otherworker@example.com", "safe-pass-123")
        self.venue = Venue.objects.create(name="El Taller", timezone="America/Argentina/Buenos_Aires")
        self.other_venue = Venue.objects.create(name="Otro espacio")
        access_services.grant_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        access_services.grant_venue_admin(actor=self.platform, user=self.other_manager, venue=self.other_venue)
        self.event = Event.objects.create(venue=self.venue, title="Noche de música", description="En vivo")
        self.performance = Performance.objects.create(
            event=self.event, starts_at=datetime(2026, 12, 6, 0, 30, tzinfo=timezone.utc),
            capacity=100, base_price_minor=100000,
        )
        self.unrelated = Performance.objects.create(
            event=Event.objects.create(venue=self.other_venue, title="Otra función", description="Otra"),
            starts_at=datetime(2026, 12, 7, 0, 30, tzinfo=timezone.utc),
            capacity=50, base_price_minor=80000,
        )
        self.assignment_url = f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/performances/{self.performance.id}/door-assignments/"
        self.worker_url = "/api/v1/door/performances/"
        self.login(self.manager, self.venue)

    def login(self, user, venue=None):
        self.client.force_login(user)
        session = self.client.session
        session["active_venue_id"] = str(venue.id) if venue else None
        session.save()

    def post_assignment(self, username):
        return self.client.post(self.assignment_url, data=json.dumps({"username": username}), content_type="application/json")

    def test_assignment_is_scoped_and_lists_local_time_without_buyer_data(self):
        response = self.post_assignment("door_worker")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.post_assignment("door_worker").status_code, 201)
        self.assertEqual(DoorAssignment.objects.count(), 1)
        self.assertEqual(len(self.client.get(self.assignment_url).json()), 1)

        self.login(self.worker)
        workspace = self.client.get(self.worker_url)
        self.assertEqual(workspace.status_code, 200)
        self.assertEqual(len(workspace.json()), 1)
        item = workspace.json()[0]
        self.assertEqual(item["id"], str(self.performance.id))
        self.assertEqual(item["venue"]["name"], "El Taller")
        self.assertEqual(item["starts_at_local"], "2026-12-05T21:30")
        self.assertNotIn("buyer", json.dumps(item).lower())
        self.assertEqual(self.client.get(f"{self.worker_url}{self.performance.id}/").status_code, 200)
        self.assertEqual(self.client.get(f"{self.worker_url}{self.unrelated.id}/").status_code, 403)

        self.login(self.other_worker)
        self.assertEqual(self.client.get(self.worker_url).json(), [])
        self.assertEqual(self.client.get(f"{self.worker_url}{self.performance.id}/").status_code, 403)

    def test_revocation_immediately_denies_direct_access_and_can_reassign(self):
        self.assertEqual(self.post_assignment("door_worker").status_code, 201)
        self.login(self.worker)
        self.assertEqual(self.client.get(f"{self.worker_url}{self.performance.id}/").status_code, 200)

        self.login(self.manager, self.venue)
        revoke_url = f"{self.assignment_url}{self.worker.id}/"
        self.assertEqual(self.client.delete(revoke_url).status_code, 204)
        self.assertEqual(self.client.get(self.assignment_url).json(), [])
        self.login(self.worker)
        self.assertEqual(self.client.get(self.worker_url).json(), [])
        self.assertEqual(self.client.get(f"{self.worker_url}{self.performance.id}/").status_code, 403)
        with self.assertRaises(access_services.AccessDenied):
            services.require_door_performance(actor=self.worker, performance_id=self.performance.id)

        self.login(self.manager, self.venue)
        self.assertEqual(self.post_assignment("door_worker").status_code, 201)
        self.assertEqual(DoorAssignment.objects.count(), 1)
        self.login(self.worker)
        self.assertEqual(self.client.get(f"{self.worker_url}{self.performance.id}/").status_code, 200)

    def test_manager_cannot_assign_outside_selected_venue_and_inactive_worker_is_rejected(self):
        self.login(self.other_manager, self.other_venue)
        self.assertEqual(self.post_assignment("door_worker").status_code, 403)
        self.login(self.manager, self.other_venue)
        self.assertEqual(self.post_assignment("door_worker").status_code, 403)
        self.login(self.manager, self.venue)
        self.worker.is_active = False
        self.worker.save(update_fields=["is_active"])
        self.assertEqual(self.post_assignment("door_worker").status_code, 400)
        self.assertFalse(DoorAssignment.objects.exists())

    def test_worker_cannot_manage_assignments_or_learn_other_performances(self):
        self.login(self.worker)
        self.assertEqual(self.client.get(self.assignment_url).status_code, 403)
        self.assertEqual(self.post_assignment("other_worker").status_code, 403)
        self.assertEqual(self.client.get(f"{self.worker_url}{self.unrelated.id}/").json()["code"], "access_denied")
