import sys
from decimal import Decimal
from importlib import import_module

from django.apps import apps as django_apps
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from . import registry, services
from .models import ConfigEntry

seed_migration = import_module("platform_config.migrations.0002_seed_defaults")


class SeedTests(TestCase):
    def test_migration_seeds_both_known_keys(self):
        self.assertEqual(services.get_default_service_charge(), Decimal("1000.00"))
        self.assertEqual(services.get_max_tickets_per_order(), 6)
        self.assertEqual(
            set(ConfigEntry.objects.values_list("key", flat=True)),
            {registry.DEFAULT_SERVICE_CHARGE, registry.MAX_TICKETS_PER_ORDER},
        )

    def test_seed_never_overwrites_an_existing_value(self):
        ConfigEntry.objects.filter(key=registry.MAX_TICKETS_PER_ORDER).update(value="9")
        seed_migration.seed(django_apps, None)
        self.assertEqual(services.get_max_tickets_per_order(), 9)
        self.assertEqual(ConfigEntry.objects.count(), 2)

    def test_public_order_limit_reflects_current_config(self):
        url = "/api/v1/public/config/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"max_tickets_per_order": 6})
        self.assertEqual(response["Cache-Control"], "no-store")
        ConfigEntry.objects.filter(key=registry.MAX_TICKETS_PER_ORDER).update(value="8")
        self.assertEqual(self.client.get(url).json(), {"max_tickets_per_order": 8})

    def test_public_order_limit_rejects_write_methods(self):
        url = "/api/v1/public/config/"
        for method in (self.client.post, self.client.put, self.client.patch, self.client.delete):
            with self.subTest(method=method.__name__):
                self.assertEqual(method(url).status_code, 405)

    def test_seed_values_match_the_code_defaults(self):
        for key, value_type, value, _ in seed_migration.SEED:
            known = registry.KNOWN_KEYS[key]
            self.assertEqual(value_type, known.value_type)
            self.assertEqual(str(known.default), value)


class ValidationTests(TestCase):
    def entry(self, **fields):
        return ConfigEntry(**{"key": "SOME_SETTING", "value_type": registry.STRING, "value": "x", **fields})

    def errors(self, entry):
        with self.assertRaises(ValidationError) as caught:
            entry.full_clean()
        return caught.exception.message_dict

    def test_key_must_be_upper_snake_case(self):
        for key in ("default_service_charge", "Default", "1_KEY", "WITH-DASH", "WITH SPACE", "_LEADING"):
            with self.subTest(key=key):
                self.assertIn("key", self.errors(self.entry(key=key)))
        self.entry(key="A1_B_2").full_clean()

    def test_key_must_be_unique(self):
        self.assertIn("key", self.errors(self.entry(key=registry.MAX_TICKETS_PER_ORDER, value_type=registry.POSITIVE_INTEGER, value="3")))

    def test_value_is_checked_against_its_type(self):
        cases = [
            (registry.POSITIVE_INTEGER, "0"), (registry.POSITIVE_INTEGER, "-2"), (registry.POSITIVE_INTEGER, "2.5"),
            (registry.POSITIVE_INTEGER, "seis"), (registry.DECIMAL, "-1"), (registry.DECIMAL, "10.005"),
            (registry.DECIMAL, "mil"), (registry.DECIMAL, "NaN"), (registry.DECIMAL, "Infinity"), (registry.STRING, "  "),
            (registry.POSITIVE_INTEGER, "٣"), (registry.DECIMAL, "1e30"), (registry.DECIMAL, "10000000000"),
        ]
        for value_type, value in cases:
            with self.subTest(value_type=value_type, value=value):
                self.assertIn("value", self.errors(self.entry(value_type=value_type, value=value)))

    def test_integer_beyond_python_conversion_limit_is_a_field_error(self):
        huge = "9" * (sys.get_int_max_str_digits() + 1)
        self.assertIn("value", self.errors(self.entry(value_type=registry.POSITIVE_INTEGER, value=huge)))

    def test_valid_values_are_normalized(self):
        entry = self.entry(value_type=registry.DECIMAL, value=" 1500.5 ")
        entry.full_clean()
        self.assertEqual(entry.value, "1500.50")
        self.assertEqual(entry.typed_value(), Decimal("1500.50"))

    def test_known_key_keeps_its_declared_type(self):
        entry = ConfigEntry.objects.get(key=registry.DEFAULT_SERVICE_CHARGE)
        entry.value_type = registry.STRING
        self.assertIn("value_type", self.errors(entry))


class AccessorFallbackTests(TestCase):
    def test_missing_key_returns_default_and_warns(self):
        ConfigEntry.objects.filter(key=registry.MAX_TICKETS_PER_ORDER).delete()
        with self.assertLogs("ticketera.config", level="WARNING") as logs:
            self.assertEqual(services.get_max_tickets_per_order(), 6)
        self.assertIn("config_key_missing key=MAX_TICKETS_PER_ORDER", logs.output[0])

    def test_unreadable_stored_value_returns_default_and_warns(self):
        ConfigEntry.objects.filter(key=registry.DEFAULT_SERVICE_CHARGE).update(value="not a number")
        with self.assertLogs("ticketera.config", level="WARNING") as logs:
            self.assertEqual(services.get_default_service_charge(), Decimal("1000.00"))
        self.assertIn("config_value_unreadable", logs.output[0])

    def test_stored_integer_beyond_conversion_limit_returns_default_and_warns(self):
        huge = "9" * (sys.get_int_max_str_digits() + 1)
        ConfigEntry.objects.filter(key=registry.MAX_TICKETS_PER_ORDER).update(value=huge)
        with self.assertLogs("ticketera.config", level="WARNING") as logs:
            self.assertEqual(services.get_max_tickets_per_order(), 6)
        self.assertIn("config_value_unreadable key=MAX_TICKETS_PER_ORDER", logs.output[0])

    def test_value_is_read_at_use_time(self):
        ConfigEntry.objects.filter(key=registry.DEFAULT_SERVICE_CHARGE).update(value="250.00")
        self.assertEqual(services.get_default_service_charge(), Decimal("250.00"))
        self.assertIsInstance(services.get_max_tickets_per_order(), int)


class AdminAccessTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.superuser = users.objects.create_superuser("platform", "platform@example.com", "safe-pass-123")
        self.staff = users.objects.create_user("staff", "staff@example.com", "safe-pass-123", is_staff=True)
        self.entry = ConfigEntry.objects.get(key=registry.MAX_TICKETS_PER_ORDER)
        self.changelist = reverse("admin:platform_config_configentry_changelist")
        self.change = reverse("admin:platform_config_configentry_change", args=[self.entry.pk])
        self.add = reverse("admin:platform_config_configentry_add")

    def test_superuser_edits_a_value(self):
        self.client.force_login(self.superuser)
        self.assertEqual(self.client.get(self.changelist).status_code, 200)
        response = self.client.post(self.change, {
            "key": registry.MAX_TICKETS_PER_ORDER, "value_type": registry.POSITIVE_INTEGER, "value": "8", "description": "",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(services.get_max_tickets_per_order(), 8)

    def test_superuser_sees_field_errors_and_nothing_is_saved(self):
        self.client.force_login(self.superuser)
        response = self.client.post(self.change, {
            "key": registry.MAX_TICKETS_PER_ORDER, "value_type": registry.POSITIVE_INTEGER, "value": "0", "description": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("value", response.context["adminform"].form.errors)
        response = self.client.post(self.change, {
            "key": registry.MAX_TICKETS_PER_ORDER, "value_type": registry.POSITIVE_INTEGER,
            "value": "9" * (sys.get_int_max_str_digits() + 1), "description": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("value", response.context["adminform"].form.errors)
        response = self.client.post(self.add, {"key": "lowercase_key", "value_type": registry.STRING, "value": "x", "description": ""})
        self.assertIn("key", response.context["adminform"].form.errors)
        self.assertEqual(services.get_max_tickets_per_order(), 6)
        self.assertFalse(ConfigEntry.objects.filter(key="lowercase_key").exists())

    def test_non_superuser_staff_cannot_view_or_change(self):
        self.client.force_login(self.staff)
        index = self.client.get(reverse("admin:index"))
        self.assertNotContains(index, "platform_config", status_code=200)
        for url in (self.changelist, self.change, self.add):
            with self.subTest(url=url):
                self.assertIn(self.client.get(url).status_code, (302, 403))
        self.client.post(self.change, {
            "key": registry.MAX_TICKETS_PER_ORDER, "value_type": registry.POSITIVE_INTEGER, "value": "50", "description": "",
        })
        self.assertEqual(services.get_max_tickets_per_order(), 6)

    def test_no_rest_endpoint_exposes_configuration(self):
        self.client.force_login(self.superuser)
        for path in ("/api/v1/config/", "/api/v1/platform-config/", "/api/v1/platform_config/"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)
