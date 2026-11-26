import uuid

from django.db import models


class PaymentDestination(models.Model):
    class Environment(models.TextChoices):
        TEST = "test", "Prueba"
        PRODUCTION = "production", "Producción"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    venue = models.ForeignKey("access.Venue", on_delete=models.PROTECT, related_name="payment_destinations")
    environment = models.CharField(max_length=12, choices=Environment.choices)
    expected_seller_id = models.CharField(max_length=64)
    credential_ref = models.CharField(max_length=128)
    verified_seller_id = models.CharField(max_length=64, blank=True)
    credential_fingerprint = models.CharField(max_length=64, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["venue", "environment"], name="unique_venue_payment_environment"),
        ]


class PaymentAttempt(models.Model):
    class Status(models.TextChoices):
        CREATING = "creating", "Creando"
        REDIRECT_READY = "redirect_ready", "Redirección lista"
        PROVIDER_ERROR = "provider_error", "Error del proveedor"
        HOLD_EXPIRED = "hold_expired", "Reserva vencida"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.OneToOneField("checkout.Order", on_delete=models.PROTECT, related_name="payment_attempt")
    destination = models.ForeignKey(PaymentDestination, on_delete=models.PROTECT, related_name="attempts")
    provider_idempotency_key = models.UUIDField(default=uuid.uuid4, unique=True)
    credential_fingerprint = models.CharField(max_length=64)
    provider_order_id = models.CharField(max_length=128, unique=True, null=True, blank=True)
    amount_minor = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="ARS")
    checkout_url = models.URLField(max_length=2000, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CREATING)
    last_error_code = models.CharField(max_length=40, blank=True)
    started_at = models.DateTimeField()
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.order_id} → {self.status}"
