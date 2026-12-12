from decimal import Decimal
import json
import hashlib
import hmac
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connection
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from cash_sales.services import occupied_capacity
from catalog.models import Performance
from catalog.services import save_event
from checkout.models import Order, Ticket
from checkout.services import OrderError, reserve_order
from coupons.models import Coupon
from pricing.services import quote

from . import services
from .models import NotificationOutbox, PaymentAttempt, PaymentDestination, PaymentException, ProviderAdjustment
from .provider import MercadoPagoOrdersProvider, ProviderError, trusted_checkout_url


class FakeProvider:
    def __init__(self, seller_id="seller-1", checkout_url="https://www.mercadopago.com.ar/checkout/test"):
        self.seller_id = seller_id
        self.checkout_url = checkout_url
        self.calls = []

    def get_identity(self, *, access_token):
        self.calls.append(("identity", access_token))
        return self.seller_id

    def create_checkout_order(self, **kwargs):
        self.calls.append(("create", kwargs))
        return {"provider_order_id": "ORD-123", "checkout_url": self.checkout_url,
                "seller_id": self.seller_id}

    def get_order(self, *, access_token, provider_order_id):
        self.calls.append(("get_order", provider_order_id))
        return self.order_response


class PaymentStartTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.platform = users.objects.create_superuser("payment_platform", "platform@example.com", "safe-pass-123")
        self.manager = users.objects.create_user("payment_manager", "manager@example.com", "safe-pass-123")
        self.other = users.objects.create_user("payment_other", "other@example.com", "safe-pass-123")
        self.venue = Venue.objects.create(name="El Taller")
        self.other_venue = Venue.objects.create(name="Otra sala")
        access_services.grant_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        access_services.grant_venue_admin(actor=self.platform, user=self.other, venue=self.other_venue)
        self.env = patch.dict("os.environ", {"TICKETERA_TEST_MP_TOKEN": "private-test-token"})
        self.env.start()
        self.addCleanup(self.env.stop)
        now = timezone.now()
        self.event = save_event(
            actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id,
            data={"title": "Música", "description": "En vivo", "artists": [{"name": "Lula"}],
                  "service_charge": "0.00"},
        )
        self.event.status = "public"
        self.event.publication_at = now - timedelta(days=1)
        self.event.save(update_fields=["status", "publication_at"])
        self.performance = Performance.objects.create(
            event=self.event, starts_at=now + timedelta(days=3), capacity=5,
            base_price="100.00", status="public", publication_at=now - timedelta(days=1),
        )

    def login(self, user, venue):
        self.client.force_login(user)
        session = self.client.session
        session["active_venue_id"] = str(venue.id)
        session.save()

    def configure(self, expected="seller-1", ref="TICKETERA_TEST_MP_TOKEN"):
        return services.provision_destination(
            actor=self.platform, venue=self.venue, environment="test",
            expected_seller_id=expected, credential_ref=ref,
        )

    def ready(self):
        destination = self.configure()
        self.assertTrue(services.verify_destination(
            actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id,
            provider=FakeProvider(),
        )["ready"])
        return destination

    def reserve(self, *, coupon_code=None):
        token = quote(performance_id=self.performance.id, quantity=1, coupon_code=coupon_code)["quote_token"]
        return reserve_order(performance_id=self.performance.id, data={
            "quote_token": token, "buyer_name": "Javi", "buyer_email": "javi@example.com",
            "idempotency_key": str(uuid.uuid4()),
        })

    def test_missing_destination_blocks_paid_hold_and_reports_not_ready(self):
        self.login(self.manager, self.venue)
        status = self.client.get(f"/api/v1/venues/{self.venue.id}/payment-destination/")
        self.assertEqual(status.status_code, 200)
        self.assertEqual(status.json()["reason"], "not_configured")
        self.assertNotIn("private-test-token", str(status.json()))
        with self.assertRaises(OrderError) as context:
            self.reserve()
        self.assertEqual(context.exception.code, "payment_not_ready")
        self.assertFalse(Order.objects.exists())

    def test_verified_destination_is_scoped_and_secret_is_never_returned(self):
        self.configure()
        self.login(self.manager, self.venue)
        path = f"/api/v1/venues/{self.venue.id}/payment-destination/"
        self.assertEqual(self.client.get(path).json()["reason"], "credential_changed")
        with patch("payments.services.get_provider", return_value=FakeProvider()):
            verified = self.client.post(path + "verify/")
        self.assertTrue(verified.json()["ready"])
        self.assertNotIn("private-test-token", str(verified.json()))
        self.login(self.other, self.other_venue)
        denied = self.client.get(path)
        self.assertEqual(denied.status_code, 403)
        self.assertEqual(denied.json()["code"], "access_denied")

    def test_wrong_seller_and_rotated_secret_fail_closed(self):
        self.configure()
        status = services.verify_destination(
            actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id,
            provider=FakeProvider(seller_id="wrong"),
        )
        self.assertEqual(status["reason"], "seller_mismatch")
        self.ready()
        with patch.dict("os.environ", {"TICKETERA_TEST_MP_TOKEN": "rotated"}):
            status = services.destination_status(
                actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id,
            )
            self.assertFalse(status["ready"])
            self.assertEqual(status["reason"], "credential_changed")

    def test_paid_order_creates_one_attempt_and_return_does_not_issue(self):
        self.ready()
        order = self.reserve()
        fake = FakeProvider()
        path = f"/api/v1/public/orders/{order.id}/payment/"
        with patch("payments.services.get_provider", return_value=fake):
            first = self.client.post(path, data=json.dumps({"access_token": order.access_token}), content_type="application/json")
            second = self.client.post(path, data=json.dumps({"access_token": order.access_token}), content_type="application/json")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json(), second.json())
        self.assertEqual(first.json()["redirect_url"], fake.checkout_url)
        self.assertEqual(sum(call[0] == "create" for call in fake.calls), 1)
        self.assertEqual(PaymentAttempt.objects.count(), 1)
        attempt = PaymentAttempt.objects.get(order=order)
        self.assertEqual(attempt.amount, order.total)
        self.assertEqual(attempt.provider_order_id, "ORD-123")
        self.assertEqual(Ticket.objects.count(), 0)
        order.refresh_from_db()
        self.assertEqual(order.status, "held")
        status_url = f"/api/v1/public/orders/{order.id}/?status=approved&collection_status=approved"
        status = self.client.get(status_url, HTTP_AUTHORIZATION=f"Bearer {order.access_token}")
        self.assertEqual(status.status_code, 200)
        self.assertEqual(status.json()["payment"]["status"], "pending")
        self.assertEqual(status.json()["tickets"], [])
        self.assertNotIn("access_token", status.json())
        self.assertEqual(self.client.get(status_url).status_code, 404)
        Order.objects.filter(pk=order.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        expired_status = self.client.get(status_url, HTTP_AUTHORIZATION=f"Bearer {order.access_token}")
        self.assertEqual(expired_status.json()["status"], "expired")
        self.assertEqual(expired_status.json()["payment"]["status"], "pending")
        self.assertEqual(expired_status.json()["tickets"], [])

    def test_provider_receives_exact_stored_total_for_33_percent_coupon(self):
        self.ready()
        Performance.objects.filter(pk=self.performance.pk).update(base_price=Decimal("100.02"))
        Coupon.objects.create(
            event=self.event, code="PROMO33", kind="percent", value=3300, max_ticket_uses=1,
        )
        order = self.reserve(coupon_code="PROMO33")
        order.refresh_from_db()
        self.assertEqual(order.discount, Decimal("33.01"))
        self.assertEqual(order.total, Decimal("67.01"))

        response = {"id": "ORD-123", "checkout_url": "https://www.mercadopago.com.ar/checkout/test",
                    "user_id": "seller-1"}
        with patch("payments.provider._request", return_value=response) as request:
            services.start_payment(
                order_id=order.id, access_token=order.access_token, provider=MercadoPagoOrdersProvider(),
            )
        payload = request.call_args.kwargs["body"]
        self.assertEqual(payload["total_amount"], str(order.total))
        self.assertEqual(payload["items"][0]["unit_price"], str(order.total))
        self.assertEqual(PaymentAttempt.objects.get(order=order).amount, order.total)

    def test_expired_or_invitation_order_cannot_start_payment(self):
        self.ready()
        order = self.reserve()
        Order.objects.filter(pk=order.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        with self.assertRaises(services.PaymentError) as expired:
            services.start_payment(order_id=order.id, access_token=order.access_token, provider=FakeProvider())
        self.assertEqual(expired.exception.code, "hold_expired")
        self.assertFalse(PaymentAttempt.objects.exists())
        coupon = Coupon.objects.create(
            event=self.event, code="INVITE100", kind="percent", value=10000, max_ticket_uses=1,
        )
        invitation = self.reserve(coupon_code=coupon.code)
        with self.assertRaises(services.PaymentError) as free:
            services.start_payment(order_id=invitation.id, access_token=invitation.access_token, provider=FakeProvider())
        self.assertEqual(free.exception.code, "payment_not_required")

    def test_bad_redirect_and_provider_error_are_retryable_without_new_attempt(self):
        self.ready()
        order = self.reserve()
        fake = FakeProvider(checkout_url="https://evil.example/steal")
        with self.assertRaises(services.PaymentError) as invalid:
            services.start_payment(order_id=order.id, access_token=order.access_token, provider=fake)
        self.assertEqual(invalid.exception.code, "provider_unavailable")
        attempt = PaymentAttempt.objects.get(order=order)
        self.assertEqual(attempt.status, "provider_error")
        safe = FakeProvider()
        result = services.start_payment(order_id=order.id, access_token=order.access_token, provider=safe)
        self.assertEqual(result["redirect_url"], safe.checkout_url)
        self.assertEqual(PaymentAttempt.objects.count(), 1)
        self.assertEqual(PaymentAttempt.objects.get(order=order).provider_idempotency_key, attempt.provider_idempotency_key)

    def test_unknown_provider_outcome_retries_with_same_idempotency_key(self):
        self.ready()
        order = self.reserve()

        class TimeoutProvider(FakeProvider):
            def create_checkout_order(self, **kwargs):
                raise ProviderError("provider_unavailable")

        with self.assertRaises(services.PaymentError) as pending:
            services.start_payment(order_id=order.id, access_token=order.access_token,
                                   provider=TimeoutProvider())
        self.assertEqual(pending.exception.status, 503)
        attempt = PaymentAttempt.objects.get(order=order)
        self.assertEqual(attempt.status, "provider_error")
        fake = FakeProvider()
        services.start_payment(order_id=order.id, access_token=order.access_token, provider=fake)
        self.assertEqual(fake.calls[0][1]["idempotency_key"], attempt.provider_idempotency_key)
        self.assertEqual(PaymentAttempt.objects.count(), 1)

    def test_hold_expiring_during_provider_call_never_returns_redirect(self):
        self.ready()
        order = self.reserve()

        class SlowProvider(FakeProvider):
            def create_checkout_order(self, **kwargs):
                Order.objects.filter(pk=order.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
                return super().create_checkout_order(**kwargs)

        with self.assertRaises(services.PaymentError) as expired:
            services.start_payment(order_id=order.id, access_token=order.access_token,
                                   provider=SlowProvider())
        self.assertEqual(expired.exception.code, "hold_expired")
        attempt = PaymentAttempt.objects.get(order=order)
        self.assertEqual(attempt.status, "hold_expired")
        self.assertEqual(attempt.provider_order_id, "ORD-123")
        self.assertEqual(Ticket.objects.count(), 0)


class ProviderAdapterTests(TestCase):
    def test_amount_and_idempotency_are_exact_and_redirect_is_trusted(self):
        captured = {}

        def fake_request(**kwargs):
            captured.update(kwargs)
            return {"id": "ORD-123", "checkout_url": "https://www.mercadopago.com.ar/checkout/test", "user_id": "seller-1"}

        with patch("payments.provider._request", side_effect=fake_request):
            result = MercadoPagoOrdersProvider().create_checkout_order(
                access_token="secret", idempotency_key=uuid.uuid4(), order_id=uuid.uuid4(),
                amount="123.45", buyer_email="javi@example.com", title="Evento",
                return_base_url="https://ticketera.example",
            )
        self.assertEqual(captured["path"], "/v1/orders")
        self.assertEqual(captured["body"]["total_amount"], "123.45")
        self.assertEqual(captured["body"]["items"][0]["unit_price"], "123.45")
        self.assertEqual(captured["body"]["type"], "online")
        self.assertEqual(captured["body"]["processing_mode"], "manual")
        self.assertEqual(result["provider_order_id"], "ORD-123")
        self.assertTrue(trusted_checkout_url(result["checkout_url"]))
        self.assertFalse(trusted_checkout_url("https://mercadopago.com.ar.evil.example/checkout"))
        self.assertFalse(trusted_checkout_url("http://www.mercadopago.com.ar/checkout"))


class PaymentReconciliationTests(PaymentStartTests):
    # Reuse the paid-order fixture and its readiness setup.
    def prepare(self, *, coupon_code=None):
        from . import reconciliation
        self.ready()
        order = self.reserve(coupon_code=coupon_code)
        services.start_payment(order_id=order.id, access_token=order.access_token, provider=FakeProvider())
        attempt = PaymentAttempt.objects.get(order=order)
        fake = FakeProvider()
        fake.order_response = {
            "id": attempt.provider_order_id, "type": "online", "processing_mode": "manual",
            "external_reference": str(order.id), "user_id": "seller-1", "currency": "ARS",
            "total_amount": f"{order.total:.2f}",
            "total_paid_amount": "0.00", "status": "created", "status_detail": "created",
            "marketplace_fee": "1.23",
        }
        return reconciliation, order, attempt, fake

    def test_invitation_status_is_confirmed_without_payment_attempt(self):
        from checkout.issuance import confirm_invitation
        coupon = Coupon.objects.create(event=self.event, code="INVITACION", kind="percent",
                                       value=10000, max_ticket_uses=1)
        order = self.reserve(coupon_code=coupon.code)
        confirm_invitation(order_id=order.id, access_token=order.access_token)
        status = self.client.get(
            f"/api/v1/public/orders/{order.id}/", HTTP_AUTHORIZATION=f"Bearer {order.access_token}",
        ).json()
        self.assertEqual(status["status"], "issued")
        self.assertEqual(status["payment"]["status"], "not_required")
        self.assertEqual(len(status["tickets"]), 1)
        self.assertIsNone(status["payment"]["attempt_id"])

    def test_pending_failed_and_approved_issue_only_once(self):
        reconciliation, order, attempt, fake = self.prepare()
        status_url = f"/api/v1/public/orders/{order.id}/"
        headers = {"HTTP_AUTHORIZATION": f"Bearer {order.access_token}"}
        pending = reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        self.assertEqual(pending["payment_status"], "pending")
        self.assertEqual(Ticket.objects.count(), 0)
        self.assertEqual(self.client.get(status_url, **headers).json()["payment"]["status"], "pending")
        self.assertEqual(self.client.get(status_url, **headers).json()["tickets"], [])
        fake.order_response.pop("total_paid_amount")
        self.assertEqual(reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)["payment_status"], "pending")
        fake.order_response.update(status="failed", status_detail="processing_error")
        self.assertEqual(reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)["payment_status"], "failed")
        self.assertEqual(Ticket.objects.count(), 0)
        self.assertEqual(self.client.get(status_url, **headers).json()["payment"]["status"], "failed")
        fake.order_response["total_paid_amount"] = fake.order_response["total_amount"]
        fake.order_response.update(status="processed", status_detail="accredited",
                                   total_paid_amount=fake.order_response["total_amount"])
        result = reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        self.assertEqual(result["tickets_issued"], 1)
        self.assertEqual(result["order_status"], "issued")
        confirmed = self.client.get(status_url, **headers).json()
        self.assertEqual(confirmed["payment"]["status"], "approved")
        self.assertEqual(len(confirmed["tickets"]), 1)
        self.assertEqual(confirmed["venue_id"], str(self.venue.id))
        self.assertEqual(confirmed["event_id"], str(self.event.id))
        ids = list(Ticket.objects.values_list("id", flat=True))
        reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        self.assertEqual(list(Ticket.objects.values_list("id", flat=True)), ids)
        self.assertEqual(NotificationOutbox.objects.filter(order=order).count(), 2)
        self.assertEqual(NotificationOutbox.objects.get(order=order, kind="buyer_confirmation").state, "pending")
        self.assertEqual(NotificationOutbox.objects.get(order=order, kind="venue_sale").state, "held_for_policy")
        attempt.refresh_from_db()
        self.assertEqual(attempt.provider_marketplace_fee, Decimal("1.23"))
        self.assertIsNone(attempt.processor_deduction)
        order.refresh_from_db()
        self.assertEqual(order.total, attempt.amount)
        fake.order_response.update(status="processing", status_detail="in_process")
        self.assertEqual(reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)["payment_status"], "approved")

    def test_mismatched_provider_data_never_issues(self):
        reconciliation, order, attempt, fake = self.prepare()
        fake.order_response.update(status="processed", status_detail="accredited",
                                   total_paid_amount=fake.order_response["total_amount"], user_id="other")
        with self.assertRaises(services.PaymentError) as mismatch:
            reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        self.assertEqual(mismatch.exception.code, "provider_mismatch")
        self.assertEqual(Ticket.objects.count(), 0)

    def test_approved_coupon_redeems_once(self):
        coupon = Coupon.objects.create(event=self.event, code="DIEZ", kind="percent", value=1000,
                                       max_ticket_uses=2)
        reconciliation, order, attempt, fake = self.prepare(coupon_code=coupon.code)
        coupon.refresh_from_db()
        self.assertEqual(coupon.reserved_uses, 1)
        fake.order_response.update(status="processed", status_detail="accredited",
                                   total_paid_amount=fake.order_response["total_amount"])
        reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        coupon.refresh_from_db()
        self.assertEqual(coupon.reserved_uses, 0)
        self.assertEqual(coupon.redeemed_uses, 1)
        self.assertEqual(Ticket.objects.filter(order=order).count(), 1)

    def test_expired_approval_reacquires_and_issues_at_locked_terms(self):
        reconciliation, order, attempt, fake = self.prepare()
        original_total = order.total
        self.performance.base_price = Decimal("250.00")
        self.performance.save(update_fields=["base_price"])
        Order.objects.filter(pk=order.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        fake.order_response.update(status="processed", status_detail="accredited",
                                   total_paid_amount=fake.order_response["total_amount"])
        result = reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        self.assertEqual(result["payment_status"], "approved")
        self.assertEqual(result["tickets_issued"], 1)
        order.refresh_from_db()
        self.assertEqual(order.status, "issued")
        self.assertEqual(order.total, original_total)
        self.assertIsNotNone(order.late_reacquired_at)
        self.assertIsNotNone(order.released_at)

    def test_late_approval_with_no_capacity_is_paid_unfulfilled_once(self):
        reconciliation, order, attempt, fake = self.prepare()
        Order.objects.filter(pk=order.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        for _ in range(5):
            self.reserve()
        fake.order_response.update(status="processed", status_detail="accredited",
                                   total_paid_amount=fake.order_response["total_amount"])
        first = reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        second = reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        self.assertEqual(first["order_status"], "paid_unfulfilled")
        self.assertEqual(second["order_status"], "paid_unfulfilled")
        self.assertEqual(second["tickets_issued"], 0)
        buyer_status = self.client.get(
            f"/api/v1/public/orders/{order.id}/", HTTP_AUTHORIZATION=f"Bearer {order.access_token}",
        ).json()
        self.assertEqual(buyer_status["status"], "paid_unfulfilled")
        self.assertEqual(buyer_status["payment"]["status"], "approved")
        self.assertEqual(buyer_status["tickets"], [])
        self.assertEqual(PaymentException.objects.filter(order=order).count(), 1)
        self.assertEqual(PaymentException.objects.get(order=order).reason, "capacity_unavailable")
        self.assertEqual(Ticket.objects.filter(order=order).count(), 0)
        Order.objects.filter(performance=self.performance, status="held").update(
            expires_at=timezone.now() - timedelta(seconds=1),
        )
        third = reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        self.assertEqual(third["order_status"], "paid_unfulfilled")
        self.assertEqual(PaymentException.objects.filter(order=order).count(), 1)
        self.login(self.other, self.other_venue)
        path = f"/api/v1/venues/{self.venue.id}/payment-exceptions/"
        self.assertEqual(self.client.get(path).status_code, 403)
        self.login(self.manager, self.venue)
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["exceptions"][0]["order_id"], str(order.id))
        self.assertEqual(response.json()["exceptions"][0]["buyer_email"], order.buyer_email)

    def test_late_approval_with_consumed_coupon_keeps_exception_without_claim(self):
        coupon = Coupon.objects.create(event=self.event, code="ULTIMO", kind="percent",
                                       value=1000, max_ticket_uses=1)
        reconciliation, order, attempt, fake = self.prepare(coupon_code=coupon.code)
        Order.objects.filter(pk=order.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        replacement = self.reserve(coupon_code=coupon.code)
        fake.order_response.update(status="processed", status_detail="accredited",
                                   total_paid_amount=fake.order_response["total_amount"])
        result = reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        self.assertEqual(result["order_status"], "paid_unfulfilled")
        self.assertEqual(PaymentException.objects.get(order=order).reason, "coupon_unavailable")
        coupon.refresh_from_db()
        self.assertEqual(coupon.reserved_uses, 1)
        self.assertEqual(coupon.redeemed_uses, 0)
        self.assertEqual(Ticket.objects.filter(order=order).count(), 0)
        self.assertEqual(replacement.status, "held")

    def test_late_approval_before_rescheduled_opening_does_not_issue(self):
        reconciliation, order, attempt, fake = self.prepare()
        self.performance.sales_open_at = timezone.now() + timedelta(days=1)
        self.performance.save(update_fields=["sales_open_at"])
        Order.objects.filter(pk=order.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        fake.order_response.update(status="processed", status_detail="accredited",
                                   total_paid_amount=fake.order_response["total_amount"])
        self.assertEqual(reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)["order_status"], "paid_unfulfilled")
        self.assertEqual(PaymentException.objects.get(order=order).reason, "sales_closed")
        self.assertEqual(Ticket.objects.filter(order=order).count(), 0)

    def test_late_approval_after_performance_start_is_sales_closed(self):
        reconciliation, order, attempt, fake = self.prepare()
        Order.objects.filter(pk=order.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        self.performance.starts_at = timezone.now() - timedelta(seconds=1)
        self.performance.save(update_fields=["starts_at"])
        fake.order_response.update(status="processed", status_detail="accredited",
                                   total_paid_amount=fake.order_response["total_amount"])
        result = reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        self.assertEqual(result["order_status"], "paid_unfulfilled")
        self.assertEqual(PaymentException.objects.get(order=order).reason, "sales_closed")
        self.assertEqual(Ticket.objects.filter(order=order).count(), 0)

    def test_refund_chargeback_and_cancellation_are_append_only_facts(self):
        reconciliation, order, attempt, fake = self.prepare()
        fake.order_response.update(status="processed", status_detail="accredited",
                                   total_paid_amount=fake.order_response["total_amount"])
        reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        ticket = Ticket.objects.get(order=order)
        fake.order_response.update(status_detail="partially_refunded", transactions={
            "refunds": [{"id": "REF-1", "amount": "12.34", "status": "processed"}],
            "chargebacks": [{"id": "CBK-1", "status": "in_process"}],
        })
        reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        fake.order_response.update(status="canceled", status_detail="canceled")
        reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        self.assertEqual(ProviderAdjustment.objects.filter(attempt=attempt).count(), 3)
        self.assertEqual(ProviderAdjustment.objects.get(attempt=attempt, kind="refund").amount, Decimal("12.34"))
        self.assertIsNone(ProviderAdjustment.objects.get(attempt=attempt, kind="chargeback").amount)
        self.assertIsNone(ProviderAdjustment.objects.get(attempt=attempt, kind="cancellation").amount)
        attempt.refresh_from_db()
        order.refresh_from_db()
        ticket.refresh_from_db()
        self.assertEqual(attempt.outcome, "approved")
        self.assertEqual(order.status, "issued")
        self.assertEqual(ticket.status, "valid")

    def test_refund_state_without_resource_id_is_retained_without_invented_amount(self):
        reconciliation, order, attempt, fake = self.prepare()
        fake.order_response.update(status="processed", status_detail="accredited",
                                   total_paid_amount=fake.order_response["total_amount"])
        reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        fake.order_response.update(status="refunded", status_detail="refunded")
        reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        adjustment = ProviderAdjustment.objects.get(attempt=attempt, kind="refund")
        self.assertIsNone(adjustment.amount)
        self.assertTrue(adjustment.provider_resource_id.startswith("order-state:"))
        order.refresh_from_db()
        self.assertEqual(order.status, "issued")
        self.assertEqual(Ticket.objects.get(order=order).status, "valid")

    def test_signed_webhook_and_active_venue_staff_refresh(self):
        reconciliation, order, attempt, fake = self.prepare()
        attempt.destination.webhook_secret_ref = "TICKETERA_TEST_MP_WEBHOOK"
        attempt.destination.save(update_fields=["webhook_secret_ref"])
        fake.order_response.update(status="processed", status_detail="accredited",
                                   total_paid_amount=fake.order_response["total_amount"])
        path = "/api/v1/public/payments/mercadopago/webhook/?type=order&data.id=ORD-123"
        timestamp, request_id = str(int(timezone.now().timestamp() * 1000)), "request-123"
        manifest = f"id:ORD-123;request-id:{request_id};ts:{timestamp};"
        digest = hmac.new(b"webhook-secret", manifest.encode(), hashlib.sha256).hexdigest()
        with patch.dict("os.environ", {"TICKETERA_TEST_MP_WEBHOOK": "webhook-secret"}), patch(
            "payments.reconciliation.get_provider", return_value=fake,
        ):
            self.assertEqual(self.client.post(path, HTTP_X_SIGNATURE="ts=1,v1=bad", HTTP_X_REQUEST_ID=request_id).status_code, 401)
            old_timestamp = "1742505638683"
            old_manifest = f"id:ORD-123;request-id:{request_id};ts:{old_timestamp};"
            old_digest = hmac.new(b"webhook-secret", old_manifest.encode(), hashlib.sha256).hexdigest()
            self.assertEqual(self.client.post(path, HTTP_X_SIGNATURE=f"ts={old_timestamp},v1={old_digest}", HTTP_X_REQUEST_ID=request_id).status_code, 401)
            self.assertEqual(Ticket.objects.count(), 0)
            response = self.client.post(path, HTTP_X_SIGNATURE=f"ts={timestamp},v1={digest}", HTTP_X_REQUEST_ID=request_id)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(self.client.post(path, HTTP_X_SIGNATURE=f"ts={timestamp},v1={digest}", HTTP_X_REQUEST_ID=request_id).status_code, 200)
        self.assertEqual(Ticket.objects.count(), 1)
        self.login(self.other, self.other_venue)
        staff_path = f"/api/v1/venues/{self.venue.id}/orders/{order.id}/reconcile/"
        self.assertEqual(self.client.post(staff_path).status_code, 403)
        self.login(self.manager, self.venue)
        with patch("payments.reconciliation.get_provider", return_value=fake):
            self.assertEqual(self.client.post(staff_path).status_code, 200)
        self.assertEqual(Ticket.objects.count(), 1)

    def test_webhook_signature_accepts_order_id_as_received_or_lowercased(self):
        reconciliation, order, attempt, fake = self.prepare()
        attempt.destination.webhook_secret_ref = "TICKETERA_TEST_MP_WEBHOOK"
        attempt.destination.save(update_fields=["webhook_secret_ref"])
        timestamp, request_id = str(int(timezone.now().timestamp() * 1000)), "request-123"

        def signature(signed_id, secret=b"webhook-secret"):
            manifest = f"id:{signed_id};request-id:{request_id};ts:{timestamp};"
            return f"ts={timestamp},v1={hmac.new(secret, manifest.encode(), hashlib.sha256).hexdigest()}"

        def verify(value):
            return reconciliation.verify_webhook(provider_order_id="ORD-123", topic="order",
                                                 signature=value, request_id=request_id)

        with patch.dict("os.environ", {"TICKETERA_TEST_MP_WEBHOOK": "webhook-secret"}):
            self.assertEqual(verify(signature("ORD-123")), attempt.id)
            self.assertEqual(verify(signature("ord-123")), attempt.id)
            for rejected in (signature("ORD-124"), signature("ord-123", secret=b"other-secret")):
                with self.assertRaises(services.PaymentError) as raised:
                    verify(rejected)
                self.assertEqual(raised.exception.status, 401)

    def test_outbox_failure_rolls_back_issuance_and_approval(self):
        reconciliation, order, attempt, fake = self.prepare()
        fake.order_response.update(status="processed", status_detail="accredited",
                                   total_paid_amount=fake.order_response["total_amount"])
        with patch("payments.outbox.enqueue_issued_order", side_effect=RuntimeError("outbox unavailable")):
            with self.assertRaises(RuntimeError):
                reconciliation.reconcile_attempt(attempt_id=attempt.id, provider=fake)
        order.refresh_from_db()
        attempt.refresh_from_db()
        self.assertEqual(order.status, "held")
        self.assertEqual(attempt.outcome, "unknown")
        self.assertEqual(Ticket.objects.count(), 0)


class ConcurrentPaymentReconciliationTests(TransactionTestCase):
    # TransactionTestCase permits independent connections and actual row locks.
    setUp = PaymentStartTests.setUp
    configure = PaymentStartTests.configure
    ready = PaymentStartTests.ready
    reserve = PaymentStartTests.reserve
    prepare = PaymentReconciliationTests.prepare

    def second_attempt(self):
        order = self.reserve()

        class SecondProvider(FakeProvider):
            def create_checkout_order(self, **kwargs):
                value = super().create_checkout_order(**kwargs)
                value["provider_order_id"] = "ORD-456"
                return value

        services.start_payment(order_id=order.id, access_token=order.access_token,
                               provider=SecondProvider())
        attempt = PaymentAttempt.objects.get(order=order)
        response = {
            "id": attempt.provider_order_id, "type": "online", "processing_mode": "manual",
            "external_reference": str(order.id), "user_id": "seller-1", "currency": "ARS",
            "total_amount": f"{order.total:.2f}",
            "total_paid_amount": f"{order.total:.2f}",
            "status": "processed", "status_detail": "accredited",
        }
        return order, attempt, response

    def test_two_approvals_issue_one_set_of_tickets_coupon_and_outbox(self):
        if connection.vendor != "postgresql":
            self.skipTest("SELECT FOR UPDATE concurrency requires PostgreSQL")
        coupon = Coupon.objects.create(event=self.event, code="CONCURRENT", kind="percent",
                                       value=1000, max_ticket_uses=2)
        reconciliation, order, attempt, fake = self.prepare(coupon_code=coupon.code)
        fake.order_response.update(status="processed", status_detail="accredited",
                                   total_paid_amount=fake.order_response["total_amount"])
        barrier = Barrier(2)

        class OverlappingProvider:
            def get_order(self, **kwargs):
                barrier.wait(timeout=10)
                return dict(fake.order_response)

        def reconcile():
            close_old_connections()
            try:
                return reconciliation.reconcile_attempt(
                    attempt_id=attempt.id, provider=OverlappingProvider(),
                )
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(reconcile) for _ in range(2)]
            outcomes = [future.result(timeout=15) for future in futures]

        self.assertEqual([item["payment_status"] for item in outcomes], ["approved", "approved"])
        self.assertEqual([item["tickets_issued"] for item in outcomes], [1, 1])
        order.refresh_from_db()
        coupon.refresh_from_db()
        attempt.refresh_from_db()
        self.assertEqual(order.status, "issued")
        self.assertEqual(attempt.outcome, "approved")
        self.assertEqual(Ticket.objects.filter(order=order).count(), 1)
        self.assertEqual(coupon.reserved_uses, 0)
        self.assertEqual(coupon.redeemed_uses, 1)
        self.assertEqual(NotificationOutbox.objects.filter(order=order).count(), 2)

    def test_two_late_approvals_compete_for_last_capacity(self):
        if connection.vendor != "postgresql":
            self.skipTest("SELECT FOR UPDATE concurrency requires PostgreSQL")
        reconciliation, first_order, first_attempt, first_fake = self.prepare()
        second_order, second_attempt, second_response = self.second_attempt()
        first_fake.order_response.update(status="processed", status_detail="accredited",
                                         total_paid_amount=first_fake.order_response["total_amount"])
        Order.objects.filter(pk__in=[first_order.pk, second_order.pk]).update(
            expires_at=timezone.now() - timedelta(seconds=1),
        )
        for _ in range(4):
            self.reserve()
        responses = {first_attempt.provider_order_id: first_fake.order_response,
                     second_attempt.provider_order_id: second_response}
        barrier = Barrier(2)

        class OverlappingProvider:
            def get_order(self, *, provider_order_id, **kwargs):
                barrier.wait(timeout=10)
                return dict(responses[provider_order_id])

        def reconcile(attempt_id):
            close_old_connections()
            try:
                return reconciliation.reconcile_attempt(
                    attempt_id=attempt_id, provider=OverlappingProvider(),
                )
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(reconcile, attempt.id) for attempt in (first_attempt, second_attempt)]
            outcomes = [future.result(timeout=15) for future in futures]
        self.assertEqual({result["order_status"] for result in outcomes}, {"issued", "paid_unfulfilled"})
        self.assertEqual(sum(result["tickets_issued"] for result in outcomes), 1)
        self.assertEqual(Ticket.objects.filter(order__in=[first_order, second_order]).count(), 1)
        self.assertEqual(PaymentException.objects.filter(order__in=[first_order, second_order]).count(), 1)
        self.assertEqual(occupied_capacity(self.performance), 5)

    def test_late_approval_competes_with_new_reservation_for_last_capacity(self):
        if connection.vendor != "postgresql":
            self.skipTest("SELECT FOR UPDATE concurrency requires PostgreSQL")
        reconciliation, late_order, attempt, fake = self.prepare()
        Order.objects.filter(pk=late_order.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        for _ in range(4):
            self.reserve()
        token = quote(performance_id=self.performance.id, quantity=1)["quote_token"]
        fake.order_response.update(status="processed", status_detail="accredited",
                                   total_paid_amount=fake.order_response["total_amount"])
        barrier = Barrier(2)

        class OverlappingProvider:
            def get_order(self, **kwargs):
                barrier.wait(timeout=10)
                return dict(fake.order_response)

        def reconcile():
            close_old_connections()
            try:
                return reconciliation.reconcile_attempt(attempt_id=attempt.id,
                                                        provider=OverlappingProvider())
            finally:
                close_old_connections()

        def reserve_last():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                return reserve_order(performance_id=self.performance.id, data={
                    "quote_token": token, "buyer_name": "Otra persona",
                    "buyer_email": "otra@example.com", "idempotency_key": str(uuid.uuid4()),
                })
            except OrderError as error:
                return error
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as executor:
            late_future = executor.submit(reconcile)
            new_future = executor.submit(reserve_last)
            late_result = late_future.result(timeout=15)
            new_result = new_future.result(timeout=15)
        if isinstance(new_result, Order):
            self.assertEqual(late_result["order_status"], "paid_unfulfilled")
        else:
            self.assertEqual(new_result.code, "quote_changed")
            self.assertEqual(late_result["order_status"], "issued")
        self.assertEqual(occupied_capacity(self.performance), 5)
        self.assertEqual(Ticket.objects.filter(order=late_order).count() + int(isinstance(new_result, Order)), 1)
