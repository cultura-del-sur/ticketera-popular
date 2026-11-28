"""Frozen conversion routines for the Epic 6 ARS data migrations."""

from decimal import Decimal
from itertools import batched


def convert_minor_amounts(apps, schema_editor, app_label, definitions):
    alias = schema_editor.connection.alias
    for name, fields in definitions.items():
        model = apps.get_model(app_label, name)
        queryset = model.objects.using(alias).order_by("pk")
        for batch in batched(queryset.iterator(chunk_size=200), 200):
            for row in batch:
                for field, kind_field in fields:
                    value = getattr(row, field)
                    if value is not None and (not kind_field or getattr(row, kind_field) == "fixed"):
                        setattr(row, field, value / 100)
                    if value is not None and not Decimal("0") <= getattr(row, field) <= Decimal("9999999999.99"):
                        raise ValueError(f"{app_label}.{name}.{field} on {row.pk} cannot fit decimal ARS")
            queryset.bulk_update(batch, [field for field, _ in fields])


def check_deferred_constraints(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("SET CONSTRAINTS ALL IMMEDIATE")
