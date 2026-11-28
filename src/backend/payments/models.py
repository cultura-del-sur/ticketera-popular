import uuid

from django.db import models

from pricing.money import NONNEGATIVE


class PaymentDestination(models.Model):
    class Environment(models.TextChoices):
        TEST = "test", "Prueba"
        PRODUCTION = "production", "Producción"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    venue = models.ForeignKey("access.Venue", on_delete=models.PROTECT, related_name="payment_destinations")
    environment = models.CharField(max_length=12, choices=Environment.choices)
    expected_seller_id = models.CharField(max_length=64)
    credential_ref = models.CharField(max_length=128)
    webhook_secret_ref = models.CharField(max_length=128, blank=True)
    verified_seller_id = models.CharField(max_length=64, blank=True)
    credential_fingerprint = models.CharField(max_length=64, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["venue", "environment"], name="unique_venue_payment_environment"),
        ]


class PaymentAttempt(models.Model):
    class Outcome(models.TextChoices):
        UNKNOWN = "unknown", "Desconocido"
        PENDING = "pending", "Pendiente"
        FAILED = "failed", "Fallido"
        APPROVED = "approved", "Aprobado"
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
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE)
    currency = models.CharField(max_length=3, default="ARS")
    checkout_url = models.URLField(max_length=2000, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CREATING)
    last_error_code = models.CharField(max_length=40, blank=True)
    outcome = models.CharField(max_length=12, choices=Outcome.choices, default=Outcome.UNKNOWN)
    provider_status = models.CharField(max_length=40, blank=True)
    provider_status_detail = models.CharField(max_length=80, blank=True)
    confirmed_amount = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE, null=True, blank=True)
    processor_deduction = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE, null=True, blank=True)
    provider_marketplace_fee = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE, null=True, blank=True)
    provider_payment_id = models.CharField(max_length=128, blank=True)
    checked_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField()
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gte=0, confirmed_amount__gte=0, processor_deduction__gte=0,
                                   provider_marketplace_fee__gte=0),
                name="payment_attempt_amounts_nonnegative",
            ),
        ]

    def __str__(self):
        return f"{self.order_id} → {self.status}"


class NotificationOutbox(models.Model):
    class Kind(models.TextChoices):
        BUYER_CONFIRMATION = "buyer_confirmation", "Confirmación al comprador"
        VENUE_SALE = "venue_sale", "Venta al espacio"
        ARTIST_SALE = "artist_sale", "Venta al artista"

    class State(models.TextChoices):
        PENDING = "pending", "Pendiente"
        HELD_FOR_POLICY = "held_for_policy", "Pendiente de política"
        SENDING = "sending", "Enviando"
        FAILED = "failed", "Falló"
        SENT = "sent", "Enviado"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey("checkout.Order", on_delete=models.PROTECT, related_name="notification_outbox")
    kind = models.CharField(max_length=24, choices=Kind.choices)
    recipient = models.EmailField()
    state = models.CharField(max_length=20, choices=State.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveIntegerField(default=0)
    claimed_at = models.DateTimeField(null=True, blank=True)
    next_attempt_at = models.DateTimeField(null=True, blank=True)
    claim_token = models.UUIDField(null=True, blank=True)
    last_error_class = models.CharField(max_length=80, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["order", "kind", "recipient"], name="outbox_unique_order_kind_recipient")]


class PaymentException(models.Model):
    class Reason(models.TextChoices):
        CAPACITY_UNAVAILABLE = "capacity_unavailable", "Sin capacidad"
        STAGE_UNAVAILABLE = "stage_unavailable", "Etapa no disponible"
        COUPON_UNAVAILABLE = "coupon_unavailable", "Cupón no disponible"
        SALES_CLOSED = "sales_closed", "Venta cerrada"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.OneToOneField("checkout.Order", on_delete=models.PROTECT, related_name="payment_exception")
    reason = models.CharField(max_length=32, choices=Reason.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)


class ProviderAdjustment(models.Model):
    class Kind(models.TextChoices):
        REFUND = "refund", "Reembolso"
        CANCELLATION = "cancellation", "Cancelación"
        CHARGEBACK = "chargeback", "Contracargo"
        PROCESSOR_DEDUCTION = "processor_deduction", "Deducción del procesador"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attempt = models.ForeignKey(PaymentAttempt, on_delete=models.PROTECT, related_name="adjustments")
    kind = models.CharField(max_length=24, choices=Kind.choices)
    provider_resource_id = models.CharField(max_length=128)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE, null=True, blank=True)
    currency = models.CharField(max_length=3)
    provider_status = models.CharField(max_length=40, blank=True)
    observed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["attempt", "kind", "provider_resource_id"], name="unique_provider_adjustment"),
            models.CheckConstraint(condition=models.Q(amount__gte=0), name="provider_adjustment_amount_nonnegative"),
        ]
