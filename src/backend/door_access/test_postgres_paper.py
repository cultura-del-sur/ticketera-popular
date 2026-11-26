"""Printing and digital admission serialize on the same performance lock."""

import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connection, connections
from django.test import TransactionTestCase
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from catalog.models import Event, Performance

from . import admission, paper
from .models import Admission, DoorAssignment, DoorControl, PaperSnapshot
from .test_admission import issued_order


@unittest.skipUnless(connection.vendor == "postgresql", "Requires PostgreSQL row locks")
class PostgreSQLPaperModeRace(TransactionTestCase):
    def test_print_and_digital_mark_have_one_winning_mode(self):
        users = get_user_model()
        platform = users.objects.create_superuser("paper_race_platform", "platform@example.com", "safe-pass-123")
        manager = users.objects.create_user("paper_race_manager", "manager@example.com", "safe-pass-123")
        worker = users.objects.create_user("paper_race_worker", "worker@example.com", "safe-pass-123")
        venue = Venue.objects.create(name="El Taller")
        access_services.grant_venue_admin(actor=platform, user=manager, venue=venue)
        event = Event.objects.create(venue=venue, title="Concierto", description="En vivo")
        performance = Performance.objects.create(
            event=event, starts_at=timezone.now() + timedelta(days=1),
            capacity=20, base_price_minor=10000,
        )
        DoorAssignment.objects.create(user=worker, performance=performance,
                                      granted_by=manager, granted_at=timezone.now())
        _, ticket = issued_order(performance)
        scope = {"actor": manager, "venue_id": venue.id, "event_id": event.id,
                 "performance_id": performance.id, "active_venue_id": venue.id}
        body = {"performance_id": str(performance.id), "confirm": True}
        paper.close_online_sales(**scope, body=body)
        barrier = threading.Barrier(2)

        def print_list():
            close_old_connections()
            try:
                barrier.wait(timeout=5)
                try:
                    paper.print_snapshot(**scope, body=body)
                    return "paper"
                except paper.PaperError as error:
                    return error.code
            finally:
                connections.close_all()

        def admit():
            close_old_connections()
            try:
                barrier.wait(timeout=5)
                try:
                    return admission.admit_ticket(actor=worker, performance_id=performance.id,
                                                  code=ticket.human_code)["result"]
                except admission.AdmissionError as error:
                    return error.code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            paper_future = pool.submit(print_list)
            admit_future = pool.submit(admit)
            outcomes = {paper_future.result(timeout=10), admit_future.result(timeout=10)}
        self.assertIn(outcomes, ({"paper", "paper_mode"}, {"admitted", "digital_mode_locked"}))
        control = DoorControl.objects.get(performance=performance)
        if control.mode == DoorControl.Mode.PAPER:
            self.assertEqual(PaperSnapshot.objects.count(), 1)
            self.assertEqual(Admission.objects.count(), 0)
        else:
            self.assertEqual(PaperSnapshot.objects.count(), 0)
            self.assertEqual(Admission.objects.count(), 1)
