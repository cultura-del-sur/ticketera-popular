"""Historical charge snapshots survive the fixed-service-charge schema change."""

from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

from django.db import connections
from django.db.migrations.executor import MigrationExecutor
from django.db.utils import ConnectionHandler
from django.test import SimpleTestCase
from django.utils import timezone


class FixedServiceChargeMigrationTests(SimpleTestCase):
    def test_fixed_events_and_old_order_totals_are_preserved(self):
        connection = ConnectionHandler({
            "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"},
        })["default"]
        alias = connection.alias = "legacy_service_charge_migration"
        connections[alias] = connection
        self.addCleanup(connections.__delitem__, alias)
        self.addCleanup(connection.close)

        before = [("catalog", "0006_decimal_ars"), ("checkout", "0004_decimal_ars")]
        old_apps = MigrationExecutor(connection).migrate(before).apps

        def create(app, model, **values):
            return old_apps.get_model(app, model).objects.using(alias).create(**values)

        now = timezone.now()
        venue = create("access", "Venue", name="Demo")
        fixed = create("catalog", "Event", venue_id=venue.pk, title="Fijo", description="Demo",
                       fee_kind="fixed", fee_value=Decimal("125.50"))
        percent = create("catalog", "Event", venue_id=venue.pk, title="Porcentaje", description="Demo",
                         fee_kind="percent", fee_value=Decimal("2500.00"))

        def old_order(event, *, kind, value, fee, total):
            performance = create("catalog", "Performance", event_id=event.pk,
                                 starts_at=now + timedelta(days=1), capacity=5, base_price=Decimal("1000.00"))
            stage = create("catalog", "SalesStage", performance_id=performance.pk, position=0,
                           opens_at=now, price=Decimal("1000.00"), allocation=5)
            return create(
                "checkout", "Order", performance_id=performance.pk, stage_id=stage.pk,
                stage_id_snapshot=stage.pk, idempotency_key=uuid4(), request_fingerprint="x" * 64,
                buyer_name="Demo", buyer_email="demo@example.com", quantity=2,
                unit_original_price=Decimal("1000.00"), original_price=Decimal("2000.00"),
                service_fee=Decimal(fee), total=Decimal(total), fee_kind=kind,
                fee_value=Decimal(value), payment_required=True,
                expires_at=now + timedelta(minutes=10),
            )

        fixed_order = old_order(fixed, kind="fixed", value="125.50", fee="251.00", total="2251.00")
        percent_order = old_order(percent, kind="percent", value="2500.00", fee="500.00", total="2500.00")

        after = [("catalog", "0007_fixed_service_charge"), ("checkout", "0005_fixed_service_charge")]
        new_apps = MigrationExecutor(connection).migrate(after).apps
        Event = new_apps.get_model("catalog", "Event")
        Order = new_apps.get_model("checkout", "Order")
        self.assertEqual(Event.objects.using(alias).get(pk=fixed.pk).service_charge, Decimal("125.50"))
        self.assertEqual(Event.objects.using(alias).get(pk=percent.pk).service_charge, Decimal("0.00"))
        self.assertEqual(Order.objects.using(alias).get(pk=fixed_order.pk).service_charge, Decimal("125.50"))
        saved_percent = Order.objects.using(alias).get(pk=percent_order.pk)
        self.assertEqual(saved_percent.service_charge, Decimal("250.00"))
        self.assertEqual(saved_percent.service_fee, Decimal("500.00"))
        self.assertEqual(saved_percent.total, Decimal("2500.00"))
