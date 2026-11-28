from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import migrations, models

from pricing.migration_helpers.ars_conversion import check_deferred_constraints, convert_minor_amounts


def convert_ars(apps, schema_editor):
    convert_minor_amounts(apps, schema_editor, "payments", {
        "PaymentAttempt": [('amount', ''), ('confirmed_amount', ''), ('processor_deduction', ''), ('provider_marketplace_fee', '')],
        "ProviderAdjustment": [('amount', '')],
    })


class Migration(migrations.Migration):
    dependencies = [("payments", "0004_notificationoutbox_attempts_and_more")]

    operations = [
        migrations.RenameField(model_name="paymentattempt", old_name="amount_minor", new_name="amount"),
        migrations.AlterField(model_name="paymentattempt", name="amount",
                              field=models.DecimalField(max_digits=22, decimal_places=2)),
        migrations.RenameField(model_name="paymentattempt", old_name="confirmed_amount_minor", new_name="confirmed_amount"),
        migrations.AlterField(model_name="paymentattempt", name="confirmed_amount",
                              field=models.DecimalField(max_digits=22, decimal_places=2, blank=True, null=True)),
        migrations.RenameField(model_name="paymentattempt", old_name="processor_deduction_minor", new_name="processor_deduction"),
        migrations.AlterField(model_name="paymentattempt", name="processor_deduction",
                              field=models.DecimalField(max_digits=22, decimal_places=2, blank=True, null=True)),
        migrations.RenameField(model_name="paymentattempt", old_name="provider_marketplace_fee_minor", new_name="provider_marketplace_fee"),
        migrations.AlterField(model_name="paymentattempt", name="provider_marketplace_fee",
                              field=models.DecimalField(max_digits=22, decimal_places=2, blank=True, null=True)),
        migrations.RenameField(model_name="provideradjustment", old_name="amount_minor", new_name="amount"),
        migrations.AlterField(model_name="provideradjustment", name="amount",
                              field=models.DecimalField(max_digits=22, decimal_places=2, blank=True, null=True)),
        migrations.RunPython(convert_ars),
        migrations.RunPython(check_deferred_constraints),
        migrations.AlterField(model_name="paymentattempt", name="amount",
                              field=models.DecimalField(max_digits=12, decimal_places=2,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AlterField(model_name="paymentattempt", name="confirmed_amount",
                              field=models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AlterField(model_name="paymentattempt", name="processor_deduction",
                              field=models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AlterField(model_name="paymentattempt", name="provider_marketplace_fee",
                              field=models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AlterField(model_name="provideradjustment", name="amount",
                              field=models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True,
                                                        validators=[MinValueValidator(Decimal("0.00"))])),
        migrations.AddConstraint(
            model_name="paymentattempt",
            constraint=models.CheckConstraint(
                condition=models.Q(
                    amount__gte=0, confirmed_amount__gte=0, processor_deduction__gte=0,
                    provider_marketplace_fee__gte=0,
                ),
                name="payment_attempt_amounts_nonnegative",
            ),
        ),
        migrations.AddConstraint(
            model_name="provideradjustment",
            constraint=models.CheckConstraint(
                condition=models.Q(amount__gte=0),
                name="provider_adjustment_amount_nonnegative",
            ),
        ),
    ]
