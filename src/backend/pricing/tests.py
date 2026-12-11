from decimal import Decimal
import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from catalog.models import Performance
from catalog.services import save_event
from coupons.models import Coupon

from . import services


class QuoteTests(TestCase):
    def setUp(self):
        users = get_user_model()
        platform = users.objects.create_superuser("pricing_platform", "platform@example.com", "safe-pass-123")
        manager = users.objects.create_user("pricing_manager", "manager@example.com", "safe-pass-123")
        venue = Venue.objects.create(name="El Taller")
        access_services.grant_venue_admin(actor=platform, user=manager, venue=venue)
        self.event = save_event(
            actor=manager, venue_id=venue.id, active_venue_id=venue.id,
            data={
                "title": "Música", "description": "En vivo", "artists": [{"name": "Lula"}],
                "images": [], "service_charge": "125.00",
                },
        )
        now = timezone.now()
        self.event.status = "public"
        self.event.publication_at = now - timedelta(days=1)
        self.event.save(update_fields=["status", "publication_at"])
        self.performance = Performance.objects.create(
            event=self.event, starts_at=now + timedelta(days=10),
            capacity=10, base_price="1000.00",
            status="public", publication_at=now - timedelta(days=1),
        )
        self.quote_url = f"/api/v1/public/performances/{self.performance.id}/quote/"
        self.validate_url = f"{self.quote_url}validate/"

    def post(self, url, body):
        return self.client.post(url, data=json.dumps(body), content_type="application/json")

    def test_fixed_fee_and_quantity_use_decimal_ars(self):
        response = self.post(self.quote_url, {"quantity": 2})
        self.assertEqual(response.status_code, 200)
        quote = response.json()
        self.assertEqual(quote["currency"], "ARS")
        self.assertEqual(quote["quantity"], 2)
        self.assertEqual(quote["unit_original_price"], "1000.00")
        self.assertEqual(quote["original_price"], "2000.00")
        self.assertEqual(quote["discount"], "0.00")
        self.assertEqual(quote["service_fee"], "250.00")
        self.assertEqual(quote["total"], "2250.00")
        self.assertEqual(response["Cache-Control"], "no-store")
        valid = self.post(self.validate_url, {"quote_token": quote["quote_token"]})
        self.assertEqual(valid.status_code, 200)
        self.assertTrue(valid.json()["valid"])

    def test_quote_serializes_a_10000_peso_ticket(self):
        Performance.objects.filter(pk=self.performance.pk).update(base_price=Decimal("10000.00"))
        response = self.post(self.quote_url, {"quantity": 1})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["unit_original_price"], "10000.00")

    def test_fixed_charge_is_not_discounted_by_a_partial_coupon(self):
        self.event.service_charge = Decimal("0.51")
        self.event.save(update_fields=["service_charge"])
        self.performance.base_price = Decimal("1.01")
        self.performance.save(update_fields=["base_price"])
        Coupon.objects.create(
            event=self.event, code="MITAD", kind="percent", value=5000, max_ticket_uses=3,
        )
        quote = self.post(self.quote_url, {"quantity": 3, "coupon_code": "MITAD"}).json()
        self.assertEqual(quote["original_price"], "3.03")
        self.assertEqual(quote["service_fee"], "1.53")
        self.assertEqual(quote["discount"], "1.53")
        self.assertEqual(quote["total"], "3.03")

    def test_invalid_or_unavailable_quantity_has_clear_error(self):
        for quantity in (0, 7, True, "2"):
            response = self.post(self.quote_url, {"quantity": quantity})
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.json()["code"], "invalid_quantity")
            self.assertIn("quantity", response.json()["fields"])
        self.performance.capacity = 1
        self.performance.save(update_fields=["capacity"])
        unavailable = self.post(self.quote_url, {"quantity": 2})
        self.assertEqual(unavailable.status_code, 409)
        self.assertEqual(unavailable.json()["availability"]["available_quantity"], 1)

    def test_global_limit_six_rejects_seven_and_names_six(self):
        from platform_config.models import ConfigEntry
        ConfigEntry.objects.filter(key="MAX_TICKETS_PER_ORDER").update(value="6")
        response = self.post(self.quote_url, {"quantity": 7})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "invalid_quantity")
        self.assertIn("6", response.json()["message"])
        self.assertIn("6", response.json()["fields"]["quantity"])

    def test_validation_names_new_global_limit_for_old_quote(self):
        from platform_config.models import ConfigEntry
        ConfigEntry.objects.filter(key="MAX_TICKETS_PER_ORDER").update(value="8")
        old = self.post(self.quote_url, {"quantity": 7}).json()
        ConfigEntry.objects.filter(key="MAX_TICKETS_PER_ORDER").update(value="6")
        response = self.post(self.validate_url, {"quote_token": old["quote_token"]})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["code"], "quote_changed")
        self.assertIn("6", response.json()["message"])

    def test_old_quote_rejected_when_price_or_fee_changes(self):
        old = self.post(self.quote_url, {"quantity": 2}).json()
        self.performance.base_price = Decimal("1500.00")
        self.performance.save(update_fields=["base_price"])
        stale = self.post(self.validate_url, {"quote_token": old["quote_token"]})
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(stale.json()["code"], "quote_changed")
        fresh = self.post(self.quote_url, {"quantity": 2}).json()
        self.assertEqual(fresh["unit_original_price"], "1500.00")
        self.event.service_charge = Decimal("50.00")
        self.event.save(update_fields=["service_charge"])
        self.assertEqual(self.post(self.validate_url, {"quote_token": fresh["quote_token"]}).status_code, 409)

    def test_exhausted_coupon_has_specific_validation_error(self):
        coupon = Coupon.objects.create(event=self.event, code="ULTIMO", kind="percent",
                                       value=1000, max_ticket_uses=1)
        old = self.post(self.quote_url, {"quantity": 1, "coupon_code": coupon.code}).json()
        coupon.redeemed_uses = 1
        coupon.save(update_fields=["redeemed_uses"])
        stale = self.post(self.validate_url, {"quote_token": old["quote_token"]})
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(stale.json()["code"], "coupon_exhausted")
        self.assertIn("coupon_code", stale.json()["fields"])

    def test_fixed_coupon_covering_price_is_free_only_when_no_fee_remains(self):
        coupon = Coupon.objects.create(event=self.event, code="TOTALFIJO", kind="fixed",
                                       value="1500.00", max_ticket_uses=2)
        with_fee = self.post(self.quote_url, {"quantity": 1, "coupon_code": coupon.code}).json()
        self.assertEqual(with_fee["discount"], "1000.00")
        self.assertEqual(with_fee["service_fee"], "125.00")
        self.assertEqual(with_fee["total"], "125.00")
        self.assertTrue(with_fee["payment_required"])

        self.event.service_charge = 0
        self.event.save(update_fields=["service_charge"])
        free = self.post(self.quote_url, {"quantity": 1, "coupon_code": coupon.code}).json()
        self.assertEqual(free["discount"], "1000.00")
        self.assertEqual(free["service_fee"], "0.00")
        self.assertEqual(free["total"], "0.00")
        self.assertFalse(free["payment_required"])
        self.assertEqual(self.post(self.validate_url, {"quote_token": free["quote_token"]}).status_code, 200)

    def test_old_quote_rejected_when_capacity_or_publication_changes(self):
        old = self.post(self.quote_url, {"quantity": 2}).json()
        self.performance.capacity = 1
        self.performance.save(update_fields=["capacity"])
        stale = self.post(self.validate_url, {"quote_token": old["quote_token"]})
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(stale.json()["availability"]["available_quantity"], 1)
        self.event.status = "hidden"
        self.event.save(update_fields=["status"])
        hidden = self.post(self.validate_url, {"quote_token": old["quote_token"]})
        self.assertEqual(hidden.status_code, 409)
        self.assertEqual(self.post(self.quote_url, {"quantity": 1}).status_code, 404)

    def test_rescheduled_future_opening_invalidates_quote_until_it_opens(self):
        old = self.post(self.quote_url, {"quantity": 1}).json()
        opens_at = timezone.now() + timedelta(days=1)
        Performance.objects.filter(pk=self.performance.pk).update(sales_open_at=opens_at)
        stale = self.post(self.validate_url, {"quote_token": old["quote_token"]})
        self.assertEqual(stale.status_code, 409)
        self.assertEqual(stale.json()["availability"], {
            "state": "not_yet_open", "available_quantity": 0, "next_opens_at": opens_at.isoformat(),
        })
        self.assertEqual(services.quote(
            performance_id=self.performance.id, quantity=1, now=opens_at,
        )["unit_original_price"], "1000.00")

    def test_closed_performance_and_tampered_token_are_rejected(self):
        old = self.post(self.quote_url, {"quantity": 1}).json()
        self.performance.starts_at = timezone.now() - timedelta(seconds=1)
        self.performance.save(update_fields=["starts_at"])
        self.assertEqual(self.post(self.validate_url, {"quote_token": old["quote_token"]}).status_code, 409)
        self.assertEqual(self.post(self.quote_url, {"quantity": 1}).json()["availability"]["state"], "closed")
        invalid = self.post(self.validate_url, {"quote_token": old["quote_token"] + "x"})
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(invalid.json()["code"], "invalid_quote")

    def test_unknown_or_draft_performance_does_not_leak_details(self):
        self.performance.status = "draft"
        self.performance.save(update_fields=["status"])
        hidden = self.post(self.quote_url, {"quantity": 1})
        self.assertEqual(hidden.status_code, 404)
        self.assertNotIn("Música", str(hidden.json()))

    def test_quote_service_can_be_rechecked_by_reservation_under_lock(self):
        result = services.quote(performance_id=self.performance.id, quantity=1)
        validated = services.validate_quote(performance_id=self.performance.id, quote_token=result["quote_token"])
        self.assertEqual(validated["quote"]["total"], "1125.00")
