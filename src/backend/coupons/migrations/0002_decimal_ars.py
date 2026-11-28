from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import migrations, models

from pricing.migration_helpers.ars_conversion import check_deferred_constraints, convert_minor_amounts


def convert_ars(apps, schema_editor):
    convert_minor_amounts(apps, schema_editor, "coupons", {
        "Coupon": [('value', 'kind')],
    })


class Migration(migrations.Migration):
    dependencies = [("coupons", "0001_initial")]

    operations = [
        migrations.AlterField(model_name="coupon", name="value",
                              field=models.DecimalField(max_digits=22, decimal_places=2)),
        migrations.RunPython(convert_ars),
        migrations.RunPython(check_deferred_constraints),
        migrations.AlterField(model_name="coupon", name="value",
                              field=models.DecimalField(max_digits=12, decimal_places=2,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
    ]
