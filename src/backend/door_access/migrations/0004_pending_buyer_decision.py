import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("door_access", "0003_paper_snapshot_and_sales_closure"),
    ]

    operations = [
        migrations.CreateModel(
            name="PendingBuyerDecision",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("idempotency_key", models.UUIDField(unique=True)),
                ("request_fingerprint", models.CharField(max_length=64)),
                ("choice", models.CharField(choices=[("admit", "Permitir ingreso"), ("deny", "No permitir ingreso")], max_length=5)),
                ("context", models.TextField(max_length=1000)),
                ("observed_payment_state", models.CharField(max_length=12)),
                ("observed_order_status", models.CharField(max_length=24)),
                ("observed_checked_at", models.DateTimeField(blank=True, null=True)),
                ("decided_at", models.DateTimeField()),
                ("decided_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="pending_door_decisions", to=settings.AUTH_USER_MODEL)),
                ("order", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="pending_door_decisions", to="checkout.order")),
                ("snapshot", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="pending_decisions", to="door_access.papersnapshot")),
            ],
        ),
        migrations.CreateModel(
            name="PendingBuyerDoorAdmission",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("admitted_quantity", models.PositiveIntegerField()),
                ("admitted_at", models.DateTimeField()),
                ("admitted_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="pending_buyer_admissions", to=settings.AUTH_USER_MODEL)),
                ("decision", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name="actual_admission", to="door_access.pendingbuyerdecision")),
                ("order", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="pending_door_admissions", to="checkout.order")),
            ],
        ),
    ]
