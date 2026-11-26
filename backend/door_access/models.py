import uuid

from django.conf import settings
from django.db import models


class DoorAssignment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="door_assignments")
    performance = models.ForeignKey("catalog.Performance", on_delete=models.PROTECT, related_name="door_assignments")
    granted_at = models.DateTimeField()
    granted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="door_grants")
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="door_revocations")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "performance"], name="unique_user_performance_door")]

    @property
    def active(self):
        return self.revoked_at is None


class DoorControl(models.Model):
    class Mode(models.TextChoices):
        DIGITAL = "digital", "Digital"
        PAPER = "paper", "Papel"

    performance = models.OneToOneField("catalog.Performance", on_delete=models.PROTECT,
                                       primary_key=True, related_name="door_control")
    mode = models.CharField(max_length=8, choices=Mode.choices, default=Mode.DIGITAL)
    locked_at = models.DateTimeField(null=True, blank=True)
    online_sales_closed_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                  null=True, blank=True, related_name="door_sales_closures")


class PaperSnapshot(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    performance = models.OneToOneField("catalog.Performance", on_delete=models.PROTECT,
                                       related_name="paper_snapshot")
    generated_at = models.DateTimeField()
    generated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                     related_name="paper_snapshots")
    document = models.JSONField()


class PendingBuyerDecision(models.Model):
    class Choice(models.TextChoices):
        ADMIT = "admit", "Permitir ingreso"
        DENY = "deny", "No permitir ingreso"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    snapshot = models.ForeignKey(PaperSnapshot, on_delete=models.PROTECT, related_name="pending_decisions")
    order = models.ForeignKey("checkout.Order", on_delete=models.PROTECT, related_name="pending_door_decisions")
    idempotency_key = models.UUIDField(unique=True)
    request_fingerprint = models.CharField(max_length=64)
    choice = models.CharField(max_length=5, choices=Choice.choices)
    context = models.TextField(max_length=1000)
    observed_payment_state = models.CharField(max_length=12)
    observed_order_status = models.CharField(max_length=24)
    observed_checked_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   related_name="pending_door_decisions")
    decided_at = models.DateTimeField()


class PendingBuyerDoorAdmission(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey("checkout.Order", on_delete=models.PROTECT,
                              related_name="pending_door_admissions")
    decision = models.OneToOneField(PendingBuyerDecision, on_delete=models.PROTECT,
                                    related_name="actual_admission")
    admitted_quantity = models.PositiveIntegerField()
    admitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    related_name="pending_buyer_admissions")
    admitted_at = models.DateTimeField()


class Admission(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ticket = models.OneToOneField("checkout.Ticket", on_delete=models.PROTECT, related_name="admission")
    performance = models.ForeignKey("catalog.Performance", on_delete=models.PROTECT, related_name="admissions")
    admitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="admissions_recorded")
    admitted_at = models.DateTimeField()


class PaperBackfillBatch(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    snapshot = models.ForeignKey(PaperSnapshot, on_delete=models.PROTECT, related_name="attendance_batches")
    idempotency_key = models.UUIDField(unique=True)
    request_fingerprint = models.CharField(max_length=64)
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                     related_name="paper_attendance_batches")
    submitted_at = models.DateTimeField()
    actual_entry_at = models.DateTimeField()
    outcomes = models.JSONField()


class PaperAdmission(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ticket = models.OneToOneField("checkout.Ticket", on_delete=models.PROTECT,
                                  related_name="paper_admission")
    snapshot = models.ForeignKey(PaperSnapshot, on_delete=models.PROTECT,
                                 related_name="paper_admissions")
    batch = models.ForeignKey(PaperBackfillBatch, on_delete=models.PROTECT,
                              related_name="admissions")
    admitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    related_name="paper_admissions_recorded")
    admitted_at = models.DateTimeField()
    recorded_at = models.DateTimeField()
