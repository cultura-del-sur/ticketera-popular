"""Database race proving that simultaneous scans admit a ticket once."""

import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connection, connections
from django.test import TransactionTestCase
from django.utils import timezone

from access.models import Venue
from catalog.models import Event, Performance

from .admission import admit_ticket
from .models import Admission, DoorAssignment
from .test_admission import issued_order


@unittest.skipUnless(connection.vendor == "postgresql", "Requires PostgreSQL row locks")
class PostgreSQLAdmissionRace(TransactionTestCase):
    def test_two_scans_have_one_first_admission(self):
        users = get_user_model()
        manager = users.objects.create_user("race_manager", "manager@example.com", "safe-pass-123")
        worker = users.objects.create_user("race_worker", "worker@example.com", "safe-pass-123")
        venue = Venue.objects.create(name="El Taller")
        event = Event.objects.create(venue=venue, title="Concierto", description="En vivo")
        performance = Performance.objects.create(
            event=event, starts_at=timezone.now() + timedelta(days=1),
            capacity=20, base_price_minor=10000,
        )
        DoorAssignment.objects.create(user=worker, performance=performance,
                                      granted_by=manager, granted_at=timezone.now())
        _, ticket = issued_order(performance)
        barrier = threading.Barrier(2)

        def scan():
            close_old_connections()
            try:
                barrier.wait(timeout=5)
                return admit_ticket(actor=worker, performance_id=performance.id, code=ticket.human_code)
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(scan) for _ in range(2)]
            results = [future.result(timeout=10) for future in futures]
        self.assertEqual(sorted(result["result"] for result in results),
                         ["admitted", "already_admitted"])
        self.assertEqual(results[0]["admitted_at"], results[1]["admitted_at"])
        self.assertEqual(Admission.objects.filter(ticket=ticket).count(), 1)
