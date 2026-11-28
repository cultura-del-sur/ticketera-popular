from decimal import Decimal
import json
import hashlib
import uuid
from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from access.models import Venue
from catalog.models import Event, Performance, SalesStage
from coupons.models import Coupon
from pricing import services as pricing_services
from payments.models import PaymentDestination

from . import issuance, services
from .models import Order, Ticket


class InvitationIssuanceTests(TestCase):
    def setUp(self):
        now = timezone.now()
        venue = Venue.objects.create(name="El Taller")
        event = Event.objects.create(
            venue=venue, title="Invitaciones", description="Función",
            fee_kind="fixed", fee_value="10.00", max_tickets_per_order=3,
            status="public", publication_at=now - timedelta(days=1),
        )
        self.performance = Performance.objects.create(
            event=event, starts_at=now + timedelta(days=3), capacity=5,
            base_price="100.00", status="public", publication_at=now - timedelta(days=1),
        )
        self.stage = SalesStage.objects.create(
            performance=self.performance, position=0, opens_at=now - timedelta(days=1),
            price="100.00", allocation=5,
        )
        self.coupon = Coupon.objects.create(
            event=event, code="FREE100", kind="percent", value=10000, max_ticket_uses=5,
        )

    def reserve(self, quantity=1, *, coupon_code="FREE100", buyer_name="Javi"):
        token = pricing_services.quote(
            performance_id=self.performance.id, quantity=quantity, coupon_code=coupon_code,
        )["quote_token"]
        return services.reserve_order(performance_id=self.performance.id, data={
            "quote_token": token, "buyer_name": buyer_name,
            "buyer_email": "javi@example.com", "idempotency_key": str(uuid.uuid4()),
        })

    def confirm(self, order, token=None):
        return self.client.post(
            f"/api/v1/public/orders/{order.id}/confirm-invitation/",
            data=json.dumps({"access_token": token if token is not None else order.access_token}),
            content_type="application/json",
        )

    def test_free_confirmation_issues_one_ticket_per_admission_once(self):
        order = self.reserve(3)
        self.assertEqual(order.total, Decimal("0.00"))
        self.assertFalse(order.payment_required)
        first = self.confirm(order)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first["Cache-Control"], "no-store")
        payload = first.json()
        self.assertEqual(payload["order"]["status"], "issued")
        self.assertEqual(len(payload["tickets"]), 3)
        self.assertEqual({item["status"] for item in payload["tickets"]}, {"valid"})
        self.assertEqual({len(item["human_code"]) for item in payload["tickets"]}, {8})
        self.assertTrue(all(set(item["human_code"]) <= set(issuance.HUMAN_ALPHABET)
                            for item in payload["tickets"]))
        self.assertEqual(len({item["human_code"] for item in payload["tickets"]}), 3)
        self.assertEqual(len({item["qr_token"] for item in payload["tickets"]}), 3)
        self.assertTrue(all("Javi" not in item["qr_token"] and "@" not in item["qr_token"]
                            for item in payload["tickets"]))
        second = self.confirm(order)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json()["tickets"], payload["tickets"])
        self.coupon.refresh_from_db()
        self.assertEqual((self.coupon.reserved_uses, self.coupon.redeemed_uses), (0, 3))
        self.assertEqual(Ticket.objects.filter(order=order).count(), 3)

    def test_unknown_and_wrong_token_match_without_ticket_leak(self):
        order = self.reserve()
        wrong = self.confirm(order, token="wrong-token")
        unknown = self.client.post(
            f"/api/v1/public/orders/{uuid.uuid4()}/confirm-invitation/",
            data=json.dumps({"access_token": order.access_token}), content_type="application/json",
        )
        self.assertEqual(wrong.status_code, 404)
        self.assertEqual(wrong.json(), unknown.json())
        self.assertNotIn(order.buyer_name, str(wrong.json()))
        self.assertEqual(Ticket.objects.count(), 0)
        self.coupon.refresh_from_db()
        self.assertEqual((self.coupon.reserved_uses, self.coupon.redeemed_uses), (1, 0))

    def test_fixed_coupon_with_zero_fee_reserves_and_issues_without_payment_destination(self):
        self.performance.event.fee_value = 0
        self.performance.event.save(update_fields=["fee_value"])
        fixed = Coupon.objects.create(
            event=self.performance.event, code="FIJOGRATIS", kind="fixed",
            value="200.00", max_ticket_uses=2,
        )
        order = self.reserve(2, coupon_code=fixed.code)
        self.assertEqual(order.total, Decimal("0.00"))
        self.assertFalse(order.payment_required)
        self.assertEqual(PaymentDestination.objects.count(), 0)
        issued = self.confirm(order)
        self.assertEqual(issued.status_code, 200)
        self.assertEqual(issued.json()["order"]["status"], "issued")
        self.assertEqual(Ticket.objects.filter(order=order).count(), 2)
        fixed.refresh_from_db()
        self.assertEqual((fixed.reserved_uses, fixed.redeemed_uses), (0, 2))

    def test_expired_or_paid_order_cannot_issue_as_invitation(self):
        expired = self.reserve()
        Order.objects.filter(pk=expired.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        response = self.confirm(expired)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["code"], "expired_order")
        expired.refresh_from_db()
        self.assertEqual(expired.status, Order.Status.EXPIRED)
        self.coupon.refresh_from_db()
        self.assertEqual((self.coupon.reserved_uses, self.coupon.redeemed_uses), (0, 0))
        self.assertEqual(Ticket.objects.count(), 0)

        token = "payment-test-token"
        PaymentDestination.objects.create(
            venue=self.performance.event.venue, environment="test",
            expected_seller_id="seller-1", credential_ref="TICKETERA_TEST_MP_TOKEN",
            verified_seller_id="seller-1", credential_fingerprint=hashlib.sha256(token.encode()).hexdigest(),
            verified_at=timezone.now(),
        )
        with patch.dict("os.environ", {"TICKETERA_TEST_MP_TOKEN": token}):
            paid = self.reserve(coupon_code=None)
        response = self.confirm(paid)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["code"], "payment_required")
        self.assertEqual(Ticket.objects.count(), 0)

    def test_human_and_qr_collisions_retry_globally(self):
        first_order = self.reserve()
        first_ticket = issuance.confirm_invitation(order_id=first_order.id,
                                                   access_token=first_order.access_token)[1][0]
        second_order = self.reserve()
        with patch("checkout.issuance._new_human_code", side_effect=[first_ticket.human_code, "ABCDEFGH"]):
            second_ticket = issuance.confirm_invitation(
                order_id=second_order.id, access_token=second_order.access_token,
            )[1][0]
        self.assertEqual(second_ticket.human_code, "ABCDEFGH")
        third_order = self.reserve()
        with patch("checkout.issuance._new_qr_token", side_effect=[first_ticket.qr_token, "new-opaque-qr-token"]):
            third_ticket = issuance.confirm_invitation(
                order_id=third_order.id, access_token=third_order.access_token,
            )[1][0]
        self.assertEqual(third_ticket.qr_token, "new-opaque-qr-token")
        self.assertEqual(Ticket.objects.count(), 3)

    def test_collision_exhaustion_rolls_back_all_tickets_and_coupon_uses(self):
        first_order = self.reserve()
        first_ticket = issuance.confirm_invitation(order_id=first_order.id,
                                                   access_token=first_order.access_token)[1][0]
        second_order = self.reserve(2)
        with patch("checkout.issuance.IDENTIFIER_ATTEMPTS", 2), patch(
            "checkout.issuance._new_human_code", return_value=first_ticket.human_code,
        ):
            with self.assertRaises(RuntimeError):
                issuance.confirm_invitation(order_id=second_order.id,
                                            access_token=second_order.access_token)
        second_order.refresh_from_db()
        self.assertEqual(second_order.status, Order.Status.HELD)
        self.assertEqual(Ticket.objects.filter(order=second_order).count(), 0)
        self.coupon.refresh_from_db()
        self.assertEqual((self.coupon.reserved_uses, self.coupon.redeemed_uses), (2, 1))
