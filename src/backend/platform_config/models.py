import re
import uuid
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import models

from . import registry

KEY_PATTERN = re.compile(r"[A-Z][A-Z0-9_]*")
CENT = Decimal("0.01")
MAX_AMOUNT = Decimal("10000000000")  # fits the ARS DecimalField(max_digits=12, decimal_places=2) of story 6.3


def validate_key(value):
    if not KEY_PATTERN.fullmatch(value or ""):
        raise ValidationError("Usá MAYÚSCULAS, números y guiones bajos, empezando con una letra (por ejemplo DEFAULT_SERVICE_CHARGE).")


def parse_value(value_type, raw):
    """Return the typed value of a stored text value, or raise ValidationError."""
    text = (raw or "").strip()
    if value_type == registry.DECIMAL:
        try:
            amount = Decimal(text)
        except InvalidOperation:
            raise ValidationError("Ingresá un monto decimal, por ejemplo 1000.00.") from None
        if not amount.is_finite() or amount < 0:
            raise ValidationError("Ingresá un monto igual o mayor que cero.")
        if amount >= MAX_AMOUNT:
            raise ValidationError("Ingresá un monto menor que 10.000.000.000.")
        if amount != amount.quantize(CENT, rounding=ROUND_HALF_UP):
            raise ValidationError("Usá como máximo dos decimales.")
        return amount.quantize(CENT, rounding=ROUND_HALF_UP)
    if value_type == registry.POSITIVE_INTEGER:
        message = "Ingresá un número entero mayor que cero."
        if not re.fullmatch(r"[0-9]+", text):
            raise ValidationError(message)
        try:
            number = int(text)
        except ValueError:  # more digits than Python's int conversion limit
            raise ValidationError(message) from None
        if number <= 0:
            raise ValidationError(message)
        return number
    if value_type == registry.STRING:
        if not text:
            raise ValidationError("Ingresá un valor.")
        return text
    raise ValidationError("Tipo de valor desconocido.")


class ConfigEntry(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField("clave", max_length=100, unique=True, validators=[validate_key])
    value_type = models.CharField("tipo", max_length=32, choices=registry.VALUE_TYPES)
    value = models.TextField("valor")
    description = models.TextField("descripción", blank=True)
    updated_at = models.DateTimeField("actualizado", auto_now=True)

    class Meta:
        ordering = ("key",)
        verbose_name = "entrada de configuración"
        verbose_name_plural = "entradas de configuración"

    def clean(self):
        errors = {}
        known = registry.KNOWN_KEYS.get(self.key)
        if known and self.value_type != known.value_type:
            errors["value_type"] = f"{self.key} debe ser de tipo «{dict(registry.VALUE_TYPES)[known.value_type]}»."
        elif self.value_type:
            try:
                self.value = str(parse_value(self.value_type, self.value))
            except ValidationError as error:
                errors["value"] = error.messages
        if errors:
            raise ValidationError(errors)

    def typed_value(self):
        return parse_value(self.value_type, self.value)

    def __str__(self):
        return self.key
