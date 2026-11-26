import uuid

from django.conf import settings
from django.db import models


class ArtistAssignment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey("catalog.Event", on_delete=models.PROTECT, related_name="artist_assignments")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="artist_assignments")
    granted_at = models.DateTimeField()
    granted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="artist_grants")
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
                                   related_name="artist_revocations")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["event", "user"], name="artist_unique_event_user")]

    @property
    def active(self):
        return self.revoked_at is None
