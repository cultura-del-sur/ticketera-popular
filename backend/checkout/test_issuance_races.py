"""Confirm the order lock serializes duplicate invitation signals on PostgreSQL."""

import threading
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from django.db import connection, connections
from django.test import TransactionTestCase
from django.utils import timezone

from access.models import Venue
from catalog.models import Event, Performance, SalesStage
from coupons.models import Coupon
from pricing import services as pricing_services

from . import issuance, services
from .models import Ticket


@unittest.skipUnless(connection.vendor == "postgresql", "PostgreSQL row locks required")
class PostgreSQLInvitationRace(TransactionTestCase):
    def test_same_invitation_confirms_once(self):
        now = timezone.now()
        venue = Venue.objects.create(name="El Taller")
        event = Event.objects.create(
            venue=venue, title="Obra", description="Invitación", max_tickets_per_order=2,
            status="public", publication_at=now - timedelta(days=1),
        )
        performance = Performance.objects.create(
            event=event, starts_at=now + timedelta(days=3), capacity=2,
            base_price_minor=10000, status="public", publication_at=now - timedelta(days=1),
        )
        SalesStage.objects.create(
            performance=performance, position=0, opens_at=now - timedelta(days=1),
            allocation=2, price_minor=10000,
        )
        coupon = Coupon.objects.create(
            event=event, code="RACEFREE", kind="percent", value=10000, max_ticket_uses=2,
        )
        quote = pricing_services.quote(
            performance_id=performance.id, quantity=2, coupon_code=coupon.code,
        )
        order = services.reserve_order(performance_id=performance.id, data={
            "quote_token": quote["quote_token"], "buyer_name": "Javi",
            "buyer_email": "javi@example.com", "idempotency_key": str(uuid.uuid4()),
        })
        barrier = threading.Barrier(2)

        def confirm():
            connections.close_all()
            barrier.wait(timeout=10)
            try:
                _, tickets = issuance.confirm_invitation(order_id=order.id,
                                                          access_token=order.access_token)
                return [str(ticket.id) for ticket in tickets]
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = [future.result(timeout=20) for future in [pool.submit(confirm), pool.submit(confirm)]]
        self.assertEqual(outcomes[0], outcomes[1])
        self.assertEqual(Ticket.objects.filter(order=order).count(), 2)
        coupon.refresh_from_db()
        self.assertEqual((coupon.reserved_uses, coupon.redeemed_uses), (0, 2))
