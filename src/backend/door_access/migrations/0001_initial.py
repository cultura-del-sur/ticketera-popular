import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("catalog", "0004_event_hidden_at_event_publication_at_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="DoorAssignment",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("granted_at", models.DateTimeField()),
                ("revoked_at", models.DateTimeField(blank=True, null=True)),
                ("granted_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="door_grants", to=settings.AUTH_USER_MODEL)),
                ("performance", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="door_assignments", to="catalog.performance")),
                ("revoked_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="door_revocations", to=settings.AUTH_USER_MODEL)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="door_assignments", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddConstraint(
            model_name="doorassignment",
            constraint=models.UniqueConstraint(fields=("user", "performance"), name="unique_user_performance_door"),
        ),
    ]
