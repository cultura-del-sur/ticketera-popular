# #92 · Eventos sin artistas al crearlos

## Objetivo y fuentes

Permitir que la ficha del evento se guarde sin artistas, conforme al issue #92 y a la historia 2.1 de `planning-artifacts/epics.md` (FR1). #67 agrega cancelación de filas en PR #89; #58 renovará el editor. La PR #91 de imagen ya se integró a `development`. El lock 6.9 de la base quedó obsoleto; PR #89 aún toca `event-form.tsx` y necesitará integración.

## Criterios de aceptación

- Dado un administrador del espacio y un evento con los demás campos válidos, cuando envía `artists: []`, entonces la API crea el borrador en ese espacio y responde `artists: []`.
- Dado el formulario de creación, cuando abre, entonces no muestra una fila de artista; cuando pulsa «Agregar artista», entonces aparece una fila editable.
- Dada una fila agregada, cuando falta su nombre o el correo es inválido, entonces se muestra el error del campo; cuando el correo está vacío, se permite guardar.
- Dado un evento sin artistas, cuando se abre el editor y se agrega uno, entonces se guarda y la API devuelve la asociación; las vistas de lectura toleran la lista vacía.
- El alcance y la autorización por espacio de la historia 2.1 siguen vigentes.

## Archivos y decisiones

- `src/backend/catalog/services.py`: permitir la lista vacía, conservando la validación por fila y el tipo lista.
- `src/backend/catalog/tests.py`: servicio/API de creación, edición y campos inválidos.
- `src/web/app/workspace/venues/[id]/events/event-form.tsx`: estado inicial sin filas, conservando el botón de agregado y la edición.
- `src/web/app/workspace/venues/[id]/events/new/page.tsx`: aclarar que los artistas se agregan luego.
- `src/web/tests/optional-event-artists.test.mjs`: flujo de formulario y contrato web.
- Coordinación: registrar inicio, lock y estado final. Sin migraciones.

## Verificación prevista

`TICKETERA_TEST_SQLITE=1 uv run python manage.py test catalog.tests`; `TICKETERA_TEST_SQLITE=1 uv run python manage.py collectstatic --noinput` y suite backend completa; `npm test`; `npm run typecheck`; `npm run build`; `git diff --check`. Revisar el diff y el solapamiento con PR #89.

## Resultado

- `catalog.tests`: 16/16 OK con SQLite; se verificó creación vacía, respuesta de API, lectura del detalle y vista previa, agregado posterior, nombre requerido y correo opcional.
- Web: 25/25 OK, incluidas tres pruebas nuevas del formulario de creación y edición; `npm run typecheck` y `npm run build` OK.
- `makemigrations --check --dry-run`: sin cambios. `git diff --check`: OK.
- Vista pública: `EventShowcase` solo muestra la línea «Con …» cuando `event.artists.length > 0`; la vista previa consume `artists: []` sin conversión.
- Suite backend completa tras `collectstatic`: 266 tests OK, 18 omitidos (pruebas que requieren PostgreSQL). La primera corrida sin `collectstatic` falló en seis vistas de Django Admin por faltar el manifiesto de estáticos; se corrigió el entorno y se repitió con resultado verde. La suite de carreras PostgreSQL no aplica porque no se modifica checkout ni conciliación.
- PR #93 abierta contra `development`. PR #89 sigue abierta y conflictiva con `development`; modifica el mismo formulario. La integración deberá conservar su botón de cancelación y este estado inicial vacío.
