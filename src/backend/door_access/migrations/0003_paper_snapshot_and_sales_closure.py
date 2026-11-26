import uuid

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("door_access", "0002_doorcontrol_admission"),
    ]

    operations = [
        migrations.AddField(
            model_name="doorcontrol", name="online_sales_closed_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="doorcontrol", name="closed_by",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                    related_name="door_sales_closures", to=settings.AUTH_USER_MODEL),
        ),
        migrations.CreateModel(
            name="PaperSnapshot",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("generated_at", models.DateTimeField()),
                ("document", models.JSONField()),
                ("generated_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                                                   related_name="paper_snapshots", to=settings.AUTH_USER_MODEL)),
                ("performance", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT,
                                                      related_name="paper_snapshot", to="catalog.performance")),
            ],
        ),
    ]
