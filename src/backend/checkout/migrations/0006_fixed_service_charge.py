from decimal import Decimal, ROUND_HALF_UP

from django.db import migrations, models
import django.core.validators


def snapshot_existing_charges(apps, schema_editor):
    Order = apps.get_model("checkout", "Order")
    for order in Order.objects.using(schema_editor.connection.alias).all().iterator():
        if order.fee_kind == "fixed":
            charge = order.fee_value
        elif order.quantity:
            charge = (order.service_fee / order.quantity).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        else:
            charge = Decimal("0.00")
        order.service_charge = charge
        order.save(update_fields=["service_charge"])


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0008_fixed_service_charge"),
        ("checkout", "0005_remove_order_stage"),
    ]

    operations = [
        migrations.RemoveConstraint(model_name="order", name="order_amounts_nonnegative"),
        migrations.AddField(
            model_name="order", name="service_charge",
            field=models.DecimalField(max_digits=12, decimal_places=2, default=0,
                                      validators=[django.core.validators.MinValueValidator(Decimal("0.00"))]),
            preserve_default=False,
        ),
        migrations.RunPython(snapshot_existing_charges),
        migrations.RemoveField(model_name="order", name="fee_kind"),
        migrations.RemoveField(model_name="order", name="fee_value"),
        migrations.AddConstraint(
            model_name="order",
            constraint=models.CheckConstraint(
                condition=models.Q(unit_original_price__gte=0, original_price__gte=0, discount__gte=0,
                                   service_fee__gte=0, total__gte=0, service_charge__gte=0, coupon_value__gte=0),
                name="order_amounts_nonnegative",
            ),
        ),
    ]
