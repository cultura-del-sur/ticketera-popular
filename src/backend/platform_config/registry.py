"""Known platform configuration keys: their type, code default and meaning.

The registry is the single source for the typed accessor, admin validation and
the seed migration. A key missing from the table falls back to its default here.
"""

from dataclasses import dataclass
from decimal import Decimal

DECIMAL = "decimal"
POSITIVE_INTEGER = "positive_integer"
STRING = "string"

VALUE_TYPES = (
    (DECIMAL, "Monto decimal (ARS)"),
    (POSITIVE_INTEGER, "Entero positivo"),
    (STRING, "Texto"),
)


@dataclass(frozen=True)
class KnownKey:
    value_type: str
    default: object
    description: str


DEFAULT_SERVICE_CHARGE = "DEFAULT_SERVICE_CHARGE"
MAX_TICKETS_PER_ORDER = "MAX_TICKETS_PER_ORDER"

KNOWN_KEYS = {
    DEFAULT_SERVICE_CHARGE: KnownKey(
        value_type=DECIMAL,
        default=Decimal("1000.00"),
        description="Cargo de servicio por entrada, en ARS, que se precarga en cada evento nuevo.",
    ),
    MAX_TICKETS_PER_ORDER: KnownKey(
        value_type=POSITIVE_INTEGER,
        default=6,
        description="Máximo de entradas por pedido en toda la plataforma.",
    ),
}
