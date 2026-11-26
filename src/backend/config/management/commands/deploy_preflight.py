"""Check deployment configuration without echoing secret values."""

import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = "Validate non-secret deployment invariants before accepting traffic."

    def add_arguments(self, parser):
        parser.add_argument("--check-db", action="store_true", help="Test the configured PostgreSQL connection")
        parser.add_argument("--require-mail", action="store_true", help="Require an enabled durable mail worker")

    def handle(self, *args, **options):
        problems = []
        if settings.DEPLOY_ENV not in {"staging", "production"}:
            problems.append("TICKETERA_DEPLOY_ENV must be staging or production")
        if settings.DEBUG:
            problems.append("DJANGO_DEBUG must be disabled")
        if settings.SECRET_KEY in {"development-only-change-me", "REPLACE_OUTSIDE_SOURCE"} or len(settings.SECRET_KEY) < 32:
            problems.append("DJANGO_SECRET_KEY must be a separate strong secret")
        database = settings.DATABASES["default"]
        if database["ENGINE"] != "django.db.backends.postgresql" or database.get("OPTIONS", {}).get("sslmode") != "verify-full":
            problems.append("DATABASE_URL must use managed PostgreSQL with sslmode=verify-full")
        if not settings.ALLOWED_HOSTS or "*" in settings.ALLOWED_HOSTS:
            problems.append("DJANGO_ALLOWED_HOSTS must list exact hosts")
        if not settings.CSRF_TRUSTED_ORIGINS or any(not item.startswith("https://") for item in settings.CSRF_TRUSTED_ORIGINS):
            problems.append("DJANGO_CSRF_TRUSTED_ORIGINS must use HTTPS")
        if not settings.SESSION_COOKIE_SECURE or not settings.CSRF_COOKIE_SECURE:
            problems.append("Secure session and CSRF cookies are required")
        if not settings.PAYMENT_RETURN_BASE_URL.startswith("https://"):
            problems.append("PAYMENT_RETURN_BASE_URL must use HTTPS")
        if settings.DEPLOY_ENV == "staging" and (settings.PAYMENT_ENV != "test" or settings.PAYMENTS_LIVE_ENABLED):
            problems.append("Staging may only use test payments")
        if settings.DEPLOY_ENV == "production" and settings.PAYMENT_ENV != "production":
            problems.append("Production must use its production payment environment")
        if settings.PAYMENTS_LIVE_ENABLED and os.environ.get("LIVE_PAYMENT_DECISIONS_APPROVED") != "1":
            problems.append("Live payment policy gate is not approved")
        if options["require_mail"] and not all([
            settings.TICKETERA_MAIL_ENABLED, settings.EMAIL_HOST,
            settings.EMAIL_HOST_USER, settings.EMAIL_HOST_PASSWORD,
            settings.DEFAULT_FROM_EMAIL, settings.EMAIL_USE_TLS,
        ]):
            problems.append("Mail worker requires enabled SMTP/TLS configuration")
        if problems:
            raise CommandError("Deployment preflight failed: " + "; ".join(problems))
        if options["check_db"]:
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    cursor.fetchone()
            except Exception:
                raise CommandError("Deployment preflight failed: database connection unavailable") from None
        self.stdout.write(self.style.SUCCESS("Deployment preflight passed; external gates still require operator evidence."))
