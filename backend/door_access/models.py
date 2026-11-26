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
