import json
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from access.models import Venue
from catalog.models import Event, Performance

from .mobile_auth import TOKEN_MAX_AGE
from .models import DoorAssignment


class MobileDoorAuthTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.manager = users.objects.create_user("mobile_manager", "manager@example.com", "safe-pass-123")
        self.worker = users.objects.create_user("mobile_worker", "worker@example.com", "safe-pass-123")
        venue = Venue.objects.create(name="El Taller")
        event = Event.objects.create(venue=venue, title="Concierto", description="En vivo")
        self.performance = Performance.objects.create(
            event=event, starts_at=timezone.now() + timedelta(days=1),
            capacity=20, base_price_minor=10000,
        )
        DoorAssignment.objects.create(user=self.worker, performance=self.performance,
                                      granted_by=self.manager, granted_at=timezone.now())

    def sign_in(self, username="mobile_worker", password="safe-pass-123"):
        return self.client.post("/api/v1/door/mobile-sign-in/",
                                data=json.dumps({"username": username, "password": password}),
                                content_type="application/json")

    def test_bearer_access_to_door_only_and_revocation(self):
        response = self.sign_in()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["expires_in_seconds"], TOKEN_MAX_AGE)
        self.assertEqual(response["Cache-Control"], "no-store")
        token = response.json()["token"]
        list_response = self.client.get("/api/v1/door/performances/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(len(list_response.json()), 1)
        self.assertNotEqual(self.client.get("/api/v1/workspace/", HTTP_AUTHORIZATION=f"Bearer {token}").status_code, 200)
        assignment = DoorAssignment.objects.get(user=self.worker)
        assignment.revoked_at = timezone.now()
        assignment.revoked_by = self.manager
        assignment.save(update_fields=["revoked_at", "revoked_by"])
        denied = self.client.get(f"/api/v1/door/performances/{self.performance.id}/",
                                 HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(denied.status_code, 403)

    def test_invalid_expired_and_deactivated_tokens(self):
        with patch("django.core.signing.time.time", return_value=1000):
            token = self.sign_in().json()["token"]
        with patch("django.core.signing.time.time", return_value=1000 + TOKEN_MAX_AGE + 1):
            expired = self.client.get("/api/v1/door/performances/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertIn(expired.status_code, (401, 403))
        self.assertIn(self.client.get("/api/v1/door/performances/", HTTP_AUTHORIZATION="Bearer bad").status_code, (401, 403))
        fresh = self.sign_in().json()["token"]
        self.worker.is_active = False
        self.worker.save(update_fields=["is_active"])
        self.assertIn(self.client.get("/api/v1/door/performances/", HTTP_AUTHORIZATION=f"Bearer {fresh}").status_code, (401, 403))

    def test_invalid_login_rate_limited_without_token(self):
        for _ in range(5):
            response = self.sign_in(password="wrong")
            self.assertEqual(response.status_code, 400)
            self.assertNotIn("token", response.json())
        limited = self.sign_in(password="wrong")
        self.assertEqual(limited.status_code, 429)
        self.assertNotIn("token", limited.json())
