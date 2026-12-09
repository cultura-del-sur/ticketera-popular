from django.db import migrations, models
import django.core.validators
from decimal import Decimal


def carry_forward_fixed_charges(apps, schema_editor):
    Event = apps.get_model("catalog", "Event")
    for event in Event.objects.using(schema_editor.connection.alias).all().iterator():
        # Percentage charges cannot be converted into one fixed per-ticket amount.
        # Pre-production records are synthetic; never invent a nonzero charge.
        event.service_charge = event.fee_value if event.fee_kind == "fixed" else Decimal("0.00")
        event.save(update_fields=["service_charge"])


class Migration(migrations.Migration):
    dependencies = [("catalog", "0007_sales_opening")]

    operations = [
        migrations.RemoveConstraint(model_name="event", name="event_amounts_nonnegative"),
        migrations.AddField(
            model_name="event", name="service_charge",
            field=models.DecimalField(max_digits=12, decimal_places=2, default=0,
                                      validators=[django.core.validators.MinValueValidator(Decimal("0.00"))]),
        ),
        migrations.RunPython(carry_forward_fixed_charges),
        migrations.RemoveField(model_name="event", name="fee_kind"),
        migrations.RemoveField(model_name="event", name="fee_value"),
        migrations.AddConstraint(
            model_name="event",
            constraint=models.CheckConstraint(
                condition=models.Q(service_charge__gte=0, default_price__gte=0),
                name="event_amounts_nonnegative",
            ),
        ),
    ]
