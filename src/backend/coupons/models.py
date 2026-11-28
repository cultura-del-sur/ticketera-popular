import uuid

from django.db import models

from pricing.money import NONNEGATIVE


class Coupon(models.Model):
    class Kind(models.TextChoices):
        PERCENT = "percent", "Porcentaje"
        FIXED = "fixed", "Importe fijo"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey("catalog.Event", on_delete=models.PROTECT, related_name="coupons")
    code = models.CharField(max_length=32)
    kind = models.CharField(max_length=7, choices=Kind.choices)
    # Percent: basis points. Fixed: ARS per ticket.
    value = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE)
    max_ticket_uses = models.PositiveIntegerField()
    reserved_uses = models.PositiveIntegerField(default=0)
    redeemed_uses = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["code", "id"]
        constraints = [
            models.UniqueConstraint(fields=["event", "code"], name="coupon_unique_event_code"),
            models.CheckConstraint(condition=models.Q(value__gt=0), name="coupon_positive_value"),
            models.CheckConstraint(condition=models.Q(max_ticket_uses__gt=0), name="coupon_positive_max_uses"),
            models.CheckConstraint(
                condition=models.Q(kind="fixed") | models.Q(kind="percent", value__lte=10000),
                name="coupon_percent_at_most_100",
            ),
            models.CheckConstraint(
                condition=models.Q(max_ticket_uses__gte=models.F("reserved_uses") + models.F("redeemed_uses")),
                name="coupon_uses_within_limit",
            ),
        ]

    @property
    def remaining_uses(self):
        return self.max_ticket_uses - self.reserved_uses - self.redeemed_uses

    @property
    def is_invitation(self):
        return self.kind == self.Kind.PERCENT and self.value == 10000
