from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("catalog", "0008_fixed_service_charge")]

    operations = [
        migrations.RemoveField(model_name="event", name="max_tickets_per_order"),
    ]
