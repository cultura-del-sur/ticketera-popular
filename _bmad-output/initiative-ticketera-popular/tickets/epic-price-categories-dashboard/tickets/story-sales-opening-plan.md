# 6.4 implementation plan

- Forward-migrate the order foreign key and snapshot out of checkout before deleting the stage table. Add the nullable performance opening and keep historical order terms, coupon uses and all admissions.
- Use the configured performance base price for new orders. Existing performances have no new opening by default. New signed quotes omit stage data, so outstanding pre-change quotes require a fresh quote. Translate prior stage availability exceptions to sales closed.
- Derive occupied capacity from held and issued order quantities, cash sales and pending manual admissions. Serialize online reservations and late payment inventory changes on the performance and the applicable coupon. Keep the paper closure for new sales and existing reconciliation semantics for previously placed orders.
- Reuse venue-local date validation in the performance form, allow clearing the optional opening, and remove stage controls from the editor, offer and artist views.
- Verify historical fixture migration, local-time/start boundaries, publishing without an opening, quote invalidation, exhausted and closed offers, and preserved checkout and door behavior. Run the complete backend suite and run the PostgreSQL concurrency suite twice, including two buyers competing for one available ticket. Verify web tests, typecheck and build.

## Correcciones de revisión de #81

- Al crear o editar una función, si la apertura coincide con el inicio o lo supera, devolver un error en `sales_open_at_local` y conservar los datos guardados. Validar el estado final de ambos campos también en PATCH parciales.
- Actualizar los seis textos de la web que todavía mencionan etapas.
- Repetir suite backend y dos corridas de concurrencia en PostgreSQL, más pruebas, typecheck y build web.

Verificación: 236/236 en PostgreSQL, 18/18 carreras PostgreSQL en cada una de dos corridas, 14/14 pruebas web, typecheck y build correctos. La búsqueda de `etapa|preventa` en la web no arrojó coincidencias. La integración posterior de la base solo cambió documentación.

## Revisión de integración

La conversión local a UTC ahora devuelve un error de campo si la fecha desborda. Se verificó la reducción de cupo con una reserva vencida y se endureció la aserción de la carrera de aprobación tardía. PostgreSQL 236/236 y dos corridas de concurrencia 18/18. El código web corresponde a las 14 pruebas, typecheck y build ya aprobados. Se mantiene la granularidad de bloqueo de R5.
