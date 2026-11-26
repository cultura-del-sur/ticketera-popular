import json
import uuid
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase, override_settings


class HealthAndCorrelationTests(TestCase):
    def test_health_is_minimal_and_database_failure_is_retryable(self):
        self.assertEqual(self.client.get("/health/live/").json(), {"status": "ok"})
        self.assertEqual(self.client.get("/health/ready/").json(), {"status": "ok"})
        with patch("config.health.connection.cursor", side_effect=RuntimeError("private DB credential")):
            response = self.client.get("/health/ready/")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})
        self.assertNotIn("credential", response.content.decode())

    def test_request_id_is_echoed_and_log_excludes_buyer_and_secret(self):
        identifier = str(uuid.uuid4())
        with self.assertLogs("ticketera.requests", level="INFO") as captured:
            response = self.client.post(
                "/health/live/?buyer=private@example.com", data=json.dumps({
                    "buyer_name": "Private Buyer", "secret": "secret-token",
                }), content_type="application/json", HTTP_X_REQUEST_ID=identifier,
            )
        self.assertEqual(response["X-Request-ID"], identifier)
        event = json.loads(captured.records[0].message)
        self.assertEqual(event["request_id"], identifier)
        self.assertEqual(event["route"], "health/live/")
        self.assertEqual(event["status"], 405)
        self.assertNotIn("private@example.com", captured.records[0].message)
        self.assertNotIn("Private Buyer", captured.records[0].message)
        self.assertNotIn("secret-token", captured.records[0].message)
        with self.assertLogs("ticketera.requests", level="INFO") as invalid_log:
            invalid = self.client.get("/health/live/", HTTP_X_REQUEST_ID="unsafe\nsecret-token")
        self.assertNotEqual(invalid["X-Request-ID"], "unsafe\nsecret-token")
        uuid.UUID(invalid["X-Request-ID"])
        self.assertNotIn("secret-token", invalid_log.records[0].message)

    def test_order_route_logs_only_uuid_and_webhook_hash(self):
        order_id = uuid.uuid4()
        with self.assertLogs("ticketera.requests", level="INFO") as captured:
            self.client.get(f"/api/v1/public/orders/{order_id}/?access_token=private-token")
        event = json.loads(captured.records[0].message)
        self.assertEqual(event["resource_ids"]["order_pk"], str(order_id))
        self.assertNotIn("private-token", captured.records[0].message)
        with self.assertLogs("ticketera.requests", level="INFO") as webhook_log:
            self.client.post("/api/v1/public/payments/mercadopago/webhook/?data.id=provider-private-id&type=order")
        webhook_event = json.loads(webhook_log.records[0].message)
        self.assertEqual(len(webhook_event["provider_order_hash"]), 16)
        self.assertNotIn("provider-private-id", webhook_log.records[0].message)


@override_settings(
    DEPLOY_ENV="staging", DEBUG=False, SECRET_KEY="long-and-separate-staging-secret-value-123456",
    DATABASES={"default": {"ENGINE": "django.db.backends.postgresql", "NAME": "staging",
                           "OPTIONS": {"sslmode": "verify-full"}}},
    ALLOWED_HOSTS=["api.example.org", "localhost"],
    CSRF_TRUSTED_ORIGINS=["https://api.example.org"],
    SESSION_COOKIE_SECURE=True, CSRF_COOKIE_SECURE=True,
    PAYMENT_RETURN_BASE_URL="https://tickets.example.org", PAYMENT_ENV="test",
    PAYMENTS_LIVE_ENABLED=False,
)
class DeployPreflightTests(SimpleTestCase):
    def test_safe_staging_configuration_passes_without_echoing_secrets(self):
        from io import StringIO

        output = StringIO()
        call_command("deploy_preflight", stdout=output)
        self.assertIn("passed", output.getvalue())
        self.assertNotIn("long-and-separate", output.getvalue())

    @override_settings(PAYMENTS_LIVE_ENABLED=True, PAYMENT_ENV="production", DEBUG=True,
                       SECRET_KEY="REPLACE_OUTSIDE_SOURCE")
    def test_unsafe_configuration_names_fields_without_values(self):
        with self.assertRaises(CommandError) as raised:
            call_command("deploy_preflight")
        self.assertIn("DJANGO_DEBUG", str(raised.exception))
        self.assertIn("DJANGO_SECRET_KEY", str(raised.exception))
        self.assertNotIn("long-and-separate", str(raised.exception))

    @override_settings(TICKETERA_MAIL_ENABLED=False, EMAIL_HOST="", EMAIL_HOST_USER="",
                       EMAIL_HOST_PASSWORD="", DEFAULT_FROM_EMAIL="")
    def test_worker_requires_mail_configuration(self):
        with self.assertRaises(CommandError) as raised:
            call_command("deploy_preflight", require_mail=True)
        self.assertIn("Mail worker", str(raised.exception))
