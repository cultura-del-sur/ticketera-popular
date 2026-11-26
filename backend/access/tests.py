import json
import uuid

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from . import services
from .models import Venue, VenueMembership


class VenueAccessTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.platform = user_model.objects.create_superuser("platform", "platform@example.com", "pass123strong")
        self.person = user_model.objects.create_user("lula", "lula@example.com", "pass123strong")
        self.other = user_model.objects.create_user("other", "other@example.com", "pass123strong")
        self.venue = Venue.objects.create(name="El Taller")
        self.secret_venue = Venue.objects.create(name="Otro espacio")

    def test_grant_sign_in_list_and_revoke_on_next_request(self):
        membership = services.grant_venue_admin(actor=self.platform, user=self.person, venue=self.venue)
        self.assertTrue(membership.active)
        self.assertEqual(list(services.platform_memberships(actor=self.platform)), [membership])
        client = Client(enforce_csrf_checks=True)
        csrf_response = client.get("/api/v1/session/csrf/")
        token = csrf_response.json()["csrfToken"]
        login_response = client.post(
            "/api/v1/session/login/",
            data=json.dumps({"username": "lula", "password": "pass123strong"}),
            content_type="application/json", HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(login_response.status_code, 200)
        self.assertEqual(client.get("/api/v1/venues/").json()[0]["name"], "El Taller")
        self.assertEqual(client.get(f"/api/v1/venues/{self.venue.id}/").status_code, 200)
        services.revoke_venue_admin(actor=self.platform, user=self.person, venue=self.venue)
        denied = client.get(f"/api/v1/venues/{self.venue.id}/")
        self.assertEqual(denied.status_code, 403)
        self.assertEqual(denied.json()["code"], "access_denied")
        self.assertEqual(client.get("/api/v1/venues/").json(), [])

    def test_other_and_unknown_venues_are_indistinguishable(self):
        services.grant_venue_admin(actor=self.platform, user=self.person, venue=self.venue)
        self.client.force_login(self.person)
        other = self.client.get(f"/api/v1/venues/{self.secret_venue.id}/")
        unknown = self.client.get(f"/api/v1/venues/{uuid.uuid4()}/")
        self.assertEqual(other.status_code, 403)
        self.assertEqual(other.json(), unknown.json())
        self.assertNotIn(self.secret_venue.name, str(other.json()))
        self.assertEqual(self.client.get("/api/v1/venues/not-a-uuid/").status_code, 403)

    def test_non_platform_user_cannot_assign(self):
        with self.assertRaises(services.AccessDenied):
            services.grant_venue_admin(actor=self.other, user=self.person, venue=self.venue)
        with self.assertRaises(services.AccessDenied):
            services.save_venue(actor=self.other, name="Secret", timezone_name="UTC")

    def test_admin_form_uses_services_and_shows_assignment(self):
        self.client.force_login(self.platform)
        add_url = reverse("admin:access_venuemembership_add")
        response = self.client.post(add_url, {"user": self.person.pk, "venue": self.venue.pk, "active": "on", "_save": "Save"})
        self.assertEqual(response.status_code, 302)
        membership = VenueMembership.objects.get(user=self.person, venue=self.venue)
        self.assertTrue(membership.active)
        self.assertContains(self.client.get(reverse("admin:access_venuemembership_changelist")), "El Taller")
        change_url = reverse("admin:access_venuemembership_change", args=[membership.pk])
        response = self.client.post(change_url, {"_save": "Save"})
        self.assertEqual(response.status_code, 302)
        membership.refresh_from_db()
        self.assertFalse(membership.active)
        self.assertEqual(membership.revoked_by, self.platform)

    def test_admin_creates_venue_and_rejects_inactive_new_membership(self):
        self.client.force_login(self.platform)
        response = self.client.post(reverse("admin:access_venue_add"), {
            "name": "Sala Nueva", "timezone": "America/Argentina/Buenos_Aires", "_save": "Save",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Venue.objects.filter(name="Sala Nueva").exists())
        response = self.client.post(reverse("admin:access_venuemembership_add"), {
            "user": self.person.pk, "venue": self.venue.pk, "_save": "Save",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Un acceso nuevo debe estar activo.")
        self.assertFalse(VenueMembership.objects.exists())

    def test_unauthenticated_error_shape(self):
        response = self.client.get("/api/v1/venues/")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "authentication_required")

    def test_session_csrf_and_invalid_json_use_machine_codes(self):
        client = Client(enforce_csrf_checks=True)
        no_csrf = client.post("/api/v1/session/login/", data="{}", content_type="application/json")
        self.assertEqual(no_csrf.status_code, 403)
        self.assertEqual(no_csrf.json()["code"], "csrf_failed")
        token = client.get("/api/v1/session/csrf/").json()["csrfToken"]
        invalid = client.post("/api/v1/session/login/", data="[]", content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(invalid.json()["code"], "invalid_request")
        malformed = client.post("/api/v1/session/login/", data=json.dumps({"username": [], "password": {}}), content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(malformed.status_code, 400)
        self.assertEqual(malformed.json()["code"], "invalid_request")

    def test_active_venue_selection_scopes_subsequent_reads(self):
        services.grant_venue_admin(actor=self.platform, user=self.person, venue=self.venue)
        services.grant_venue_admin(actor=self.platform, user=self.person, venue=self.secret_venue)
        client = Client(enforce_csrf_checks=True)
        token = client.get("/api/v1/session/csrf/").json()["csrfToken"]
        client.post("/api/v1/session/login/", data=json.dumps({
            "username": "lula", "password": "pass123strong",
        }), content_type="application/json", HTTP_X_CSRFTOKEN=token)
        workspace = client.get("/api/v1/workspace/").json()
        self.assertEqual({item["id"] for item in workspace["venues"]}, {
            str(self.venue.id), str(self.secret_venue.id),
        })
        self.assertEqual(workspace["activeVenue"]["id"], str(self.venue.id))
        self.assertEqual(client.get(f"/api/v1/venues/{self.secret_venue.id}/").status_code, 403)
        token = client.cookies["csrftoken"].value
        selection = client.post("/api/v1/workspace/active-venue/", data=json.dumps({
            "venueId": str(self.secret_venue.id),
        }), content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(selection.status_code, 200)
        self.assertEqual(selection.json()["activeVenue"]["id"], str(self.secret_venue.id))
        self.assertEqual(client.get(f"/api/v1/venues/{self.secret_venue.id}/").status_code, 200)
        self.assertEqual(client.get(f"/api/v1/venues/{self.venue.id}/").status_code, 403)

    def test_revoked_active_venue_is_cleared_without_stale_content(self):
        services.grant_venue_admin(actor=self.platform, user=self.person, venue=self.venue)
        self.client.force_login(self.person)
        selected = self.client.post("/api/v1/workspace/active-venue/", {"venueId": str(self.venue.id)})
        self.assertEqual(selected.status_code, 200)
        services.revoke_venue_admin(actor=self.platform, user=self.person, venue=self.venue)
        state = self.client.get("/api/v1/workspace/").json()
        self.assertEqual(state, {"venues": [], "activeVenue": None, "accessLost": True})
        self.assertNotIn("active_venue_id", self.client.session)
        self.assertEqual(self.client.get(f"/api/v1/venues/{self.venue.id}/").status_code, 403)

    def test_empty_workspace_and_inaccessible_selection(self):
        self.client.force_login(self.person)
        self.assertEqual(self.client.get("/api/v1/workspace/").json(), {
            "venues": [], "activeVenue": None, "accessLost": False,
        })
        inaccessible = self.client.post("/api/v1/workspace/active-venue/", {
            "venueId": str(self.secret_venue.id),
        })
        unknown = self.client.post("/api/v1/workspace/active-venue/", {
            "venueId": str(uuid.uuid4()),
        })
        self.assertEqual(inaccessible.status_code, 403)
        self.assertEqual(inaccessible.json(), unknown.json())
        self.assertNotIn(self.secret_venue.name, str(inaccessible.json()))
