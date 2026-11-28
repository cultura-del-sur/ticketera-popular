from decimal import Decimal
import json
import uuid
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from access import services as access_services
from access.models import Venue

from .models import Event, Performance, SalesStage
from .stages import StageValidationError, replace_sales_stages, stage_availability


class SalesStageTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.platform = users.objects.create_superuser("platform-stage", "stage@example.com", "safe-password")
        self.admin = users.objects.create_user("admin-stage", "admin-stage@example.com", "safe-password")
        self.venue = Venue.objects.create(name="El Taller")
        self.other_venue = Venue.objects.create(name="Otra sala")
        access_services.grant_venue_admin(actor=self.platform, user=self.admin, venue=self.venue)
        self.event = Event.objects.create(venue=self.venue, title="Obra", description="Descripción")
        self.performance = Performance.objects.create(
            event=self.event, starts_at=timezone.now() + timedelta(days=30),
            capacity=100, base_price="10000.00",
        )
        self.other_performance = Performance.objects.create(
            event=self.event, starts_at=timezone.now() + timedelta(days=31),
            capacity=50, base_price="15000.00",
        )
        self.scope = dict(actor=self.admin, venue_id=self.venue.id,
                          event_id=self.event.id, performance_id=self.performance.id,
                          active_venue_id=str(self.venue.id))

    def schedule(self, first=None, second=None):
        now = timezone.now()
        first = first or now - timedelta(hours=2)
        second = second or now + timedelta(hours=2)
        return {"stages": [
            {"opens_at": first.isoformat(), "price": "8000.00", "allocation": 25},
            {"opens_at": second.isoformat(), "price": "10000.00", "allocation": 75},
        ]}

    def test_save_independent_schedules_and_reject_invalid_without_mutation(self):
        stages = replace_sales_stages(**self.scope, data=self.schedule())
        self.assertEqual([stage.allocation for stage in stages], [25, 75])
        other_scope = {**self.scope, "performance_id": self.other_performance.id}
        replace_sales_stages(**other_scope, data={"stages": [
            {"opens_at": (timezone.now() - timedelta(hours=1)).isoformat(),
             "price": "12000.00", "allocation": 20},
        ]})
        self.assertEqual(self.other_performance.sales_stages.count(), 1)
        invalid = self.schedule()
        invalid["stages"][1]["allocation"] = 76
        with self.assertRaises(StageValidationError) as error:
            replace_sales_stages(**self.scope, data=invalid)
        self.assertIn("stages", error.exception.fields)
        self.assertEqual([stage.allocation for stage in self.performance.sales_stages.all()], [25, 75])
        reversed_schedule = self.schedule()
        reversed_schedule["stages"][1]["opens_at"] = reversed_schedule["stages"][0]["opens_at"]
        with self.assertRaises(StageValidationError) as error:
            replace_sales_stages(**self.scope, data=reversed_schedule)
        self.assertIn("stages.1.opens_at", error.exception.fields)

    def test_stage_boundary_rollover_and_sold_out_pause(self):
        now = timezone.now()
        first = now - timedelta(hours=1)
        second = now + timedelta(hours=1)
        saved = replace_sales_stages(**self.scope, data=self.schedule(first, second))
        self.assertEqual(stage_availability(performance=self.performance, now=first - timedelta(seconds=1))["state"], "not_yet_open")
        self.assertEqual(stage_availability(performance=self.performance, now=first)["price"], Decimal("8000.00"))
        SalesStage.objects.filter(pk=saved[0].pk).update(claimed_quantity=20)
        before = stage_availability(performance=self.performance, now=second - timedelta(seconds=1))
        self.assertEqual((before["state"], before["available_quantity"]), ("available", 5))
        at_open = stage_availability(performance=self.performance, now=second)
        self.assertEqual((at_open["state"], at_open["price"], at_open["available_quantity"]),
                         ("available", Decimal("10000.00"), 80))
        SalesStage.objects.filter(pk=saved[0].pk).update(claimed_quantity=25)
        paused = stage_availability(performance=self.performance, now=second - timedelta(seconds=1))
        self.assertEqual((paused["state"], paused["next_opens_at"], paused["price"]),
                         ("paused", second, None))
        self.assertEqual(stage_availability(performance=self.performance, now=second)["available_quantity"], 75)
        SalesStage.objects.filter(pk=saved[1].pk).update(claimed_quantity=75)
        self.assertEqual(stage_availability(performance=self.performance, now=second)["state"], "exhausted")

    def test_api_scopes_configuration_and_reports_errors(self):
        self.client.force_login(self.admin)
        session = self.client.session
        session["active_venue_id"] = str(self.venue.id)
        session.save()
        path = f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/performances/{self.performance.id}/sales-stages/"
        response = self.client.put(path, data=json.dumps(self.schedule()), content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["availability"]["state"], "available")
        self.assertEqual(len(self.client.get(path).json()["stages"]), 2)
        wrong_scope = path.replace(str(self.venue.id), str(self.other_venue.id))
        denied = self.client.get(wrong_scope)
        self.assertEqual(denied.status_code, 403)
        self.assertEqual(denied.json()["code"], "access_denied")
        self.assertNotIn(self.event.title, str(denied.json()))
        invalid = self.client.put(path, data=json.dumps({"stages": [
            {"opens_at": timezone.now().isoformat(), "price": "0.00", "allocation": 1},
        ]}), content_type="application/json")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("stages.0.price", invalid.json()["fields"])
        self.assertEqual(self.performance.sales_stages.count(), 2)
        unknown = self.client.get(path.replace(str(self.performance.id), str(uuid.uuid4())))
        self.assertEqual(unknown.status_code, 403)

    def test_local_opening_uses_venue_timezone(self):
        self.client.force_login(self.admin)
        session = self.client.session
        session["active_venue_id"] = str(self.venue.id)
        session.save()
        path = f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/performances/{self.performance.id}/sales-stages/"
        response = self.client.put(path, data=json.dumps({"stages": [{
            "opens_at_local": "2026-11-20T18:00", "price": "10000.00", "allocation": 25,
        }]}), content_type="application/json")
        self.assertEqual(response.status_code, 200)
        stage = response.json()["stages"][0]
        self.assertEqual(stage["opens_at_local"], "2026-11-20T18:00")
        self.assertTrue(stage["opens_at"].startswith("2026-11-20T21:00"))

    def test_public_availability_hides_drafts_and_pauses_sold_out_stage(self):
        path = f"/api/v1/public/performances/{self.performance.id}/availability/"
        self.assertEqual(self.client.get(path).status_code, 404)
        from django.utils import timezone
        Event.objects.filter(pk=self.event.pk).update(status="public", publication_at=timezone.now())
        Performance.objects.filter(pk=self.performance.pk).update(status="public", publication_at=timezone.now())
        saved = replace_sales_stages(**self.scope, data=self.schedule())
        SalesStage.objects.filter(pk=saved[0].pk).update(claimed_quantity=25)
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["state"], "paused")
        self.assertIsNone(response.json()["price"])
        self.assertIsNotNone(response.json()["next_opens_at"])
