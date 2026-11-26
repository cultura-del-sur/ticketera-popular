"""Concurrent pending-buyer decisions cannot over-record entry."""

import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connection, connections
from django.test import TransactionTestCase
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from catalog.models import Event, Performance
from checkout.models import Order
from payments.models import PaymentAttempt, PaymentDestination

from . import pending_decision
from .models import DoorControl, PaperSnapshot, PendingBuyerDecision, PendingBuyerDoorAdmission


@unittest.skipUnless(connection.vendor == "postgresql", "Requires PostgreSQL row locks")
class PostgreSQLPendingDecisionRace(TransactionTestCase):
    def test_simultaneous_entry_decisions_do_not_exceed_order_quantity(self):
        users = get_user_model()
        platform = users.objects.create_superuser("decision_platform", "platform@example.com", "safe-pass-123")
        manager = users.objects.create_user("decision_manager", "manager@example.com", "safe-pass-123")
        venue = Venue.objects.create(name="El Taller")
        access_services.grant_venue_admin(actor=platform, user=manager, venue=venue)
        event = Event.objects.create(venue=venue, title="Concierto", description="En vivo")
        performance = Performance.objects.create(event=event, starts_at=timezone.now() + timedelta(days=1),
                                                 capacity=10, base_price_minor=10000)
        now = timezone.now()
        DoorControl.objects.create(performance=performance, mode=DoorControl.Mode.PAPER,
                                   online_sales_closed_at=now, closed_by=manager, locked_at=now)
        order = Order.objects.create(
            performance=performance, stage_id_snapshot=uuid.uuid4(),
            idempotency_key=uuid.uuid4(), request_fingerprint="x" * 64,
            buyer_name="Pablo", buyer_email="pablo@example.com", status=Order.Status.HELD,
            quantity=1, currency="ARS", unit_original_price_minor=10000,
            original_price_minor=10000, service_fee_minor=0, total_minor=10000,
            fee_kind="fixed", fee_value=0, payment_required=True,
            expires_at=now + timedelta(minutes=15),
        )
        destination = PaymentDestination.objects.create(
            venue=venue, environment="test", expected_seller_id="seller-1", credential_ref="TEST_TOKEN",
        )
        PaymentAttempt.objects.create(order=order, destination=destination, amount_minor=10000,
                                      started_at=now, outcome=PaymentAttempt.Outcome.PENDING)
        PaperSnapshot.objects.create(performance=performance, generated_at=now,
                                     generated_by=manager, document={"pending_attempts": [
                                         {"order_id": str(order.id), "buyer_name": "Pablo",
                                          "quantity": 1, "payment_state": "pending"},
                                     ]})
        scope = {"actor": manager, "venue_id": venue.id, "event_id": event.id,
                 "performance_id": performance.id, "active_venue_id": venue.id,
                 "order_id": order.id}
        barrier = threading.Barrier(2)

        def decide():
            close_old_connections()
            try:
                barrier.wait(timeout=5)
                try:
                    result = pending_decision.record_decision(
                        **scope, data={"idempotency_key": str(uuid.uuid4()),
                                       "choice": "admit", "entered_quantity": 1,
                                       "context": "Ingreso manual autorizado en puerta"},
                    )
                    return result["id"]
                except pending_decision.PendingDecisionError as error:
                    return error.code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = [future.result(timeout=10) for future in [pool.submit(decide), pool.submit(decide)]]
        self.assertEqual(results.count("quantity_exceeded"), 1)
        self.assertEqual(PendingBuyerDecision.objects.count(), 1)
        self.assertEqual(PendingBuyerDoorAdmission.objects.count(), 1)
