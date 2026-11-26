"""CSV representation of the already-authorized shared sales report."""

import csv
from io import StringIO


HEADERS = [
    "tipo_fila", "evento_id", "funcion_id", "fecha_funcion", "fecha_venta", "fecha_carga",
    "canal", "procedencia", "entrada_id", "pedido_id", "nombre_comprador", "email_comprador",
    "cantidad_entradas", "precio_original_centavos", "descuento_centavos",
    "tarifa_servicio_centavos", "total_centavos", "estado_pago", "tipo_ajuste",
    "importe_ajuste_centavos", "moneda_ajuste", "estado_ajuste", "fecha_ajuste",
    "motivo_excepcion", "estado_excepcion", "generado_en", "estado_actualizacion",
    "tipo_asistencia", "fecha_ingreso", "fecha_registro_asistencia",
]


def _safe(value):
    if value is None:
        return ""
    if isinstance(value, str) and value.lstrip(" \t\r\n").startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def serialize_report(report):
    """Keep row and summary amounts exactly equal to report JSON minor units."""
    output = StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=HEADERS, extrasaction="ignore")
    writer.writeheader()
    event_id = report["event"]["id"]
    generated_at = report["generated_at"]
    freshness = report["freshness"]
    dates = {item["id"]: item["starts_at"] for item in report["performances"]}

    def write(kind, **values):
        row = {"tipo_fila": kind, "evento_id": event_id, "generado_en": generated_at,
               "estado_actualizacion": freshness, **values}
        writer.writerow({key: _safe(row.get(key)) for key in HEADERS})

    for row in report["rows"]:
        write("entrada", funcion_id=row["performance_id"],
              fecha_funcion=dates.get(row["performance_id"]),
              fecha_venta=row.get("sale_on") or row["sale_at"], fecha_carga=row.get("recorded_at"),
              canal=row["channel"], procedencia=row.get("provenance"),
              entrada_id=row["ticket_id"], pedido_id=row["order_id"],
              nombre_comprador=row["buyer_name"], email_comprador=row["buyer_email"],
              cantidad_entradas=1,
              precio_original_centavos=row["original_price_minor"],
              descuento_centavos=row["discount_minor"],
              tarifa_servicio_centavos=row["service_fee_minor"],
              total_centavos=row["total_minor"], estado_pago=row["payment_outcome"])

    for item in report.get("attendance", []):
        write("asistencia", funcion_id=item["performance_id"],
              fecha_funcion=dates.get(item["performance_id"]),
              entrada_id=item["ticket_id"], pedido_id=item["order_id"],
              cantidad_entradas=item["quantity"], tipo_asistencia=item["kind"],
              fecha_ingreso=item["admitted_at"], fecha_registro_asistencia=item["recorded_at"])

    def total(kind, values, performance_id=None):
        write(kind, funcion_id=performance_id, fecha_funcion=dates.get(performance_id),
              cantidad_entradas=values["tickets"],
              precio_original_centavos=values["original_price_minor"],
              descuento_centavos=values["discount_minor"],
              tarifa_servicio_centavos=values["service_fee_minor"],
              total_centavos=values["total_minor"])

    total("total_filtrado", report["filtered_totals"])
    total("total_evento", report["event_totals"])
    for performance in report["performance_totals"]:
        total("total_funcion", performance, performance["performance_id"])

    for adjustment in report["payment_adjustments"]:
        write("ajuste", pedido_id=adjustment["order_id"], tipo_ajuste=adjustment["kind"],
              importe_ajuste_centavos=adjustment["amount_minor"],
              moneda_ajuste=adjustment["currency"], estado_ajuste=adjustment["provider_status"],
              fecha_ajuste=adjustment["observed_at"])
    for exception in report["payment_exceptions"]:
        write("pago_sin_entrada", pedido_id=exception["order_id"],
              funcion_id=exception["performance_id"],
              fecha_funcion=dates.get(exception["performance_id"]),
              cantidad_entradas=exception["quantity"], total_centavos=exception["total_minor"],
              motivo_excepcion=exception["reason"],
              estado_excepcion="resuelto" if exception["resolved_at"] else "pendiente")
    for unavailable in report["unavailable_channels"]:
        write("canal_no_disponible", canal=unavailable)
    return "\ufeff" + output.getvalue()
