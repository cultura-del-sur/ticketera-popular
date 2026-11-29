import secrets
import uuid

from django.db import models

from pricing.money import NONNEGATIVE


def new_access_token():
    return secrets.token_urlsafe(32)


class Order(models.Model):
    class Status(models.TextChoices):
        HELD = "held", "Reservado"
        EXPIRED = "expired", "Vencido"
        ISSUED = "issued", "Emitido"
        PAID_UNFULFILLED = "paid_unfulfilled", "Pagado sin entradas"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    performance = models.ForeignKey("catalog.Performance", on_delete=models.PROTECT, related_name="orders")
    # The stage may be reconfigured after a hold expires; its sale-time UUID remains.
    stage = models.ForeignKey("catalog.SalesStage", on_delete=models.SET_NULL, null=True, related_name="orders")
    stage_id_snapshot = models.UUIDField()
    coupon = models.ForeignKey("coupons.Coupon", on_delete=models.PROTECT, null=True, blank=True, related_name="orders")
    idempotency_key = models.UUIDField()
    request_fingerprint = models.CharField(max_length=64)
    access_token = models.CharField(max_length=64, default=new_access_token, unique=True)
    buyer_name = models.CharField(max_length=200)
    buyer_email = models.EmailField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.HELD)
    quantity = models.PositiveIntegerField()
    currency = models.CharField(max_length=3, default="ARS")
    unit_original_price = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE)
    original_price = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE)
    discount = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE, default=0)
    service_fee = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE)
    total = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE)
    # Per-ticket amount captured when the order was placed, independent of later event edits.
    service_charge = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE)
    coupon_code = models.CharField(max_length=32, blank=True)
    coupon_kind = models.CharField(max_length=7, blank=True)
    coupon_value = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE, null=True, blank=True)
    payment_required = models.BooleanField()
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    released_at = models.DateTimeField(null=True, blank=True)
    issued_at = models.DateTimeField(null=True, blank=True)
    late_reacquired_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["performance", "idempotency_key"], name="order_unique_performance_idempotency"),
            models.CheckConstraint(
                condition=models.Q(unit_original_price__gte=0, original_price__gte=0, discount__gte=0,
                                   service_fee__gte=0, total__gte=0, service_charge__gte=0, coupon_value__gte=0),
                name="order_amounts_nonnegative",
            ),
        ]
        ordering = ["-created_at", "id"]

    def __str__(self):
        return f"{self.id} ({self.status})"


class Ticket(models.Model):
    class Status(models.TextChoices):
        VALID = "valid", "Válida"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="tickets")
    position = models.PositiveIntegerField()
    human_code = models.CharField(max_length=8, unique=True)
    qr_token = models.CharField(max_length=64, unique=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.VALID)
    issued_at = models.DateTimeField()

    class Meta:
        ordering = ["position", "id"]
        constraints = [
            models.UniqueConstraint(fields=["order", "position"], name="ticket_unique_order_position"),
        ]
