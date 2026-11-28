# 6.3 · Montos ARS decimales

- Convertir columnas monetarias y sus restricciones con migraciones que preserven cada centavo y los porcentajes existentes.
- Actualizar cotizaciones firmadas, reserva, pagos, efectivo, emails, reportes y CSV. Preservar reintentos de efectivo registrados antes de migrar.
- Usar strings decimales en las API, con formato argentino en la presentación web. Confirmar si la app de puerta muestra importes.
- Verificar la migración con ventas y ajustes representativos, la suite PostgreSQL y los comandos web. Comparar el importe del proveedor con el pedido usando un descuento del 33%.

## Decisiones y evidencia

- `pricing.money.quantize_ars` implementa ROUND_HALF_UP a dos decimales. La API devuelve strings con dos decimales y conserva los puntos básicos enteros para los porcentajes.
- Las migraciones siguen hacia adelante y rechazan valores históricos fuera de `Decimal(12,2)` para evitar truncamiento silencioso. Los reintentos de efectivo siguen reconociendo los datos originales ya guardados.
- El control de puerta móvil no presenta ni recibe importes en los endpoints que consume. Pasaron su typecheck y sus 3 tests.
- En PostgreSQL, sobre el esquema anterior, sembré un pedido de dos entradas con cupón fijo, un ajuste de proveedor y un cobro en efectivo de ARS 1,01 repartido en dos ingresos. Tras migrar, el JSON y el CSV conservan cada importe y el total de ARS 20.009,03. El cupón del 33% mantiene 3300 puntos básicos.
- Pasaron 14 pruebas de carrera en PostgreSQL, 11 pruebas web, `npm run typecheck` y `npm run build`.
- La prueba del adaptador Orders con transporte simulado verifica un pedido con cupón del 33%. El descuento redondea a ARS 33,01 y el total guardado y enviado es ARS 67,01. La prueba contra el sandbox de Mercado Pago queda pendiente de credenciales.
- Pasó la suite completa del backend en PostgreSQL con 204 pruebas.
