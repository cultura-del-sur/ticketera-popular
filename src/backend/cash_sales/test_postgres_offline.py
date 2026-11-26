"""Offline backfills serialize on the performance and preserve warning snapshots."""

import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connection, connections
from django.test import TransactionTestCase
from django.utils import timezone

from access.models import Venue
from access.services import grant_venue_admin
from catalog.models import Event, Performance

from .models import CashAdmission, CashSale
from .services import record_offline_sale


@unittest.skipUnless(connection.vendor == "postgresql", "Requires PostgreSQL row locks")
class PostgreSQLOfflineRaces(TransactionTestCase):
    def setUp(self):
        users = get_user_model()
        platform = users.objects.create_superuser("offline-race-platform", "platform@example.com", "password")
        self.manager = users.objects.create_user("offline-race-manager", "manager@example.com", "password")
        venue = Venue.objects.create(name="Taller", timezone="UTC")
        grant_venue_admin(actor=platform, user=self.manager, venue=venue)
        event = Event.objects.create(venue=venue, title="Obra", description="Obra")
        self.performance = Performance.objects.create(event=event, starts_at=timezone.now() - timedelta(days=1),
                                                      capacity=1, base_price_minor=100)
        self.scope = {"actor": self.manager, "venue_id": venue.id, "event_id": event.id,
                      "performance_id": self.performance.id, "active_venue_id": str(venue.id)}
        self.day = self.performance.starts_at.date().isoformat()

    def _record(self, barrier, key):
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            return record_offline_sale(**self.scope, data={"idempotency_key": str(key),
                "quantity": 1, "collected_minor": 100, "occurred_on": self.day})
        finally:
            connections.close_all()

    def test_same_key_creates_one_sale_and_admission(self):
        barrier = threading.Barrier(2)
        key = uuid.uuid4()
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(self._record, barrier, key)
            second = pool.submit(self._record, barrier, key)
            results = [first.result(timeout=20), second.result(timeout=20)]
        self.assertEqual(results[0], results[1])
        self.assertEqual(CashSale.objects.count(), 1)
        self.assertEqual(CashAdmission.objects.count(), 1)

    def test_distinct_keys_both_save_and_second_snapshots_overage(self):
        barrier = threading.Barrier(2)
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(self._record, barrier, uuid.uuid4())
            second = pool.submit(self._record, barrier, uuid.uuid4())
            first.result(timeout=20)
            second.result(timeout=20)
        self.assertEqual(CashSale.objects.count(), 2)
        self.assertEqual(CashAdmission.objects.count(), 2)
        self.assertEqual(set(CashSale.objects.values_list("over_capacity_by", flat=True)), {0, 1})
