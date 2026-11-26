"""Real row-lock races; intentionally skipped by the isolated SQLite suite."""

import threading
import hashlib
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import patch

from django.db import connection, connections
from django.test import TransactionTestCase
from django.utils import timezone

from access.models import Venue
from catalog.models import Event, Performance, SalesStage
from coupons.models import Coupon
from pricing import services as pricing_services
from payments.models import PaymentDestination

from . import services
from .models import Order


@unittest.skipUnless(connection.vendor == "postgresql", "PostgreSQL row locks required")
class PostgreSQLReservationRaces(TransactionTestCase):
    def setUp(self):
        now = timezone.now()
        venue = Venue.objects.create(name="El Taller")
        token = "checkout-race-test-token"
        env = patch.dict("os.environ", {"TICKETERA_TEST_MP_TOKEN": token})
        env.start()
        self.addCleanup(env.stop)
        PaymentDestination.objects.create(
            venue=venue, environment="test", expected_seller_id="seller-1",
            credential_ref="TICKETERA_TEST_MP_TOKEN", verified_seller_id="seller-1",
            credential_fingerprint=hashlib.sha256(token.encode()).hexdigest(),
            verified_at=timezone.now(),
        )
        event = Event.objects.create(
            venue=venue, title="Música", description="En vivo",
            status="public", publication_at=now - timedelta(days=1),
            max_tickets_per_order=1,
        )
        self.performance = Performance.objects.create(
            event=event, starts_at=now + timedelta(days=3), capacity=1,
            base_price_minor=10000, status="public", publication_at=now - timedelta(days=1),
        )
        self.stage = SalesStage.objects.create(
            performance=self.performance, position=0, opens_at=now - timedelta(days=1),
            price_minor=10000, allocation=1,
        )
        self.coupon = Coupon.objects.create(
            event=event, code="RACEONE", kind="percent", value=5000, max_ticket_uses=1,
        )

    def _race(self, attempts):
        barrier = threading.Barrier(2)

        def run(performance_id, token):
            connections.close_all()
            barrier.wait(timeout=10)
            try:
                order = services.reserve_order(performance_id=performance_id, data={
                    "quote_token": token, "buyer_name": "Javi", "buyer_email": "javi@example.com",
                    "idempotency_key": str(uuid.uuid4()),
                })
                return ("created", str(order.id))
            except services.OrderError as error:
                return ("error", error.code)
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(run, performance_id, token) for performance_id, token in attempts]
            return [future.result(timeout=20) for future in futures]

    def test_last_ticket_is_reserved_once(self):
        token = pricing_services.quote(performance_id=self.performance.id, quantity=1)["quote_token"]
        outcomes = self._race([(self.performance.id, token), (self.performance.id, token)])
        self.assertEqual(sum(kind == "created" for kind, _ in outcomes), 1)
        self.assertEqual(Order.objects.count(), 1)
        self.stage.refresh_from_db()
        self.assertEqual(self.stage.claimed_quantity, 1)

    def test_last_coupon_use_across_two_performances_is_reserved_once(self):
        now = timezone.now()
        second = Performance.objects.create(
            event=self.performance.event, starts_at=now + timedelta(days=3), capacity=1,
            base_price_minor=10000, status="public", publication_at=now - timedelta(days=1),
        )
        SalesStage.objects.create(
            performance=second, position=0, opens_at=now - timedelta(days=1),
            price_minor=10000, allocation=1,
        )
        first_token = pricing_services.quote(
            performance_id=self.performance.id, quantity=1, coupon_code="RACEONE",
        )["quote_token"]
        second_token = pricing_services.quote(
            performance_id=second.id, quantity=1, coupon_code="RACEONE",
        )["quote_token"]
        outcomes = self._race([(self.performance.id, first_token), (second.id, second_token)])
        self.assertEqual(sum(kind == "created" for kind, _ in outcomes), 1)
        self.assertEqual(Order.objects.count(), 1)
        self.coupon.refresh_from_db()
        self.assertEqual(self.coupon.reserved_uses, 1)
