from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("checkout", "0004_decimal_ars")]

    operations = [
        migrations.RemoveField(model_name="order", name="stage"),
        migrations.RemoveField(model_name="order", name="stage_id_snapshot"),
    ]
