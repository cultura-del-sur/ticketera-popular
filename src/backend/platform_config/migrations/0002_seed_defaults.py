from django.db import migrations

# Values are frozen here on purpose: later registry changes must not rewrite history.
SEED = (
    ("DEFAULT_SERVICE_CHARGE", "decimal", "1000.00", "Cargo de servicio por entrada, en ARS, que se precarga en cada evento nuevo."),
    ("MAX_TICKETS_PER_ORDER", "positive_integer", "6", "Máximo de entradas por pedido en toda la plataforma."),
)


def seed(apps, schema_editor):
    ConfigEntry = apps.get_model("platform_config", "ConfigEntry")
    for key, value_type, value, description in SEED:
        ConfigEntry.objects.get_or_create(
            key=key, defaults={"value_type": value_type, "value": value, "description": description},
        )


class Migration(migrations.Migration):
    dependencies = [("platform_config", "0001_initial")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
