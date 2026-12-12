---
title: "Visitors browse a venue's events as a card grid"
ticket: 14
status: in-review
assignee: "limonrojo-nm"
type: feature
created: '2026-12-12'
baseline_revision: 'd5f7b999c99999e5376bf91e20ff94fe512a32c8'
route: quick
risk: low
---

GitHub #56 · rama `feat/6-14-public-events-grid` · cubre R18 (scp 6.14) · espera a 6.9 (imagen del evento, PR #91, mergeada).

## Objetivo

La página pública del espacio (`/venues/<slug>`) lista los eventos publicados como una grilla de tarjetas responsive en lugar de la lista de filas actual. Cada tarjeta muestra la imagen subida (6.9) o el fallback, el título y la próxima función.

## Criterios de aceptación

- **Dado** un espacio con eventos publicados, **cuando** un visitante abre su página a 375 px, **entonces** ve una tarjeta por fila, sin desplazamiento horizontal.
- **Dado** el mismo espacio, **cuando** la abre a 1280 px, **entonces** ve varias tarjetas por fila.
- **Dada** cualquier tarjeta, **entonces** muestra la imagen del evento (o el fallback si no hay imagen o falla la carga), el título y la próxima función («Próxima: <día> <dd> de <mes> · <hh:mm> h», en la zona del espacio); un evento sin funciones públicas dice «Sin funciones próximas».
- **Dado** el orden que devuelve la API (provisional, EXPERIENCE.md OQ-2), **entonces** la grilla lo conserva tal cual.

## Archivos

- `src/web/app/venues/[id]/event-card.tsx` (nuevo): `PublicEventCard`, tarjeta de un evento.
- `src/web/app/venues/[id]/page.tsx`: la sección «Próximos encuentros» renderiza `<ul class="public-event-grid">` con `PublicEventCard`.
- `src/web/components/public-artwork.tsx`: la variante `compact` (solo usada por la lista vieja) pasa a `card`, que dibuja la imagen con relación 4:3 recortada y un fallback a escala.
- `src/web/app/venues/public.css`: reglas de la grilla y de la tarjeta; se quitan las reglas `public-event-row*` que dejan de usarse.
- `src/web/tests/public-event-grid.test.mjs` (nuevo).

## Decisiones

- Se mantiene el estilo editorial actual de las páginas del comprador (Georgia, bordes finos, `--surface-raised`); la migración al look HUD es una pasada posterior.
- Grilla CSS `repeat(auto-fill, minmax(min(100%, 280px), 1fr))`: a 375 px el ancho útil (~335 px) da una columna; a 1280 px (~1180 px útiles) da cuatro. Sin media queries para el número de columnas.
- La tarjeta conserva lo que ya mostraba la fila además de lo pedido: disponibilidad de la próxima función, precio «Desde» cuando está a la venta y la acción «Ver evento». Se quita la descripción para que las tarjetas tengan alto parejo.
- Sin cambios de backend: el orden y los datos vienen del endpoint público existente.

## Verificación

- `cd src/web && npm test && npm run typecheck && npm run build`
- `cd src/backend && uv run python manage.py test` (sin cambios de backend; corrida de regresión)
- Visual a 375 px y 1280 px con `./ticketera-dev`.

## Desvíos

- El contador «N funciones públicas» de la fila vieja escribía «funciónes»; la tarjeta usa «1 función pública» / «N funciones públicas» y lo omite cuando no hay funciones (ya lo dice «Sin funciones próximas»).
- La regla `max-h-72 object-contain` de `PublicEventImage` se pisa dentro de la tarjeta para que la imagen llene el recuadro 4:3 recortada (`object-fit: cover`); el hero no cambia.

## Resultados

- Web: `npm test` 37/37 (5 nuevos en `tests/public-event-grid.test.mjs`), `npm run typecheck` sin errores, `npm run build` ok.
- Backend: `manage.py test` 276 tests OK (sin cambios de backend). Requiere `collectstatic` previo para los tests del admin y una base de prueba propia (`POSTGRES_DB=ticketera_w614`) si otra sesión usa `test_ticketera` a la vez.
- Visual con el backend local (`el-taller-demo`, 8 eventos, todos sin imagen): a 375 px la grilla tiene una columna (318 px) sin desplazamiento horizontal; a 1280 px, tres columnas de 368 px. Con una imagen inyectada de 600×900, la imagen llena exacto el recuadro 4:3 de la tarjeta. Los datos locales no tienen imágenes subidas, así que la imagen real de 6.9 solo se verificó con esa inyección y en los tests.

## Alineación con #101 (próxima función ya pasada)

- Se integraron con merge `origin/development` (con #96) y `origin/fix/public-next-showing-past` (#101, sin mergear todavía: hay que mergearla antes que esta). El único conflicto fue `page.tsx`, y quedó la grilla.
- La tarjeta usa `nextPerformance(event)` (basado en `next_performance_id`) y cuenta `upcoming_performance_count`. Sin próxima función muestra «Sin funciones próximas», sin estado de venta ni precio.
- `tests/public-next-performance.test.mjs` (de #101) ahora renderiza la página a través de `PublicEventCard`, y `tests/public-event-grid.test.mjs` cubre tres casos: pasada + futura, solo pasadas y sin funciones.
- Resultados: web 50/50 tests, typecheck y build ok; backend 280 OK. Visual con el backend de la rama (puerto 8014) contra `el-taller-demo`: 1 columna a 375 px y 3 a 1280 px. Dos eventos muestran su próxima función; los otros seis muestran «Sin funciones próximas», sin contador ni estado.
