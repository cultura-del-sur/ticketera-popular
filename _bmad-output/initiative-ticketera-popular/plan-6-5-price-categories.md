# 6.5 · Categorías de precio por función

[Issue #64](https://github.com/cultura-del-sur/ticketera-popular/issues/64) · R6 y parte de R1 · Base `1de6664`.

- Dada una función, al guardar General $ 10.000 y Jubilados $ 7.000, el editor y la oferta pública muestran ambas categorías en el orden elegido. Comparten el cupo de la función.
- Al guardar una lista vacía, un nombre vacío o repetido, o un monto menor a $ 0,01, la API señala el campo correspondiente y conserva los datos guardados.
- Si una categoría ya tiene entradas vendidas, se puede renombrar o cambiar su precio para ventas futuras. El pedido conserva su precio histórico y la categoría queda protegida contra el borrado.
- Migrar precios base positivos a una categoría General por función, sin redondear ni cambiar el importe. Las filas históricas con precio cero conservan su precio original en esta migración y necesitan un precio válido antes de pasar a la oferta por categorías.
- Implementar los cambios en catálogo, en el editor de funciones y en la oferta pública. Mantener la compra de una sola categoría durante la transición. La 6.16 genera categorías desde los valores del evento y la 6.6 incorpora varias categorías al pedido.
- Verificar la migración de una función histórica, los errores de campo y la conservación de datos en las escrituras rechazadas. Ejecutar `manage.py makemigrations --check --dry-run`, la suite backend y las carreras PostgreSQL si cambian los caminos de checkout. Ejecutar `npm test`, `npm run typecheck` y `npm run build` al integrar la interfaz.

Primera entrega: modelo y migración `catalog/0010_price_categories` (renumerada desde `0008` al rebasar sobre `development` con 6.7 y 6.8). Pasaron 39 pruebas de catálogo y migración en la ejecución configurada con PostgreSQL y `makemigrations --check --dry-run`. El fixture de conversión histórica usa SQLite aislado. Quedan la escritura del editor, la oferta pública y la protección de las categorías con ventas.
