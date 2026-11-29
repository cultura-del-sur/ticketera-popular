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
