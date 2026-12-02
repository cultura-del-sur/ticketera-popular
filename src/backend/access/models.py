import uuid

from django.conf import settings
from django.db import models

from . import slugs


class Venue(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    slug = models.CharField(
        max_length=slugs.MAX_LENGTH, unique=True, blank=True, validators=[slugs.validate_slug],
        help_text="Dirección pública del espacio (/venues/<slug>) y futuro subdominio. Vacío: se genera desde el nombre.",
    )
    timezone = models.CharField(max_length=64, default="America/Argentina/Buenos_Aires")

    def save(self, *args, **kwargs):
        if not self.slug:
            others = Venue.objects.exclude(pk=self.pk)
            self.slug = slugs.unique_slug(self.name, taken=lambda value: others.filter(slug=value).exists())
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class VenueMembership(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="venue_memberships")
    venue = models.ForeignKey(Venue, on_delete=models.PROTECT, related_name="memberships")
    granted_at = models.DateTimeField()
    granted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="venue_grants")
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="venue_revocations")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "venue"], name="unique_user_venue_membership")]

    @property
    def active(self):
        return self.revoked_at is None

    def __str__(self):
        return f"{self.user} → {self.venue}"
