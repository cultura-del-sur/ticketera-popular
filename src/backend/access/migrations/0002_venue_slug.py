from django.db import migrations, models

import access.slugs


def assign_slugs(apps, schema_editor):
    Venue = apps.get_model("access", "Venue")
    used = set()
    for venue in Venue.objects.order_by("name", "id"):
        venue.slug = access.slugs.unique_slug(venue.name, taken=used.__contains__)
        used.add(venue.slug)
        venue.save(update_fields=["slug"])


class Migration(migrations.Migration):
    dependencies = [("access", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="venue", name="slug", field=models.CharField(max_length=63, null=True),
        ),
        migrations.RunPython(assign_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="venue", name="slug",
            field=models.CharField(
                blank=True,
                help_text="Dirección pública del espacio (/venues/<slug>) y futuro subdominio. Vacío: se genera desde el nombre.",
                max_length=63, unique=True, validators=[access.slugs.validate_slug],
            ),
        ),
    ]
