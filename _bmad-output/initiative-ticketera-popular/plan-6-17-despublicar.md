# Plan 6.17 · Las acciones de ocultar dicen «Despublicar»

Issue #68 · Ticket `epic-price-categories-dashboard/tickets/tickets.toml` entrada 17 · Requisito R19.

## Objetivo

La acción que saca de la vista pública un evento o una función se llama «Despublicar», en el editor y en sus confirmaciones. Es un cambio de textos: no cambian campos, endpoints, modelos ni el valor `hide` de la API.

## Criterios de aceptación

- Dado un evento o una función publicada, cuando se abre su editor, entonces el panel de publicación ofrece «Despublicar», la casilla de confirmación dice «Confirmo que quiero despublicar…» y el botón dice «Despublicar».
- Dada una publicación programada, cuando se abre el editor, entonces la confirmación dice «cancelar la programación y despublicar» y el botón «Cancelar y despublicar».
- Dada la web, cuando se busca «Ocultar»/«ocultar», entonces no queda ninguna etiqueta de acción con ese texto.
- Si la acción es inválida, la API responde «Elegí publicar o despublicar.» Si se envía `hide` con `publish_at` o `publish_at_local`, responde «Despublicar no lleva fecha de publicación.»

## Archivos

- `src/web/app/workspace/venues/[id]/events/publication-controls.tsx`: resumen, confirmación y botones.
- `src/backend/catalog/publication.py`: mensajes de validación «Elegí publicar o despublicar.» y «Despublicar no lleva fecha de publicación.».
- `src/web/tests/publication-labels.test.mjs`: renderiza el panel para evento y función, publicado y programado.

## Decisiones

- La etiqueta queda en «Despublicar», sin «evento» ni «función», como dicen el pedido de cambio y R19.
- Revisión de Nico en la PR #96: el estado resultante también se renombra. «Oculto»/«Oculta» pasa a «Despublicado»/«Despublicada» (según el género de evento o función) en badges, «Despublicado desde», los mensajes «quedó/quedará despublicado», la tabla de eventos, el filtro (`estado=despublicado`) y DESIGN.md con sus mockups. El slug viejo `estado=oculto` se acepta como alias para no romper links guardados. El valor interno `hidden` y la API no cambian.

## Verificación

- `cd src/web && npm test && npm run typecheck && npm run build`
- `cd src/backend && uv run python manage.py test`
- `grep -rni "ocultar" src/web src/backend` (excluyendo `node_modules` y `.next`) solo devuelve la aserción negativa del test.

## Resultados

- Web: `npm test` 40/40 (4 en `publication-labels.test.mjs` y uno del alias en `event-table.test.mjs`), `npm run typecheck` sin errores, `npm run build` OK.
- Backend: `manage.py test` 276/276 OK (también después de rebasear sobre 6.15). Corrido con una base de pruebas propia (`POSTGRES_DB=ticketera_s617`) y `collectstatic` previo: con la base compartida, otra sesión corría pruebas en paralelo y aparecían deadlocks y errores de la base `test_ticketera`; sin `collectstatic`, 6 pruebas del admin fallan por el manifiesto de estáticos. Nada de eso depende de este cambio.
- Grep `ocult` en `src/web`: solo el alias `oculto` del filtro (y su test) y las aserciones negativas de `publication-labels.test.mjs`.
