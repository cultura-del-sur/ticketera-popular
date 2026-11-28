from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import migrations, models

from pricing.migration_helpers.ars_conversion import check_deferred_constraints, convert_minor_amounts


def convert_ars(apps, schema_editor):
    convert_minor_amounts(apps, schema_editor, "cash_sales", {
        "CashSale": [('collected', '')],
    })


class Migration(migrations.Migration):
    dependencies = [("cash_sales", "0002_cashadmission_admitted_on_and_more")]

    operations = [
        migrations.RemoveConstraint(model_name="cashsale", name="cash_sale_positive_collected"),
        migrations.RenameField(model_name="cashsale", old_name="collected_minor", new_name="collected"),
        migrations.AlterField(model_name="cashsale", name="collected",
                              field=models.DecimalField(max_digits=22, decimal_places=2)),
        migrations.RunPython(convert_ars),
        migrations.RunPython(check_deferred_constraints),
        migrations.AlterField(model_name="cashsale", name="collected",
                              field=models.DecimalField(max_digits=12, decimal_places=2,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AddConstraint(model_name="cashsale",
                                 constraint=models.CheckConstraint(condition=models.Q(collected__gt=0),
                                                                   name="cash_sale_positive_collected")),
    ]
