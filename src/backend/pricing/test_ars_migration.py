from datetime import timedelta
from decimal import Decimal
from uuid import uuid4

from django.db import connections
from django.db.migrations.executor import MigrationExecutor
from django.db.utils import ConnectionHandler
from django.test import SimpleTestCase
from django.utils import timezone


class DecimalArsMigrationTests(SimpleTestCase):
    def test_legacy_money_is_converted_without_changing_sale_facts(self):
        # Start below the irreversible migration in a fresh database so this test
        # can still run after later stories remove these historical models.
        connection = ConnectionHandler({
            "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"},
        })["default"]
        alias = connection.alias = "legacy_ars_migration"
        connections[alias] = connection
        self.addCleanup(connections.__delitem__, alias)
        self.addCleanup(connection.close)

        before = [
            ("catalog", "0005_performance_rendered_at_performance_rendered_by"),
            ("checkout", "0003_order_late_reacquired_at_alter_order_status"),
            ("coupons", "0001_initial"),
            ("cash_sales", "0002_cashadmission_admitted_on_and_more"),
            ("payments", "0004_notificationoutbox_attempts_and_more"),
        ]
        after = [
            ("catalog", "0006_decimal_ars"),
            ("checkout", "0004_decimal_ars"),
            ("coupons", "0002_decimal_ars"),
            ("cash_sales", "0003_decimal_ars"),
            ("payments", "0005_decimal_ars"),
        ]

        old_apps = MigrationExecutor(connection).migrate(before).apps

        def create(app, model, **values):
            return old_apps.get_model(app, model).objects.using(alias).create(**values)

        now = timezone.now()
        venue = create("access", "Venue", name="Demo")
        actor = create("auth", "User", username="demo")
        fixed_event = create(
            "catalog", "Event", venue_id=venue.pk, title="Cargo fijo", description="Demo",
            fee_kind="fixed", fee_value=12550, default_price_minor=1000001,
        )
        percent_event = create(
            "catalog", "Event", venue_id=venue.pk, title="Cargo porcentual", description="Demo",
            fee_kind="percent", fee_value=3333,
        )
        performance = create(
            "catalog", "Performance", event_id=fixed_event.pk, starts_at=now + timedelta(days=1),
            capacity=10, base_price_minor=1000000,
        )
        stage = create(
            "catalog", "SalesStage", performance_id=performance.pk, position=0, opens_at=now,
            price_minor=1000001, allocation=10,
        )
        fixed_coupon = create(
            "coupons", "Coupon", event_id=fixed_event.pk, code="FIXED", kind="fixed", value=150001, max_ticket_uses=4,
        )
        percent_coupon = create(
            "coupons", "Coupon", event_id=fixed_event.pk, code="PERCENT", kind="percent", value=3300, max_ticket_uses=4,
        )

        def order(**terms):
            return create(
                "checkout", "Order", performance_id=performance.pk, stage_id=stage.pk, stage_id_snapshot=stage.pk,
                idempotency_key=uuid4(), request_fingerprint="x" * 64,
                buyer_name="Demo", buyer_email="demo@example.com", quantity=1,
                unit_original_price_minor=1000001, original_price_minor=1000001,
                expires_at=now + timedelta(minutes=10), payment_required=True, **terms,
            )

        fixed_order = order(
            fee_kind="fixed", fee_value=12550, service_fee_minor=12550, discount_minor=150001,
            total_minor=862550, coupon_id=fixed_coupon.pk, coupon_kind="fixed", coupon_value=150001,
        )
        percent_order = order(
            fee_kind="percent", fee_value=3333, service_fee_minor=333300, discount_minor=330000,
            total_minor=1003301, coupon_id=percent_coupon.pk, coupon_kind="percent", coupon_value=3300,
        )
        uncouponed_order = order(fee_kind="fixed", fee_value=12550, service_fee_minor=12550, total_minor=1012551)
        sale = create(
            "cash_sales", "CashSale", performance_id=performance.pk, idempotency_key=uuid4(),
            request_fingerprint="y" * 64, provenance="connected", recorded_by_id=actor.pk, recorded_at=now,
            quantity=2, collected_minor=101,
        )
        destination = create(
            "payments", "PaymentDestination", venue_id=venue.pk, environment="test", expected_seller_id="seller",
            credential_ref="DEMO_TOKEN",
        )
        attempt = create(
            "payments", "PaymentAttempt", order_id=fixed_order.pk, destination_id=destination.pk,
            credential_fingerprint="z" * 64, started_at=now, amount_minor=862550,
            processor_deduction_minor=2261, provider_marketplace_fee_minor=12550,
        )
        adjustment = create(
            "payments", "ProviderAdjustment", attempt_id=attempt.pk, kind="refund",
            provider_resource_id="REF-DEMO", amount_minor=69, currency="ARS",
        )

        new_apps = MigrationExecutor(connection).migrate(after).apps

        def amounts(old_row, **expected):
            meta = old_row._meta
            saved = new_apps.get_model(meta.app_label, meta.object_name).objects.using(alias).get(pk=old_row.pk)
            actual = {name: getattr(saved, name) for name in expected}
            self.assertEqual(actual, {name: None if value is None else Decimal(value)
                                      for name, value in expected.items()})
            return saved

        amounts(fixed_event, fee_value="125.50", default_price="10000.01")
        amounts(percent_event, fee_value="3333.00", default_price=None)
        amounts(performance, base_price="10000.00")
        amounts(stage, price="10000.01")
        amounts(fixed_coupon, value="1500.01")
        amounts(percent_coupon, value="3300.00")
        fixed = amounts(fixed_order, fee_value="125.50", coupon_value="1500.01", unit_original_price="10000.01",
                        original_price="10000.01", service_fee="125.50", discount="1500.01", total="8625.50")
        percent = amounts(percent_order, fee_value="3333.00", coupon_value="3300.00",
                          service_fee="3333.00", discount="3300.00", total="10033.01")
        uncouponed = amounts(uncouponed_order, total="10125.51", coupon_value=None)
        cash = amounts(sale, collected="1.01")
        amounts(attempt, amount="8625.50", confirmed_amount=None,
                processor_deduction="22.61", provider_marketplace_fee="125.50")
        amounts(adjustment, amount="0.69")
        total_before = sum(row.total_minor for row in (fixed_order, percent_order, uncouponed_order))
        self.assertEqual(fixed.total + percent.total + uncouponed.total + cash.collected,
                         Decimal(total_before + sale.collected_minor) / 100)

        new_apps.get_model("payments", "PaymentException").objects.using(alias).create(
            order_id=fixed.pk, reason="stage_unavailable",
        )
        open_sales_apps = MigrationExecutor(connection).migrate([
            ("catalog", "0007_sales_opening"),
            ("payments", "0006_remove_stage_exception"),
        ]).apps
        open_performance = open_sales_apps.get_model("catalog", "Performance").objects.using(alias).get(pk=performance.pk)
        self.assertIsNone(open_performance.sales_open_at)
        self.assertEqual(open_performance.base_price, Decimal("10000.00"))
        with self.assertRaises(LookupError):
            open_sales_apps.get_model("catalog", "SalesStage")
        saved_order = open_sales_apps.get_model("checkout", "Order").objects.using(alias).get(pk=fixed.pk)
        self.assertEqual(saved_order.total, fixed.total)
        self.assertEqual(saved_order.performance_id, performance.pk)
        self.assertFalse(hasattr(saved_order, "stage_id"))
        self.assertFalse(hasattr(saved_order, "stage_id_snapshot"))
        self.assertEqual(open_sales_apps.get_model("payments", "PaymentException").objects.using(alias).get(
            order_id=fixed.pk,
        ).reason, "sales_closed")

        open_performance.base_price = Decimal("10000.01")
        open_performance.save(update_fields=["base_price"])
        open_performances = open_sales_apps.get_model("catalog", "Performance").objects.using(alias)
        free_performance = open_performances.create(
            event_id=open_performance.event_id, starts_at=open_performance.starts_at,
            capacity=5, base_price=Decimal("0.00"),
        )
        category_apps = MigrationExecutor(connection).migrate([("catalog", "0010_price_categories")]).apps
        categories = category_apps.get_model("catalog", "PriceCategory").objects.using(alias)
        general = categories.get(performance_id=performance.pk)
        self.assertEqual((general.name, general.amount, general.position), ("General", Decimal("10000.01"), 0))
        self.assertFalse(categories.filter(performance_id=free_performance.pk).exists())
