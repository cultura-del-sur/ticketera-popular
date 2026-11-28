import uuid

from django.conf import settings
from django.db import models

from pricing.money import NONNEGATIVE


class CashSale(models.Model):
    class Provenance(models.TextChoices):
        CONNECTED = "connected", "Efectivo conectado"
        OFFLINE = "offline", "Efectivo registrado después"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    performance = models.ForeignKey("catalog.Performance", on_delete=models.PROTECT, related_name="cash_sales")
    idempotency_key = models.UUIDField()
    request_fingerprint = models.CharField(max_length=64)
    provenance = models.CharField(max_length=12, choices=Provenance.choices)
    quantity = models.PositiveIntegerField()
    collected = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    related_name="cash_sales_recorded")
    recorded_at = models.DateTimeField()
    occurred_on = models.DateField(null=True, blank=True)
    capacity_at_recording = models.PositiveIntegerField(null=True, blank=True)
    occupied_before_recording = models.PositiveIntegerField(null=True, blank=True)
    over_capacity_by = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["performance", "idempotency_key"],
                                    name="unique_cash_performance_idempotency"),
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="cash_sale_positive_quantity"),
            models.CheckConstraint(condition=models.Q(collected_minor__gt=0), name="cash_sale_positive_collected"),
        ]


class CashAdmission(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sale = models.ForeignKey(CashSale, on_delete=models.PROTECT, related_name="admissions")
    position = models.PositiveIntegerField()
    admitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    related_name="cash_admissions_recorded", null=True, blank=True)
    admitted_at = models.DateTimeField(null=True, blank=True)
    admitted_on = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["sale", "position"], name="unique_cash_admission_position"),
            models.CheckConstraint(condition=models.Q(position__gt=0), name="cash_admission_positive_position"),
        ]
