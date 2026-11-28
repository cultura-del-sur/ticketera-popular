from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import migrations, models

from pricing.migration_helpers.ars_conversion import check_deferred_constraints, convert_minor_amounts


def convert_ars(apps, schema_editor):
    convert_minor_amounts(apps, schema_editor, "catalog", {
        "Event": [('fee_value', 'fee_kind'), ('default_price', '')],
        "Performance": [('base_price', '')],
        "SalesStage": [('price', '')],
    })


class Migration(migrations.Migration):
    dependencies = [("catalog", "0005_performance_rendered_at_performance_rendered_by")]

    operations = [
        migrations.RemoveConstraint(model_name="salesstage", name="stage_positive_price"),
        migrations.AlterField(model_name="event", name="fee_value",
                              field=models.DecimalField(max_digits=22, decimal_places=2, default=0)),
        migrations.RenameField(model_name="event", old_name="default_price_minor", new_name="default_price"),
        migrations.AlterField(model_name="event", name="default_price",
                              field=models.DecimalField(max_digits=22, decimal_places=2, blank=True, null=True)),
        migrations.RenameField(model_name="performance", old_name="base_price_minor", new_name="base_price"),
        migrations.AlterField(model_name="performance", name="base_price",
                              field=models.DecimalField(max_digits=22, decimal_places=2)),
        migrations.RenameField(model_name="salesstage", old_name="price_minor", new_name="price"),
        migrations.AlterField(model_name="salesstage", name="price",
                              field=models.DecimalField(max_digits=22, decimal_places=2)),
        migrations.RunPython(convert_ars),
        migrations.RunPython(check_deferred_constraints),
        migrations.AlterField(model_name="event", name="fee_value",
                              field=models.DecimalField(max_digits=12, decimal_places=2, default=0,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AlterField(model_name="event", name="default_price",
                              field=models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AlterField(model_name="performance", name="base_price",
                              field=models.DecimalField(max_digits=12, decimal_places=2,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AlterField(model_name="salesstage", name="price",
                              field=models.DecimalField(max_digits=12, decimal_places=2,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AddConstraint(model_name="salesstage",
                                 constraint=models.CheckConstraint(condition=models.Q(price__gt=0),
                                                                   name="stage_positive_price")),
        migrations.AddConstraint(
            model_name="event",
            constraint=models.CheckConstraint(
                condition=models.Q(fee_value__gte=0, default_price__gte=0),
                name="event_amounts_nonnegative",
            ),
        ),
        migrations.AddConstraint(
            model_name="performance",
            constraint=models.CheckConstraint(
                condition=models.Q(base_price__gte=0),
                name="performance_price_nonnegative",
            ),
        ),
    ]
