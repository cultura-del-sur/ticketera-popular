import json
import uuid
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from catalog.models import Event, Performance, SalesStage

from . import services
from .models import Coupon


class CouponTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.platform = users.objects.create_superuser("coupon-platform", "cp@example.com", "safe-pass-123")
        self.manager = users.objects.create_user("coupon-manager", "cm@example.com", "safe-pass-123")
        self.other = users.objects.create_user("coupon-other", "co@example.com", "safe-pass-123")
        self.venue = Venue.objects.create(name="El Taller")
        self.other_venue = Venue.objects.create(name="Otra sala")
        access_services.grant_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        access_services.grant_venue_admin(actor=self.platform, user=self.other, venue=self.other_venue)
        self.event = Event.objects.create(
            venue=self.venue, title="Obra", description="Una obra", fee_kind="percent", fee_value=1000,
            max_tickets_per_order=4, status="public", publication_at=timezone.now() - timedelta(days=1),
        )
        self.performance = Performance.objects.create(
            event=self.event, starts_at=timezone.now() + timedelta(days=5),
            capacity=20, base_price="1000.00",
            status="public", publication_at=timezone.now() - timedelta(days=1),
        )
        SalesStage.objects.create(
            performance=self.performance, position=0,
            opens_at=timezone.now() - timedelta(days=1), price="1000.00", allocation=20,
        )
        self.list_url = f"/api/v1/venues/{self.venue.id}/events/{self.event.id}/coupons/"
        self.quote_url = f"/api/v1/public/performances/{self.performance.id}/quote/"
        self.validate_url = f"{self.quote_url}validate/"
        self.client.force_login(self.manager)
        session = self.client.session
        session["active_venue_id"] = str(self.venue.id)
        session.save()

    def post_json(self, path, data):
        return self.client.post(path, data=json.dumps(data), content_type="application/json")

    def coupon(self, *, kind="percent", value=5000, max_ticket_uses=4, code="PROMO500"):
        return self.post_json(self.list_url, {
            "kind": kind, "value": value, "max_ticket_uses": max_ticket_uses, "code": code,
        })

    def test_admin_create_terms_scope_and_deactivate(self):
        created = self.coupon()
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["code"], "PROMO500")
        self.assertEqual(created.json()["remaining_uses"], 4)
        self.assertEqual(len(self.client.get(self.list_url).json()), 1)
        detail = f"{self.list_url}{created.json()['id']}/"
        self.assertEqual(self.client.get(detail).json()["kind"], "percent")
        updated = self.client.patch(detail, data=json.dumps({"is_active": False}), content_type="application/json")
        self.assertEqual(updated.status_code, 200)
        self.assertFalse(updated.json()["is_active"])
        self.client.force_login(self.other)
        session = self.client.session
        session["active_venue_id"] = str(self.other_venue.id)
        session.save()
        denied = self.client.get(detail)
        unknown = self.client.get(f"{self.list_url}{uuid.uuid4()}/")
        self.assertEqual(denied.status_code, 403)
        self.assertEqual(denied.json(), unknown.json())
        self.assertNotIn("PROMO500", str(denied.json()))

    def test_invalid_terms_and_duplicate_codes_do_not_save(self):
        invalid = self.post_json(self.list_url, {
            "code": "x", "kind": "percent", "value": 10001,
            "max_ticket_uses": 0,
        })
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(set(invalid.json()["fields"]), {"code", "value", "max_ticket_uses"})
        self.assertEqual(Coupon.objects.count(), 0)
        self.assertEqual(self.coupon().status_code, 201)
        duplicate = self.coupon(code="promo500")
        self.assertEqual(duplicate.status_code, 400)
        self.assertIn("code", duplicate.json()["fields"])
        self.assertEqual(Coupon.objects.count(), 1)

    def test_changing_coupon_units_requires_an_explicit_decimal_string(self):
        created = self.coupon()
        self.assertEqual(created.status_code, 201)
        detail = f"{self.list_url}{created.json()['id']}/"
        for changes in ({"kind": "fixed"}, {"kind": "fixed", "value": 5000}):
            with self.subTest(changes=changes):
                response = self.client.patch(detail, data=json.dumps(changes), content_type="application/json")
                self.assertEqual(response.status_code, 400)
                self.assertIn("value", response.json()["fields"])
        self.assertEqual(self.client.get(detail).json()["kind"], "percent")

    def test_fixed_discount_floor_preserves_original_percentage_fee(self):
        self.assertEqual(self.coupon(kind="fixed", value="2000.00", code="BIGFIXED").status_code, 201)
        quote = self.post_json(self.quote_url, {"quantity": 2, "coupon_code": "bigfixed"}).json()
        self.assertEqual(quote["original_price"], "2000.00")
        self.assertEqual(quote["discount"], "2000.00")
        self.assertEqual(quote["service_fee"], "200.00")
        self.assertEqual(quote["total"], "200.00")
        self.assertTrue(quote["payment_required"])
        self.assertEqual(quote["coupon_code"], "BIGFIXED")

    def test_partial_percentage_and_invitation_have_distinct_fee_rules(self):
        self.assertEqual(self.coupon().status_code, 201)
        partial = self.post_json(self.quote_url, {"quantity": 3, "coupon_code": "PROMO500"}).json()
        self.assertEqual(partial["original_price"], "3000.00")
        self.assertEqual(partial["discount"], "1500.00")
        self.assertEqual(partial["service_fee"], "300.00")
        self.assertEqual(partial["total"], "1800.00")
        self.assertTrue(partial["payment_required"])
        self.assertEqual(self.post_json(self.validate_url, {"quote_token": partial["quote_token"]}).status_code, 200)
        invitation_response = self.coupon(value=10000, code="INVITE100")
        self.assertEqual(invitation_response.status_code, 201)
        invite = self.post_json(self.quote_url, {"quantity": 2, "coupon_code": "INVITE100"}).json()
        self.assertEqual(invite["discount"], "2000.00")
        self.assertEqual(invite["service_fee"], "0.00")
        self.assertEqual(invite["total"], "0.00")
        self.assertFalse(invite["payment_required"])

    def test_limit_counts_tickets_and_stale_quote_rechecks_coupon(self):
        created = self.coupon(max_ticket_uses=2)
        self.assertEqual(created.status_code, 201)
        exhausted = self.post_json(self.quote_url, {"quantity": 3, "coupon_code": "PROMO500"})
        self.assertEqual(exhausted.status_code, 400)
        self.assertEqual(exhausted.json()["code"], "coupon_exhausted")
        self.assertIn("coupon_code", exhausted.json()["fields"])
        quote = self.post_json(self.quote_url, {"quantity": 2, "coupon_code": "PROMO500"}).json()
        Coupon.objects.filter(pk=created.json()["id"]).update(reserved_uses=1)
        stale = self.post_json(self.validate_url, {"quote_token": quote["quote_token"]})
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(stale.json()["code"], "coupon_exhausted")
        other_event = Event.objects.create(venue=self.venue, title="Otra obra", description="Otra")
        other_performance = Performance.objects.create(
            event=other_event, starts_at=timezone.now() + timedelta(days=5),
            capacity=20, base_price="1000.00",
            status="public", publication_at=timezone.now() - timedelta(days=1),
        )
        other_event.status = "public"
        other_event.publication_at = timezone.now() - timedelta(days=1)
        other_event.save(update_fields=["status", "publication_at"])
        SalesStage.objects.create(
            performance=other_performance, position=0,
            opens_at=timezone.now() - timedelta(days=1), price="1000.00", allocation=20,
        )
        invalid = self.post_json(f"/api/v1/public/performances/{other_performance.id}/quote/", {
            "quantity": 1, "coupon_code": "PROMO500",
        })
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(invalid.json()["code"], "invalid_coupon")

    def test_terms_lock_after_use_and_generated_code(self):
        created = self.post_json(self.list_url, {
            "kind": "percent", "value": 10000, "max_ticket_uses": 3,
        })
        self.assertEqual(created.status_code, 201)
        self.assertEqual(len(created.json()["code"]), 12)
        coupon_id = created.json()["id"]
        Coupon.objects.filter(pk=coupon_id).update(redeemed_uses=1)
        detail = f"{self.list_url}{coupon_id}/"
        changed = self.client.patch(detail, data=json.dumps({"value": 5000}), content_type="application/json")
        self.assertEqual(changed.status_code, 400)
        self.assertIn("value", changed.json()["fields"])
        reduced = self.client.patch(detail, data=json.dumps({"max_ticket_uses": 0}), content_type="application/json")
        self.assertEqual(reduced.status_code, 400)
        self.assertEqual(self.client.get(detail).json()["redeemed_uses"], 1)
