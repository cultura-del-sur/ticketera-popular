"""Connected cash and online reservations share one physical capacity lock."""

import hashlib
import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connection, connections
from django.test import TransactionTestCase
from django.utils import timezone

from access.models import Venue
from catalog.models import Event, Performance, SalesStage
from checkout.models import Order
from checkout.services import OrderError, reserve_order
from door_access.models import DoorAssignment
from payments.models import PaymentDestination
from pricing.services import quote

from .models import CashAdmission, CashSale
from .services import CashSaleError, record_connected_sale


@unittest.skipUnless(connection.vendor == "postgresql", "Requires PostgreSQL row locks")
class PostgreSQLCashSaleRaces(TransactionTestCase):
    def setUp(self):
        users = get_user_model()
        self.manager = users.objects.create_user("cash-race-manager", "manager@example.com", "safe-pass-123")
        self.worker = users.objects.create_user("cash-race-worker", "worker@example.com", "safe-pass-123")
        venue = Venue.objects.create(name="El Taller", timezone="UTC")
        token = "cash-race-provider-token"
        self.provider_env = patch.dict("os.environ", {"CASH_RACE_MP_TOKEN": token})
        self.provider_env.start()
        self.addCleanup(self.provider_env.stop)
        PaymentDestination.objects.create(
            venue=venue, environment="test", expected_seller_id="seller-1",
            credential_ref="CASH_RACE_MP_TOKEN", verified_seller_id="seller-1",
            credential_fingerprint=hashlib.sha256(token.encode()).hexdigest(),
            verified_at=timezone.now(),
        )
        now = timezone.now()
        event = Event.objects.create(venue=venue, title="Obra", description="Obra",
                                     status="public", publication_at=now - timedelta(days=1),
                                     max_tickets_per_order=1)
        self.performance = Performance.objects.create(
            event=event, starts_at=now + timedelta(hours=2), capacity=1,
            base_price_minor=10000, status="public", publication_at=now - timedelta(days=1),
        )
        self.stage = SalesStage.objects.create(
            performance=self.performance, position=0, opens_at=now - timedelta(days=1),
            price_minor=10000, allocation=1,
        )
        DoorAssignment.objects.create(user=self.worker, performance=self.performance,
                                      granted_at=now, granted_by=self.manager)

    def _cash(self, barrier, key):
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            try:
                record_connected_sale(actor=self.worker, performance_id=self.performance.id,
                                      data={"idempotency_key": str(key), "quantity": 1,
                                            "collected_minor": 10000},
                                      now=self.performance.starts_at)
                return "cash"
            except CashSaleError as error:
                return error.code
        finally:
            connections.close_all()

    def test_two_cash_sales_for_final_place_create_one_admission(self):
        barrier = threading.Barrier(2)
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(self._cash, barrier, uuid.uuid4())
            second = pool.submit(self._cash, barrier, uuid.uuid4())
            outcomes = {first.result(timeout=20), second.result(timeout=20)}
        self.assertEqual(outcomes, {"cash", "capacity_exhausted"})
        self.assertEqual(CashSale.objects.count(), 1)
        self.assertEqual(CashAdmission.objects.count(), 1)

    def test_cash_and_online_reservation_cannot_claim_same_final_place(self):
        token = quote(performance_id=self.performance.id, quantity=1)["quote_token"]
        barrier = threading.Barrier(2)

        def online():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                try:
                    reserve_order(performance_id=self.performance.id, data={
                        "quote_token": token, "buyer_name": "Javi",
                        "buyer_email": "javi@example.com", "idempotency_key": str(uuid.uuid4()),
                    })
                    return "online"
                except OrderError as error:
                    return error.code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            cash_future = pool.submit(self._cash, barrier, uuid.uuid4())
            online_future = pool.submit(online)
            outcomes = {cash_future.result(timeout=20), online_future.result(timeout=20)}
        self.assertEqual(len(outcomes), 2)
        self.assertEqual(CashSale.objects.count() + Order.objects.count(), 1)
        self.assertEqual(CashAdmission.objects.count(), CashSale.objects.count())
        self.stage.refresh_from_db()
        self.assertEqual(self.stage.claimed_quantity + CashSale.objects.count(), 1)
