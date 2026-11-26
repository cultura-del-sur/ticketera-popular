"""Concurrent backfills serialize on the performance and keep one mark per ticket."""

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
from checkout.models import Order, Ticket

from .paper_attendance import record_attendance
from .models import DoorControl, PaperAdmission, PaperSnapshot


@unittest.skipUnless(connection.vendor == "postgresql", "Requires PostgreSQL row locks")
class PostgreSQLPaperAttendanceRace(TransactionTestCase):
    def test_same_ticket_in_two_batches_has_one_admission(self):
        users = get_user_model()
        platform = users.objects.create_superuser("paper_race_platform", "platform@example.com", "pass")
        manager = users.objects.create_user("paper_race_manager", "manager@example.com", "pass")
        venue = Venue.objects.create(name="El Taller")
        access_services.grant_venue_admin(actor=platform, user=manager, venue=venue)
        event = Event.objects.create(venue=venue, title="Concierto", description="En vivo")
        now = timezone.now()
        performance = Performance.objects.create(event=event, starts_at=now + timedelta(days=1),
                                                 capacity=10, base_price_minor=10000)
        DoorControl.objects.create(performance=performance, mode=DoorControl.Mode.PAPER,
                                   online_sales_closed_at=now, closed_by=manager, locked_at=now)
        order = Order.objects.create(
            performance=performance, stage_id_snapshot=uuid.uuid4(), idempotency_key=uuid.uuid4(),
            request_fingerprint="x" * 64, buyer_name="Ana", buyer_email="ana@example.com",
            status=Order.Status.ISSUED, quantity=1, currency="ARS", unit_original_price_minor=10000,
            original_price_minor=10000, service_fee_minor=0, total_minor=10000,
            fee_kind="fixed", fee_value=0, payment_required=True,
            expires_at=now + timedelta(minutes=15), issued_at=now,
        )
        ticket = Ticket.objects.create(order=order, position=0, human_code="RACE1234",
                                       qr_token="qr-race", issued_at=now)
        PaperSnapshot.objects.create(performance=performance, generated_at=now, generated_by=manager,
                                     document={"confirmed_tickets": [{"ticket_id": str(ticket.id),
                                                                       "human_code": ticket.human_code,
                                                                       "buyer_name": "Ana", "position": 1,
                                                                       "order_quantity": 1}]})
        scope = {"actor": manager, "venue_id": venue.id, "event_id": event.id,
                 "performance_id": performance.id, "active_venue_id": venue.id}
        barrier = threading.Barrier(2)

        def submit():
            close_old_connections()
            try:
                barrier.wait(timeout=5)
                result = record_attendance(**scope, data={
                    "idempotency_key": str(uuid.uuid4()), "ticket_ids": [str(ticket.id)],
                    "actual_entry_at": (now + timedelta(seconds=1)).isoformat(),
                })
                return result["outcomes"][0]["result"]
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = [future.result(timeout=10) for future in [pool.submit(submit), pool.submit(submit)]]
        self.assertEqual(sorted(results), ["already_recorded", "saved"])
        self.assertEqual(PaperAdmission.objects.count(), 1)
