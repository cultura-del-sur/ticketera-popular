from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0006_decimal_ars"),
        ("checkout", "0005_remove_order_stage"),
    ]

    operations = [
        migrations.AddField(
            model_name="performance",
            name="sales_open_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.DeleteModel(name="SalesStage"),
    ]
