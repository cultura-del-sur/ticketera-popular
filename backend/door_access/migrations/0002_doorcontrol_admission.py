import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("catalog", "0004_event_hidden_at_event_publication_at_and_more"),
        ("checkout", "0002_order_issued_at_alter_order_status_ticket"),
        ("door_access", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="DoorControl",
            fields=[
                ("performance", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, primary_key=True, related_name="door_control", serialize=False, to="catalog.performance")),
                ("mode", models.CharField(choices=[("digital", "Digital"), ("paper", "Papel")], default="digital", max_length=8)),
                ("locked_at", models.DateTimeField(blank=True, null=True)),
            ],
        ),
        migrations.CreateModel(
            name="Admission",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("admitted_at", models.DateTimeField()),
                ("admitted_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="admissions_recorded", to=settings.AUTH_USER_MODEL)),
                ("performance", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="admissions", to="catalog.performance")),
                ("ticket", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="admission", to="checkout.ticket")),
            ],
        ),
    ]
