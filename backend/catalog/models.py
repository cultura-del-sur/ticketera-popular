import uuid

from django.db import models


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
    fee_kind = models.CharField(max_length=10, choices=FeeKind.choices, default=FeeKind.FIXED)
    # Fixed: ARS minor units. Percent: basis points, e.g. 1000 = 10%.
    fee_value = models.PositiveIntegerField(default=0)
    default_price_minor = models.PositiveIntegerField(null=True, blank=True)
    max_tickets_per_order = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "id"]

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
    capacity = models.PositiveIntegerField()
    base_price_minor = models.PositiveIntegerField()
    # Story 2.4 adds publication transitions. A new performance is always private.
    status = models.CharField(max_length=20, default="draft")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["starts_at", "id"]

    def __str__(self):
        return f"{self.event.title} — {self.starts_at}"
