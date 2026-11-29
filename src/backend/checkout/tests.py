import json
import hashlib
import uuid
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from catalog.models import Performance, SalesStage
from catalog.services import save_event
from coupons.models import Coupon
from pricing import services as pricing_services
from payments.models import PaymentDestination

from . import services
from .models import Order


class ReserveOrderTests(TestCase):
    def setUp(self):
        users = get_user_model()
        platform = users.objects.create_superuser("hold_platform", "platform@example.com", "safe-pass-123")
        manager = users.objects.create_user("hold_manager", "manager@example.com", "safe-pass-123")
        venue = Venue.objects.create(name="El Taller")
        token = "checkout-test-token"
        env = patch.dict("os.environ", {"TICKETERA_TEST_MP_TOKEN": token})
        env.start()
        self.addCleanup(env.stop)
        PaymentDestination.objects.create(
            venue=venue, environment="test", expected_seller_id="seller-1",
            credential_ref="TICKETERA_TEST_MP_TOKEN", verified_seller_id="seller-1",
            credential_fingerprint=hashlib.sha256(token.encode()).hexdigest(),
            verified_at=timezone.now(),
        )
        access_services.grant_venue_admin(actor=platform, user=manager, venue=venue)
        now = timezone.now()
        self.event = save_event(
            actor=manager, venue_id=venue.id, active_venue_id=venue.id,
            data={
                "title": "Música", "description": "En vivo", "artists": [{"name": "Lula"}],
                "images": [], "service_charge": "10.00",
                "max_tickets_per_order": 3,
            },
        )
        self.event.status = "public"
        self.event.publication_at = now - timedelta(days=1)
        self.event.save(update_fields=["status", "publication_at"])
        self.performance = Performance.objects.create(
            event=self.event, starts_at=now + timedelta(days=10), capacity=5,
            base_price="100.00", status="public",
            publication_at=now - timedelta(days=1),
        )
        self.stage = SalesStage.objects.create(
            performance=self.performance, position=0,
            opens_at=now - timedelta(days=1), price="100.00", allocation=5,
        )
        self.coupon = Coupon.objects.create(
            event=self.event, code="LULA50", kind="percent", value=5000,
            max_ticket_uses=2,
        )
        self.url = f"/api/v1/public/performances/{self.performance.id}/orders/"

    def quote_token(self, quantity=1, coupon_code=None):
        return pricing_services.quote(
            performance_id=self.performance.id, quantity=quantity, coupon_code=coupon_code,
        )["quote_token"]

    def payload(self, token, *, key=None):
        return {
            "quote_token": token, "buyer_name": "Javi", "buyer_email": "JAVI@example.com",
            "idempotency_key": str(key or uuid.uuid4()),
        }

    def post(self, body):
        return self.client.post(self.url, data=json.dumps(body), content_type="application/json")

    def test_hold_snapshots_price_stage_coupon_and_contact(self):
        token = self.quote_token(2, "LULA50")
        response = self.post(self.payload(token))
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["status"], "held")
        self.assertEqual(data["quantity"], 2)
        self.assertEqual(data["price"]["stage_id"], str(self.stage.id))
        self.assertEqual(data["price"]["original_price"], "200.00")
        self.assertEqual(data["price"]["discount"], "100.00")
        self.assertEqual(data["price"]["service_fee"], "20.00")
        self.assertEqual(data["price"]["service_charge"], "10.00")
        self.assertEqual(data["price"]["total"], "120.00")
        self.assertEqual(response["Cache-Control"], "no-store")
        order = Order.objects.get(pk=data["id"])
        self.assertEqual(order.buyer_email, "javi@example.com")
        self.assertEqual(order.coupon_id, self.coupon.id)
        self.assertEqual(order.stage_id_snapshot, self.stage.id)
        self.assertEqual(order.service_charge, 10)
        self.stage.refresh_from_db()
        self.coupon.refresh_from_db()
        self.assertEqual(self.stage.claimed_quantity, 2)
        self.assertEqual(self.coupon.reserved_uses, 2)
        self.assertEqual(self.coupon.redeemed_uses, 0)

    def test_order_keeps_charge_after_event_changes(self):
        first = self.post(self.payload(self.quote_token())).json()
        self.event.service_charge = "25.00"
        self.event.save(update_fields=["service_charge"])
        second = self.post(self.payload(self.quote_token())).json()
        self.assertEqual(first["price"]["service_charge"], "10.00")
        self.assertEqual(first["price"]["service_fee"], "10.00")
        self.assertEqual(first["price"]["total"], "110.00")
        self.assertEqual(second["price"]["service_charge"], "25.00")
        self.assertEqual(second["price"]["total"], "125.00")
        self.assertEqual(Order.objects.get(pk=first["id"]).service_charge, 10)

    def test_idempotent_retry_returns_same_order_without_second_claim(self):
        token = self.quote_token(1)
        body = self.payload(token)
        first = self.post(body)
        second = self.post(body)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(first.json(), second.json())
        self.assertEqual(Order.objects.count(), 1)
        self.stage.refresh_from_db()
        self.assertEqual(self.stage.claimed_quantity, 1)
        conflicting = self.post({**body, "buyer_name": "Otra persona"})
        self.assertEqual(conflicting.status_code, 409)
        self.assertEqual(conflicting.json()["code"], "idempotency_conflict")

    def test_expiry_releases_stage_and_coupon_once_then_returns_expired_retry(self):
        token = self.quote_token(2, "LULA50")
        body = self.payload(token)
        response = self.post(body)
        order = Order.objects.get(pk=response.json()["id"])
        at_expiry = order.expires_at + timedelta(seconds=1)
        self.assertEqual(services.expire_holds_for_performance(
            performance_id=self.performance.id, now=at_expiry,
        ), 1)
        self.assertEqual(services.expire_holds_for_performance(
            performance_id=self.performance.id, now=at_expiry,
        ), 0)
        order.refresh_from_db()
        self.stage.refresh_from_db()
        self.coupon.refresh_from_db()
        self.assertEqual(order.status, "expired")
        self.assertEqual(self.stage.claimed_quantity, 0)
        self.assertEqual(self.coupon.reserved_uses, 0)
        retry = self.post(body)
        self.assertEqual(retry.json()["id"], str(order.id))
        self.assertEqual(retry.json()["status"], "expired")
        self.assertEqual(Order.objects.count(), 1)

    def test_quote_and_public_availability_release_elapsed_hold(self):
        token = self.quote_token(1)
        order = services.reserve_order(performance_id=self.performance.id, data=self.payload(token))
        Order.objects.filter(pk=order.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        quote = pricing_services.quote(performance_id=self.performance.id, quantity=1)
        self.assertEqual(quote["quantity"], 1)
        order.refresh_from_db()
        self.assertEqual(order.status, "expired")
        again = services.reserve_order(performance_id=self.performance.id, data=self.payload(quote["quote_token"]))
        Order.objects.filter(pk=again.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        availability = self.client.get(f"/api/v1/public/performances/{self.performance.id}/availability/")
        self.assertEqual(availability.status_code, 200)
        self.assertEqual(availability.json()["available_quantity"], 5)
        again.refresh_from_db()
        self.assertEqual(again.status, "expired")

    def test_last_stage_tickets_and_coupon_uses_reject_next_order(self):
        self.stage.allocation = 2
        self.stage.save(update_fields=["allocation"])
        first = self.quote_token(2)
        second = self.quote_token(1)
        self.assertEqual(self.post(self.payload(first)).status_code, 201)
        unavailable = self.post(self.payload(second))
        self.assertEqual(unavailable.status_code, 409)
        self.assertEqual(unavailable.json()["code"], "quote_changed")
        self.stage.refresh_from_db()
        self.assertEqual(self.stage.claimed_quantity, 2)
        self.stage.allocation = 5
        self.stage.claimed_quantity = 0
        self.stage.save(update_fields=["allocation", "claimed_quantity"])
        Order.objects.all().delete()
        coupon_first = self.quote_token(2, "LULA50")
        coupon_second = self.quote_token(1, "LULA50")
        self.assertEqual(self.post(self.payload(coupon_first)).status_code, 201)
        exhausted = self.post(self.payload(coupon_second))
        self.assertEqual(exhausted.status_code, 409)
        self.assertEqual(exhausted.json()["code"], "coupon_exhausted")
        self.assertEqual(Order.objects.count(), 1)

    def test_event_order_limit_is_enforced_against_old_signed_quote(self):
        token = self.quote_token(3)
        self.event.max_tickets_per_order = 2
        self.event.save(update_fields=["max_tickets_per_order"])
        response = self.post(self.payload(token))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "invalid_quantity")
        self.assertIn("2", response.json()["message"])
        self.assertFalse(Order.objects.exists())

    def test_hidden_event_and_invalid_buyer_details_do_not_reserve(self):
        token = self.quote_token(1)
        invalid = self.post({**self.payload(token), "buyer_email": "bad"})
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("buyer_email", invalid.json()["fields"])
        self.event.status = "hidden"
        self.event.save(update_fields=["status"])
        hidden = self.post(self.payload(token))
        self.assertEqual(hidden.status_code, 409)
        self.assertEqual(hidden.json()["code"], "quote_changed")
        self.assertFalse(Order.objects.exists())
