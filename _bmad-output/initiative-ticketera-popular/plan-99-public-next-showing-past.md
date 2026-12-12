# Plan · #99 La página pública muestra funciones pasadas como próxima

## Objetivo

En la grilla pública del espacio, «Próxima» nombra solo una función pública que
todavía no empezó. Un evento cuyas funciones públicas ya pasaron sigue en la
lista, sin próxima función.

## Causa raíz

`publication.public_performances` devuelve todas las funciones públicas del
evento, pasadas incluidas, en el orden del modelo (`starts_at`, `id`). La web
(`app/venues/[id]/page.tsx`) toma `event.performances[0]` como próxima, así que
la función pasada más antigua aparece como «Próxima» con «Venta cerrada». El
orden de la grilla en `public.venue_offers` ya filtraba funciones futuras, pero
ese cálculo no llegaba al payload.

## Criterios de aceptación

- **Dado** un evento público con una función pasada y otra futura, **cuando** se
  pide la grilla pública, **entonces** `next_performance_id` es la futura y la
  web la muestra como «Próxima».
- **Dado** un evento público con solo funciones pasadas, **cuando** se pide la
  grilla, **entonces** el evento sigue listado al final, `next_performance_id`
  es `null` y la web muestra «Sin funciones próximas» sin estado de venta.
- **Dada** una función que empieza exactamente ahora, **entonces** no es próxima
  (coincide con el estado `closed`, que usa `starts_at <= now`).

## Decisiones

- Regla: próxima = primera función pública con `starts_at > now`. Se usa `>`
  y no `>=` para coincidir con `offer_availability`, que cierra la venta cuando
  `starts_at <= now`; el orden de la grilla usa la misma función.
- Los eventos sin funciones futuras siguen apareciendo, después de los que sí
  tienen, como dice el plan 2.5 y EXPERIENCE.md ([ASSUMPTION] de orden; OQ-2
  pendiente con El Taller). Las funciones pasadas siguen en `performances`
  (estado `closed`) para no cambiar el detalle del evento.
- El backend es la fuente: agrega `next_performance_id` a cada evento público;
  la web solo lo resuelve con `nextPerformance(event)`.

## Archivos

- `src/backend/catalog/public.py`, `publication_rest.py`, `test_public.py`
- `src/web/lib/public-offers.ts`, `src/web/app/venues/[id]/page.tsx`,
  `src/web/tests/public-next-performance.test.mjs`

## Verificación

- `POSTGRES_DB=ticketera_fix_next uv run python manage.py test`
- `npm test`, `npm run typecheck`, `npm run build` en `src/web`

## Resultados

Resultados del 2026-12-12: backend completo 278 tests OK con
`POSTGRES_DB=ticketera_fix_next` (tras `collectstatic`, luego borrado);
`makemigrations --check` sin cambios. Los dos tests nuevos de
`catalog.test_public` fallan con el `publication_rest.py` anterior. Web:
`npm test` 37/37, `npm run typecheck` sin errores, `npm run build` OK.
Falta revisar visualmente con los datos demo de `el-taller-demo`.

## Ajustes tras la revisión

Nico confirmó la regla: todo evento sin funciones futuras va al final con «Sin
funciones próximas», también si no tiene ninguna función pública. El contador de
la fila cuenta solo funciones futuras y se oculta en 0; el backend lo expone como
`upcoming_performance_count` con el mismo criterio que `next_performance_id`.
Un test renderiza las filas de `page.tsx` (pasada + futura, solo pasadas, sin
funciones). Tras integrar `development` (con #96): backend 280 tests OK,
`npm test` 43/43, typecheck y build OK.
