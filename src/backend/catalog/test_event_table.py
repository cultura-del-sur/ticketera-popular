import sys
import uuid
from pathlib import Path
from unittest.mock import patch
from datetime import date, timedelta, timezone as dt_timezone

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from access import services as access_services
from access.models import Venue
from artist_access.models import ArtistAssignment
from cash_sales.models import CashAdmission, CashSale
from checkout.models import Order, Ticket
from door_access.models import DoorAssignment

from . import event_table
from .models import Event, Performance


class EventTableTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.platform = users.objects.create_superuser("table-platform", "tp@example.com", "safe-pass-123")
        self.manager = users.objects.create_user("table-manager", "tm@example.com", "safe-pass-123")
        self.other = users.objects.create_user("table-other", "to@example.com", "safe-pass-123")
        self.artist = users.objects.create_user("table-artist", "ta@example.com", "safe-pass-123")
        self.door = users.objects.create_user("table-door", "td@example.com", "safe-pass-123")
        self.venue = Venue.objects.create(name="El Taller")
        self.other_venue = Venue.objects.create(name="Otra sala")
        access_services.grant_venue_admin(actor=self.platform, user=self.manager, venue=self.venue)
        access_services.grant_venue_admin(actor=self.platform, user=self.other, venue=self.other_venue)
        self.now = timezone.now()
        self.url = f"/api/v1/venues/{self.venue.id}/events/"
        self.login(self.manager, self.venue)

    def login(self, user, venue=None):
        self.client.force_login(user)
        session = self.client.session
        if venue:
            session["active_venue_id"] = str(venue.id)
        session.save()

    def event(self, title, *, status="draft", publication_at=None, is_active=True, venue=None):
        return Event.objects.create(
            venue=venue or self.venue, title=title, description="Descripción", status=status,
            publication_at=publication_at, is_active=is_active,
        )

    def performance(self, event, *, days, capacity=100):
        return Performance.objects.create(
            event=event, starts_at=self.now + timedelta(days=days), capacity=capacity, base_price="1000.00",
        )

    def order(self, performance, *, quantity, status=Order.Status.ISSUED, payment_required=True):
        order = Order.objects.create(
            performance=performance, stage_id_snapshot=uuid.uuid4(), idempotency_key=uuid.uuid4(),
            request_fingerprint="x" * 64, buyer_name="Comprador", buyer_email="c@example.com", status=status,
            quantity=quantity, unit_original_price="1000.00", original_price="1000.00", service_fee="0.00",
            total="1000.00", fee_kind="fixed", fee_value="0.00", payment_required=payment_required,
            expires_at=self.now + timedelta(minutes=10), issued_at=self.now if status == Order.Status.ISSUED else None,
        )
        if status == Order.Status.ISSUED:
            for index in range(quantity):
                Ticket.objects.create(order=order, position=index + 1, human_code=uuid.uuid4().hex[:8].upper(),
                                      qr_token=uuid.uuid4().hex, issued_at=self.now)
        return order

    def cash(self, performance, *, quantity):
        sale = CashSale.objects.create(
            performance=performance, idempotency_key=uuid.uuid4(), request_fingerprint="x" * 64,
            provenance=CashSale.Provenance.OFFLINE, quantity=quantity, collected="500.00",
            recorded_by=self.manager, recorded_at=self.now, occurred_on=date.today(),
        )
        for index in range(quantity):
            CashAdmission.objects.create(sale=sale, position=index + 1, admitted_on=date.today())
        return sale

    def titles(self, response):
        self.assertEqual(response.status_code, 200, response.content)
        return [row["title"] for row in response.json()]

    def test_summary_counts_issued_online_invitation_and_cash_over_total_capacity(self):
        event = self.event("La Gran Obra")
        first = self.performance(event, days=3, capacity=120)
        second = self.performance(event, days=-2, capacity=80)
        self.order(first, quantity=3)
        self.order(first, quantity=2, payment_required=False)
        self.order(second, quantity=4, status=Order.Status.HELD)
        self.order(second, quantity=5, status=Order.Status.EXPIRED)
        self.cash(second, quantity=6)
        empty = self.event("Sin nada")
        response = self.client.get(self.url)
        self.assertEqual(response["X-Total-Count"], "2")
        self.assertEqual(response["Cache-Control"], "no-store")
        rows = {row["title"]: row for row in response.json()}
        row = rows["La Gran Obra"]
        self.assertEqual((row["sold"], row["capacity"], row["performance_count"]), (11, 200, 2))
        self.assertEqual(row["next_starts_at"], first.starts_at.astimezone(dt_timezone.utc).isoformat().replace("+00:00", "Z"))
        self.assertEqual(row["last_starts_at"], row["next_starts_at"])
        self.assertEqual(row["period"], "upcoming")
        self.assertEqual(row["status"], "draft")
        self.assertIn("publication_status", row)
        self.assertEqual(rows["Sin nada"]["sold"], 0)
        self.assertEqual(rows["Sin nada"]["capacity"], 0)
        self.assertEqual(rows["Sin nada"]["performance_count"], 0)
        self.assertIsNone(rows["Sin nada"]["next_starts_at"])
        self.assertEqual(rows["Sin nada"]["period"], "upcoming")
        self.assertEqual(str(empty.id), rows["Sin nada"]["id"])

    def test_period_logic_and_boundary(self):
        future = self.event("Futuro")
        self.performance(future, days=-5)
        self.performance(future, days=1)
        past = self.event("Pasado")
        self.performance(past, days=-1)
        boundary = self.event("Justo ahora")
        Performance.objects.create(event=boundary, starts_at=self.now, capacity=10, base_price="1.00")
        self.event("Sin funciones")
        rows, total = event_table.list_event_rows(
            actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id,
            query={"period": "past"}, now=self.now,
        )
        self.assertEqual(total, 4)
        self.assertEqual({row.title for row in rows}, {"Pasado", "Justo ahora"})
        rows, _ = event_table.list_event_rows(
            actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id,
            query={"period": "upcoming"}, now=self.now,
        )
        self.assertEqual({row.title for row in rows}, {"Futuro", "Sin funciones"})
        past_row = next(row for row in event_table.list_event_rows(
            actor=self.manager, venue_id=self.venue.id, active_venue_id=self.venue.id, now=self.now,
        )[0] if row.title == "Pasado")
        summary = event_table.event_summary(past_row, now=self.now)
        self.assertIsNone(summary["next_starts_at"])
        self.assertIsNotNone(summary["last_starts_at"])
        self.assertEqual(summary["period"], "past")

    def test_status_filter_matches_effective_publication_state(self):
        self.event("Borrador")
        self.event("Programado", status="public", publication_at=self.now + timedelta(days=2))
        self.event("Publicado", status="public", publication_at=self.now - timedelta(days=1))
        self.event("Oculto", status="hidden")
        self.event("Desactivado", status="public", publication_at=self.now - timedelta(days=1), is_active=False)
        expected = {
            "draft": ["Borrador"], "scheduled": ["Programado"], "public": ["Publicado"],
            "hidden": ["Desactivado", "Oculto"],
        }
        for status, titles in expected.items():
            response = self.client.get(self.url, {"status": status})
            self.assertEqual(sorted(self.titles(response)), titles, status)
            self.assertTrue(all(row["status"] == status for row in response.json()))
            self.assertEqual(response["X-Total-Count"], "5")

    def test_scheduled_filter_and_row_status_share_one_instant(self):
        publication_at = self.now + timedelta(minutes=5)
        self.event("Programado justo", status="public", publication_at=publication_at)
        filter_time = publication_at - timedelta(milliseconds=1)
        here = Path(__file__).resolve().parent

        def frozen_now():
            # Reads from the table code (the filter's instant) see 1 ms before publication; every other read,
            # such as a serializer reading its own clock, sees the publication instant itself.
            frame = sys._getframe(1)
            while frame is not None and Path(frame.f_code.co_filename).name == "mock.py":
                frame = frame.f_back
            caller = Path(frame.f_code.co_filename).resolve() if frame is not None else None
            return filter_time if caller in {here / "rest.py", here / "event_table.py"} else publication_at

        with patch("django.utils.timezone.now", side_effect=frozen_now):
            response = self.client.get(self.url, {"status": "scheduled"})
        self.assertEqual(response.status_code, 200, response.content)
        rows = response.json()
        self.assertEqual([row["title"] for row in rows], ["Programado justo"])
        self.assertTrue(all(row["status"] == "scheduled" for row in rows))
        self.assertTrue(all(row["publication_status"]["state"] == "scheduled" for row in rows))

    def test_search_ignores_case_and_accents(self):
        self.event("Peña de fin de año")
        self.event("LA GRAN OBRA")
        self.event("Ciclo de cine")
        self.assertEqual(self.titles(self.client.get(self.url, {"q": "pena"})), ["Peña de fin de año"])
        self.assertEqual(self.titles(self.client.get(self.url, {"q": "PEÑA"})), ["Peña de fin de año"])
        self.assertEqual(self.titles(self.client.get(self.url, {"q": "  gran "})), ["LA GRAN OBRA"])
        self.assertEqual(self.titles(self.client.get(self.url, {"q": "nada"})), [])

    def test_combined_filters(self):
        wanted = self.event("La Gran Peña", status="public", publication_at=self.now - timedelta(days=1))
        self.performance(wanted, days=4)
        past = self.event("Gran pasado", status="public", publication_at=self.now - timedelta(days=1))
        self.performance(past, days=-4)
        self.event("Gran borrador")
        self.event("Otra cosa", status="public", publication_at=self.now - timedelta(days=1))
        response = self.client.get(self.url, {"status": "public", "period": "upcoming", "q": "gran"})
        self.assertEqual(self.titles(response), ["La Gran Peña"])
        self.assertEqual(response["X-Total-Count"], "4")

    def test_fixed_order(self):
        later = self.event("Más tarde")
        self.performance(later, days=10)
        sooner = self.event("Pronto")
        self.performance(sooner, days=2)
        older_empty = self.event("Vacío viejo")
        Event.objects.filter(pk=older_empty.pk).update(created_at=self.now - timedelta(days=30))
        self.event("Vacío nuevo")
        long_ago = self.event("Hace mucho")
        self.performance(long_ago, days=-30)
        recent = self.event("Hace poco")
        self.performance(recent, days=-3)
        self.assertEqual(self.titles(self.client.get(self.url)), [
            "Pronto", "Más tarde", "Vacío nuevo", "Vacío viejo", "Hace poco", "Hace mucho",
        ])

    def test_invalid_params_are_rejected(self):
        for params, field in (({"status": "publicado"}, "status"), ({"period": "soon"}, "period"), ({"q": "x" * 201}, "q")):
            response = self.client.get(self.url, params)
            self.assertEqual(response.status_code, 400, params)
            self.assertEqual(response.json()["code"], "invalid_request")
            self.assertIn(field, response.json()["fields"])
        self.assertEqual(self.client.get(self.url, {"status": "", "period": "", "q": ""}).status_code, 200)

    def test_access(self):
        event = self.event("Privado")
        performance = self.performance(event, days=2)
        self.event("Ajeno", venue=self.other_venue)
        ArtistAssignment.objects.create(event=event, user=self.artist, granted_at=self.now, granted_by=self.manager)
        DoorAssignment.objects.create(user=self.door, performance=performance, granted_at=self.now, granted_by=self.manager)

        self.login(self.platform, self.venue)
        self.assertEqual(self.titles(self.client.get(self.url)), ["Privado"])
        self.login(self.manager, self.venue)
        self.assertEqual(self.titles(self.client.get(self.url)), ["Privado"])
        for user, venue in ((self.artist, self.venue), (self.door, self.venue), (self.other, self.other_venue), (self.other, self.venue)):
            self.client.logout()
            self.login(user, venue)
            response = self.client.get(self.url)
            self.assertEqual(response.status_code, 403, user.username)
            self.assertNotIn("Privado", response.content.decode())
        self.client.logout()
        self.assertIn(self.client.get(self.url).status_code, {401, 403})
        self.login(self.manager, self.other_venue)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_query_count_does_not_grow_with_events(self):
        def measure():
            with CaptureQueriesContext(connection) as captured:
                response = self.client.get(self.url, {"q": "obra", "status": "draft", "period": "upcoming"})
            self.assertEqual(response.status_code, 200)
            return len(captured), len(response.json())

        event = self.event("Obra 1")
        self.order(self.performance(event, days=1), quantity=1)
        small, count = measure()
        self.assertEqual(count, 1)
        for index in range(2, 7):
            event = self.event(f"Obra {index}")
            performance = self.performance(event, days=index)
            self.order(performance, quantity=2)
            self.cash(performance, quantity=1)
        large, count = measure()
        self.assertEqual(count, 6)
        self.assertEqual(small, large)
