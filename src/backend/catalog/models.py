import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from pricing.money import CENT, NONNEGATIVE


class Event(models.Model):
    class FeeKind(models.TextChoices):
        FIXED = "fixed", "Importe fijo"
        PERCENT = "percent", "Porcentaje"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    venue = models.ForeignKey("access.Venue", on_delete=models.PROTECT, related_name="events")
    title = models.CharField(max_length=200)
    description = models.TextField()
    is_active = models.BooleanField(default=True)
    # Publication is introduced in story 2.4. Every new event is a private draft.
    status = models.CharField(max_length=20, default="draft")
    publication_at = models.DateTimeField(null=True, blank=True)
    hidden_at = models.DateTimeField(null=True, blank=True)
    fee_kind = models.CharField(max_length=10, choices=FeeKind.choices, default=FeeKind.FIXED)
    # Fixed: ARS. Percent: basis points, e.g. 1000 = 10%.
    fee_value = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE, default=0)
    default_price = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE, null=True, blank=True)
    max_tickets_per_order = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(fee_value__gte=0, default_price__gte=0), name="event_amounts_nonnegative",
            ),
        ]

    def __str__(self):
        return self.title


class EventArtist(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="artists")
    name = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    position = models.PositiveIntegerField()

    class Meta:
        ordering = ["position", "id"]


class EventImage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="images")
    url = models.URLField(max_length=1000)
    alt = models.CharField(max_length=250)
    position = models.PositiveIntegerField()

    class Meta:
        ordering = ["position", "id"]


class Performance(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(Event, on_delete=models.PROTECT, related_name="performances")
    starts_at = models.DateTimeField()
    sales_open_at = models.DateTimeField(null=True, blank=True)
    capacity = models.PositiveIntegerField()
    base_price = models.DecimalField(max_digits=12, decimal_places=2, validators=NONNEGATIVE)
    # Story 2.4 adds publication transitions. A new performance is always private.
    status = models.CharField(max_length=20, default="draft")
    publication_at = models.DateTimeField(null=True, blank=True)
    hidden_at = models.DateTimeField(null=True, blank=True)
    rendered_at = models.DateTimeField(null=True, blank=True)
    rendered_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.PROTECT, related_name="rendered_performances")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["starts_at", "id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(base_price__gte=0), name="performance_price_nonnegative"),
        ]

    def __str__(self):
        return f"{self.event.title} — {self.starts_at}"


class PriceCategory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    performance = models.ForeignKey(Performance, on_delete=models.CASCADE, related_name="price_categories")
    name = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(CENT)])
    position = models.PositiveIntegerField()

    class Meta:
        ordering = ["position", "id"]
        constraints = [
            models.UniqueConstraint(fields=["performance", "name"], name="price_category_unique_name"),
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="price_category_positive_amount"),
        ]
