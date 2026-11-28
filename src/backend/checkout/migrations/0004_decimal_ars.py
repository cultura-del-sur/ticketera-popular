from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import migrations, models

from pricing.migration_helpers.ars_conversion import check_deferred_constraints, convert_minor_amounts


def convert_ars(apps, schema_editor):
    convert_minor_amounts(apps, schema_editor, "checkout", {
        "Order": [('unit_original_price', ''), ('original_price', ''), ('discount', ''), ('service_fee', ''), ('total', ''), ('fee_value', 'fee_kind'), ('coupon_value', 'coupon_kind')],
    })


class Migration(migrations.Migration):
    dependencies = [("checkout", "0003_order_late_reacquired_at_alter_order_status")]

    operations = [
        migrations.RenameField(model_name="order", old_name="unit_original_price_minor", new_name="unit_original_price"),
        migrations.AlterField(model_name="order", name="unit_original_price",
                              field=models.DecimalField(max_digits=22, decimal_places=2)),
        migrations.RenameField(model_name="order", old_name="original_price_minor", new_name="original_price"),
        migrations.AlterField(model_name="order", name="original_price",
                              field=models.DecimalField(max_digits=22, decimal_places=2)),
        migrations.RenameField(model_name="order", old_name="discount_minor", new_name="discount"),
        migrations.AlterField(model_name="order", name="discount",
                              field=models.DecimalField(max_digits=22, decimal_places=2, default=0)),
        migrations.RenameField(model_name="order", old_name="service_fee_minor", new_name="service_fee"),
        migrations.AlterField(model_name="order", name="service_fee",
                              field=models.DecimalField(max_digits=22, decimal_places=2)),
        migrations.RenameField(model_name="order", old_name="total_minor", new_name="total"),
        migrations.AlterField(model_name="order", name="total",
                              field=models.DecimalField(max_digits=22, decimal_places=2)),
        migrations.AlterField(model_name="order", name="fee_value",
                              field=models.DecimalField(max_digits=22, decimal_places=2)),
        migrations.AlterField(model_name="order", name="coupon_value",
                              field=models.DecimalField(max_digits=22, decimal_places=2, blank=True, null=True)),
        migrations.RunPython(convert_ars),
        migrations.RunPython(check_deferred_constraints),
        migrations.AlterField(model_name="order", name="unit_original_price",
                              field=models.DecimalField(max_digits=12, decimal_places=2,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AlterField(model_name="order", name="original_price",
                              field=models.DecimalField(max_digits=12, decimal_places=2,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AlterField(model_name="order", name="discount",
                              field=models.DecimalField(max_digits=12, decimal_places=2, default=0,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AlterField(model_name="order", name="service_fee",
                              field=models.DecimalField(max_digits=12, decimal_places=2,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AlterField(model_name="order", name="total",
                              field=models.DecimalField(max_digits=12, decimal_places=2,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AlterField(model_name="order", name="fee_value",
                              field=models.DecimalField(max_digits=12, decimal_places=2,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AlterField(model_name="order", name="coupon_value",
                              field=models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AddConstraint(
            model_name="order",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    unit_original_price__gte=0, original_price__gte=0, discount__gte=0,
                    service_fee__gte=0, total__gte=0, fee_value__gte=0, coupon_value__gte=0,
                ),
                name="order_amounts_nonnegative",
            ),
        ),
    ]
