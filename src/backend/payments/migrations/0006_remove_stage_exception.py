from django.db import migrations, models


def use_sales_closed(apps, schema_editor):
    apps.get_model("payments", "PaymentException").objects.using(schema_editor.connection.alias).filter(
        reason="stage_unavailable",
    ).update(reason="sales_closed")


class Migration(migrations.Migration):
    dependencies = [("payments", "0005_decimal_ars")]

    operations = [
        migrations.RunPython(use_sales_closed),
        migrations.AlterField(
            model_name="paymentexception",
            name="reason",
            field=models.CharField(
                choices=[
                    ("capacity_unavailable", "Sin capacidad"),
                    ("coupon_unavailable", "Cupón no disponible"),
                    ("sales_closed", "Venta cerrada"),
                ],
                max_length=32,
            ),
        ),
    ]
