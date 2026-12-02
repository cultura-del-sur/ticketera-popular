# Precios, límites y preventas en el editor de eventos

Fuente: comentarios del usuario sobre la ficha del evento, 2026-11-27. El brief ubica las preventas en una fase posterior, pero la aplicación actual ya implementa etapas de venta por función; este cambio aclara su ubicación y uso sin alterar la lógica comercial.

## Criterios

- Dado un evento nuevo o existente, cuando se abre Precios y límites, se entienden el precio inicial de funciones y el límite por pedido sin el término «configuración de entradas».
- Dado un evento existente, cuando se busca una preventa, se muestra que se configura en las etapas de cada función y se ofrece una ruta para llegar a ellas.
- Dada una función, cuando se abren las etapas, se explica cómo representar preventa y venta general, sus precios, cupos y horarios locales.
- Los datos ya guardados y sus reglas de venta permanecen intactos.

## Implementación

Archivos: formulario de evento, CSS de workspace, lista de funciones, CSS de funciones, formulario y página de etapas de función. Se cambian textos, jerarquía y navegación; no cambia el contrato de API ni el modelo de datos.

Verificación: `npm run typecheck`, `npm run build`, `git diff --check` y revisión de la interfaz en ancho móvil y escritorio. Riesgo: la preventa sigue expresada como etapas numeradas, sin nombres persistidos.

## Resultado

Los campos del evento explican el precio inicial y el límite por pedido. El panel de preventas enlaza a funciones y cada función enlaza directamente a sus etapas. La pantalla de etapas explica preventa, venta general y traspaso de entradas no vendidas. El servicio existente confirma que la etapa vigente es la última abierta y recibe el remanente de etapas anteriores.

`npm run typecheck` y `npm run build` finalizaron correctamente. La revisión con navegador mostró la sección del evento, las siete funciones de ejemplo de Milonga de verano con enlaces directos a sus etapas, y la pantalla de etapas en 390 y 1440 px sin desbordamiento horizontal. `git diff --check` finalizó sin errores. No se ejecutó una compra porque este cambio no modifica la lógica comercial.
