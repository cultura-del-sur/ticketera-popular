# Plan 6.7 — Cargo de servicio fijo en ARS

## Objetivo

Cada evento guarda un `service_charge` ARS Decimal por entrada, precargado desde `DEFAULT_SERVICE_CHARGE` al crearlo y editable después. La cotización y el pedido usan y conservan ese importe sin opción porcentual.

## Criterios de aceptación

- Dado un default global de $ 1.000, cuando una administración abre el formulario de evento nuevo, ve $ 1.000 precargados; al guardarlo, el evento conserva ese importe.
- Dado un evento existente, cuando cambia su cargo, las cotizaciones nuevas usan el nuevo importe; los pedidos anteriores conservan su cargo y total.
- Dada una entrada de $ 10.000, cuando se muestra la oferta o cotización, el cargo fijo aparece después del precio con la etiqueta «Cargo de servicio».
- Dado un importe negativo, inválido o un intento de enviar los campos retirados `fee_kind`/`fee_value`, la API rechaza la edición con un error explícito.
- Dada una invitación del 100 %, el cargo se condona y no se requiere pago.

## Cambios previstos

- `catalog`: modelo y migración del evento, servicio de validación, serialización y administrador; lectura autorizada de defaults.
- `pricing` y `checkout`: cargo fijo en la cotización y snapshot por pedido; migración del snapshot y contratos de API.
- `src/web`: campo único del editor, precarga del default, tipos y presentación de la oferta y vista de artista.
- Pruebas del flujo de creación, cambios posteriores, cotización, reserva e invitación, más migración de datos de prueba.

## Decisiones

- El default se lee al crear un evento y no se consulta de nuevo para eventos existentes.
- Los eventos de prueba con cargo porcentual previo pasan a cargo fijo cero; los pedidos existentes mantienen `service_fee` y `total`, y su cargo unitario histórico se deriva de `service_fee / quantity` con redondeo ARS. Los datos locales y de staging son de prueba según la decisión de Nico del 2026-11-28.
- La 6.16 modifica la configuración de precios por defecto, independiente del cargo de servicio. Esta rama sale de la base actual; resolveremos la numeración de migraciones al integrar las ramas del epic.

## Verificación

- Migraciones y tests de Django, incluidas pruebas de cotización, reserva y snapshot.
- `npm test`, `npm run typecheck` y `npm run build` en `src/web`.
- Revisión de `git diff --check` y de referencias al cargo porcentual en código de producción.

## Resultados

- API: se agrega `GET /api/v1/venues/{venue}/events/defaults/`, con la misma autorización de administración que los eventos y `Cache-Control: no-store`. El formulario precarga ese valor; un evento nuevo lo captura al guardar.
- El cargo fijo por entrada reemplaza `fee_kind`/`fee_value` en `Event`, `Order`, cotizaciones y respuestas públicas. La oferta y el desglose muestran el cargo a continuación del precio de la entrada. El total del pedido continúa en `service_fee` y el cargo unitario queda en `Order.service_charge`.
- Migración: los eventos de prueba con cargo fijo retienen el importe; los porcentuales pasan a cero. Los pedidos históricos retienen `service_fee` y `total`; su nuevo snapshot unitario se deriva del cargo fijo antiguo o del total del cargo por cantidad.
- Verificación: 241 pruebas backend con SQLite (18 omitidas por requerir PostgreSQL); 79 pruebas enfocadas sobre PostgreSQL; 2 carreras de checkout sobre PostgreSQL; 14 pruebas web; typecheck y build web; `makemigrations --check` y `git diff --check`, todos en verde.
- Límite de integración: la rama 6.4 aún no se integró y genera migraciones en las mismas apps. Hay que reconciliar los dos linajes antes de mergear 6.7.

## Integración con `development` (2026-12-09)

- `development` en `7b096a9` incorpora 6.4 mediante un squash. Un merge directo produjo conflictos `add/add` en numerosos archivos por el historial; el árbol de resolución parte del contenido de `development` y aplica solo el diff propio de 6.7 (`a09a4b9..fc4911f`). El merge conserva ambos padres y no reescribe la rama.
- Conflictos de contenido resueltos en coordinación, publicación pública, pruebas de oferta, cotización y checkout, y vista de artista. Se conservaron la apertura opcional y la eliminación de etapas de 6.4 junto con el cargo fijo de 6.7.
- Migraciones de 6.7 renumeradas a `catalog/0008_fixed_service_charge.py` y `checkout/0006_fixed_service_charge.py`, después de `catalog/0007_sales_opening.py` y `checkout/0005_remove_order_stage.py`. La prueba de migración histórica usa los nombres nuevos.
- La prueba de capacidad que creaba un pedido con `fee_kind` y `fee_value` ahora usa `service_charge`. Una prueba de publicación con fecha fija se ejecuta bajo un reloj simulado para que siga verificando 404 antes de la publicación y 200 después.
- Verificación: `makemigrations --check --dry-run --noinput` sin cambios; backend completo en PostgreSQL **240/240**; suite de carreras PostgreSQL **14/14**; web **14/14**, typecheck y build aprobados; `git diff origin/development --check` sin errores.
- CR de integración: el diff contra `development` contiene los cambios de 6.7 y las correcciones de tres pruebas necesarias por el linaje de 6.4 y el paso de la fecha de publicación. Se revisaron la serialización pública, la vista de artista, el snapshot del pedido y las dependencias de migraciones. No se hallaron bloqueantes nuevos.
- La primera corrida SQLite detectó una prueba con campos retirados, una referencia a los nombres viejos de migración y una fecha fija vencida; se corrigieron. Las pruebas de admin necesitaron `collectstatic` en este worktree; tras hacerlo, el grupo enfocado pasó **30/30**. La suite completa en PostgreSQL es la verificación final.
- El merge está resuelto en el worktree de 6.7, sin commit ni push. Actualizar #82 requiere autorización de Nico para ambos pasos; #87 continúa separado y deberá revisar su propia integración después.
