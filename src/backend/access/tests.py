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
        self.assertEqual(state, {"venues": [], "activeVenue": None, "accessLost": True, "otherVenues": []})
        self.assertNotIn("active_venue_id", self.client.session)
        self.assertEqual(self.client.get(f"/api/v1/venues/{self.venue.id}/").status_code, 403)

    def test_empty_workspace_and_inaccessible_selection(self):
        self.client.force_login(self.person)
        self.assertEqual(self.client.get("/api/v1/workspace/").json(), {
            "venues": [], "activeVenue": None, "accessLost": False, "otherVenues": [],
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


class SuperuserReachTests(TestCase):
    """R14: a superuser manages every venue without a membership; other roles keep their scope."""

    def setUp(self):
        from catalog import services as catalog_services

        user_model = get_user_model()
        self.platform = user_model.objects.create_superuser("root", "root@example.com", "pass123strong")
        self.manager = user_model.objects.create_user("manager", "manager@example.com", "pass123strong")
        self.staff = user_model.objects.create_user("staff", "staff@example.com", "pass123strong", is_staff=True)
        self.venue = Venue.objects.create(name="El Taller")
        self.other_venue = Venue.objects.create(name="Arte Sur")
        services.grant_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        self.event = catalog_services.save_event(
            actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id,
            data={
                "title": "Noche de música", "description": "Música en vivo",
                "artists": [{"name": "Lula", "email": "contacto@example.com"}],
                "images": [{"url": "https://example.com/afiche.jpg", "alt": "Afiche"}],
            },
        )

    def sign_in(self, username):
        client = Client(enforce_csrf_checks=True)
        token = client.get("/api/v1/session/csrf/").json()["csrfToken"]
        response = client.post("/api/v1/session/login/", data=json.dumps({
            "username": username, "password": "pass123strong",
        }), content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 200)
        return client

    def post(self, client, url, body):
        return client.post(url, data=json.dumps(body), content_type="application/json",
                           HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value)

    def test_superuser_without_membership_opens_a_venue_and_publishes_its_event(self):
        self.assertFalse(VenueMembership.objects.filter(user=self.platform).exists())
        client = self.sign_in("root")
        workspace = client.get("/api/v1/workspace/").json()
        self.assertEqual([item["name"] for item in workspace["venues"]], ["Arte Sur", "El Taller"])
        self.assertEqual(workspace["activeVenue"]["id"], str(self.other_venue.id))
        self.assertFalse(workspace["accessLost"])
        self.assertEqual([item["name"] for item in client.get("/api/v1/venues/").json()], ["Arte Sur", "El Taller"])
        selection = self.post(client, "/api/v1/workspace/active-venue/", {"venueId": str(self.venue.id)})
        self.assertEqual(selection.status_code, 200)
        self.assertEqual(client.get(f"/api/v1/venues/{self.venue.id}/").status_code, 200)
        events = client.get(f"/api/v1/venues/{self.venue.id}/events/")
        self.assertEqual(events.status_code, 200)
        self.assertEqual([item["title"] for item in events.json()], ["Noche de música"])
        event_url = f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/"
        published = self.post(client, f"{event_url}publication/", {"action": "publish"})
        self.assertEqual(published.status_code, 200)
        self.assertEqual(published.json()["status"], "public")
        self.assertEqual(client.get(f"{event_url}preview/").json()["status"], "public")
        self.assertFalse(VenueMembership.objects.filter(user=self.platform).exists())

    def test_superuser_reach_is_still_scoped_to_the_active_venue_and_real_venues(self):
        client = self.sign_in("root")
        self.post(client, "/api/v1/workspace/active-venue/", {"venueId": str(self.other_venue.id)})
        self.assertEqual(client.get(f"/api/v1/venues/{self.venue.id}/").status_code, 403)
        self.assertEqual(client.get(f"/api/v1/venues/{self.venue.id}/events/").status_code, 403)
        unknown = self.post(client, "/api/v1/workspace/active-venue/", {"venueId": str(uuid.uuid4())})
        malformed = self.post(client, "/api/v1/workspace/active-venue/", {"venueId": "not-a-uuid"})
        self.assertEqual(unknown.status_code, 403)
        self.assertEqual(malformed.status_code, 403)
        self.assertEqual(unknown.json(), malformed.json())

    def test_demoted_or_inactive_superuser_and_plain_staff_have_no_reach(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get("/api/v1/workspace/").json()["venues"], [])
        self.assertEqual(self.client.post("/api/v1/workspace/active-venue/", {
            "venueId": str(self.venue.id),
        }).status_code, 403)
        self.client.force_login(self.platform)
        self.assertEqual(self.client.post("/api/v1/workspace/active-venue/", {
            "venueId": str(self.venue.id),
        }).status_code, 200)
        get_user_model().objects.filter(pk=self.platform.pk).update(is_superuser=False)
        state = self.client.get("/api/v1/workspace/").json()
        self.assertEqual(state, {"venues": [], "activeVenue": None, "accessLost": True, "otherVenues": []})
        self.assertEqual(self.client.get(f"/api/v1/venues/{self.venue.id}/").status_code, 403)
        get_user_model().objects.filter(pk=self.platform.pk).update(is_superuser=True, is_active=False)
        self.assertEqual(self.client.get("/api/v1/workspace/").status_code, 403)
        self.assertEqual(self.client.get(f"/api/v1/venues/{self.venue.id}/").status_code, 403)
        self.assertEqual(self.client.post("/api/v1/workspace/active-venue/", {
            "venueId": str(self.venue.id),
        }).status_code, 403)
        self.platform.is_active = False
        with self.assertRaises(services.AccessDenied):
            services.assigned_venues(user=self.platform)
        with self.assertRaises(services.AccessDenied):
            services.assigned_venue(user=self.platform, venue_id=self.venue.id)

    def test_venue_admin_keeps_its_own_scope(self):
        self.client.force_login(self.manager)
        venues = self.client.get("/api/v1/workspace/").json()["venues"]
        self.assertEqual([item["name"] for item in venues], ["El Taller"])
        self.assertEqual(self.client.post("/api/v1/workspace/active-venue/", {
            "venueId": str(self.other_venue.id),
        }).status_code, 403)

    def test_locked_recheck_follows_the_row_that_grants_reach(self):
        from django.db import transaction

        with transaction.atomic():
            self.assertTrue(services.venue_access_locked(user=self.platform, venue_id=self.other_venue.id))
            self.assertTrue(services.venue_access_locked(user=self.manager, venue_id=self.venue.id))
            self.assertFalse(services.venue_access_locked(user=self.manager, venue_id=self.other_venue.id))
        get_user_model().objects.filter(pk=self.platform.pk).update(is_superuser=False)
        services.revoke_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        with transaction.atomic():
            # The in-memory user still says superuser; the locked row decides.
            self.assertFalse(services.venue_access_locked(user=self.platform, venue_id=self.other_venue.id))
            self.assertFalse(services.venue_access_locked(user=self.manager, venue_id=self.venue.id))

    def test_locked_recheck_denies_a_deactivated_account_despite_a_live_membership(self):
        from django.db import transaction

        user_model = get_user_model()
        # Superuser with a live membership: losing is_superuser falls back to the membership,
        # but deactivation must deny even though the membership is still live.
        services.grant_venue_admin(actor=self.platform, user=self.platform, venue=self.other_venue)
        user_model.objects.filter(pk=self.platform.pk).update(is_superuser=False)
        self.assertTrue(self.platform.is_active and self.platform.is_superuser)
        with transaction.atomic():
            self.assertTrue(services.venue_access_locked(user=self.platform, venue_id=self.other_venue.id))
            self.assertFalse(services.venue_access_locked(user=self.platform, venue_id=self.venue.id))
        user_model.objects.filter(pk=self.platform.pk).update(is_superuser=True, is_active=False)
        with transaction.atomic():
            self.assertFalse(services.venue_access_locked(user=self.platform, venue_id=self.other_venue.id))
        user_model.objects.filter(pk=self.platform.pk).update(is_superuser=False, is_active=False)
        with transaction.atomic():
            self.assertFalse(services.venue_access_locked(user=self.platform, venue_id=self.other_venue.id))
        # Venue admin deactivated after the first check: the in-memory instance still says active.
        user_model.objects.filter(pk=self.manager.pk).update(is_active=False)
        self.assertTrue(self.manager.is_active)
        self.assertTrue(VenueMembership.objects.filter(
            user=self.manager, venue=self.venue, revoked_at__isnull=True,
        ).exists())
        with transaction.atomic():
            self.assertFalse(services.venue_access_locked(user=self.manager, venue_id=self.venue.id))


class WorkspaceRoleTests(TestCase):
    """R15: the workspace names the user's role at each venue they reach."""

    def setUp(self):
        from datetime import datetime, timezone as dt_timezone

        from django.utils import timezone

        from artist_access.models import ArtistAssignment
        from catalog.models import Event, Performance
        from door_access.models import DoorAssignment

        user_model = get_user_model()
        self.platform = user_model.objects.create_superuser("root", "root@example.com", "pass123strong")
        self.person = user_model.objects.create_user("lula", "lula@example.com", "pass123strong")
        self.taller = Venue.objects.create(name="El Taller")
        self.sur = Venue.objects.create(name="Arte Sur")
        self.norte = Venue.objects.create(name="Casa Norte")
        services.grant_venue_admin(actor=self.platform, user=self.person, venue=self.taller)
        sur_event = Event.objects.create(venue=self.sur, title="Noche en Sur", description="En vivo")
        performance = Performance.objects.create(
            event=sur_event, starts_at=datetime(2026, 12, 6, 0, 30, tzinfo=dt_timezone.utc),
            capacity=80, base_price_minor=100000,
        )
        self.door = DoorAssignment.objects.create(
            user=self.person, performance=performance, granted_at=timezone.now(), granted_by=self.platform,
        )
        norte_event = Event.objects.create(venue=self.norte, title="Ciclo Norte", description="Teatro")
        self.artist = ArtistAssignment.objects.create(
            user=self.person, event=norte_event, granted_at=timezone.now(), granted_by=self.platform,
        )
        self.client.force_login(self.person)
        self.client.post("/api/v1/workspace/active-venue/", {"venueId": str(self.taller.id)})

    def test_admin_at_one_venue_and_door_at_another_sees_both_roles(self):
        state = self.client.get("/api/v1/workspace/").json()
        self.assertEqual([(item["name"], item["roles"]) for item in state["venues"]], [
            ("El Taller", ["venue_admin"]),
        ])
        self.assertEqual([(item["name"], item["roles"]) for item in state["otherVenues"]], [
            ("Arte Sur", ["door"]), ("Casa Norte", ["artist"]),
        ])
        self.assertEqual(state["activeVenue"]["roles"], ["venue_admin"])
        # Artist and door roles never make a venue selectable as admin.
        self.assertEqual(self.client.post("/api/v1/workspace/active-venue/", {
            "venueId": str(self.sur.id),
        }).status_code, 403)

    def test_roles_combine_at_one_venue_and_drop_when_revoked(self):
        from django.utils import timezone

        services.grant_venue_admin(actor=self.platform, user=self.person, venue=self.sur)
        state = self.client.get("/api/v1/workspace/").json()
        self.assertEqual({item["name"]: item["roles"] for item in state["venues"]}, {
            "Arte Sur": ["venue_admin", "door"], "El Taller": ["venue_admin"],
        })
        self.assertEqual([item["name"] for item in state["otherVenues"]], ["Casa Norte"])
        self.door.revoked_at = timezone.now()
        self.door.save(update_fields=["revoked_at"])
        self.artist.revoked_at = timezone.now()
        self.artist.save(update_fields=["revoked_at"])
        services.revoke_venue_admin(actor=self.platform, user=self.person, venue=self.taller)
        state = self.client.get("/api/v1/workspace/").json()
        self.assertEqual([(item["name"], item["roles"]) for item in state["venues"]], [
            ("Arte Sur", ["venue_admin"]),
        ])
        self.assertEqual(state["otherVenues"], [])

    def test_superuser_sees_superadmin_at_every_venue(self):
        # A superuser's own membership is superseded: the label stays «Superadmin».
        services.grant_venue_admin(actor=self.platform, user=self.platform, venue=self.taller)
        self.client.force_login(self.platform)
        self.client.post("/api/v1/workspace/active-venue/", {"venueId": str(self.sur.id)})
        state = self.client.get("/api/v1/workspace/").json()
        self.assertEqual([(item["name"], item["roles"]) for item in state["venues"]], [
            ("Arte Sur", ["superadmin"]), ("Casa Norte", ["superadmin"]), ("El Taller", ["superadmin"]),
        ])
        self.assertEqual(state["activeVenue"]["roles"], ["superadmin"])
        self.assertEqual(state["otherVenues"], [])
