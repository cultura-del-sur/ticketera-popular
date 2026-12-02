# Acceso público a espacios por slug

Fuente: pedido del usuario, 2026-11-27. La página pública de un espacio y sus rutas (evento, función, cotización) se acceden por slug, por ejemplo `/venues/el-taller`. Más adelante el mismo espacio se accederá por subdominio (`el-taller.<dominio>`); ese enrutamiento queda fuera de este cambio, pero el slug ya debe servir como etiqueta DNS.

## Criterios

- Dado un espacio con slug `el-taller`, cuando se abre `/venues/el-taller`, se ve su página pública; lo mismo para evento, función y cotización bajo esa ruta.
- Dada una URL pública vieja con UUID, cuando se abre, redirige a la misma ruta con el slug.
- Dado un slug que no existe, cuando se abre, se muestra «no disponible» (404 en la API).
- Dado un administrador que crea o edita un espacio, cuando guarda un slug, solo se acepta una etiqueta DNS válida (`a-z`, `0-9`, `-`, 1–63 caracteres, sin guion al inicio o al final), única y que no sea un nombre reservado (`www`, `api`, `admin`, `app`, etc.).
- Los espacios existentes reciben un slug derivado de su nombre al migrar.
- El panel de gestión, la vista previa del editor y la API autenticada siguen usando UUID.

## Implementación

- `access/slugs.py`: validador y generación de slugs; `Venue.slug` único; migraciones de esquema y datos.
- Admin de espacios: campo slug editable, prellenado desde el nombre.
- `catalog/public.py`: `public_venue` resuelve slug (o UUID como compatibilidad); las vistas públicas reciben `venue_ref` y devuelven `slug` en el espacio y `venue_slug` en el evento. El pedido devuelve `venue_slug`.
- Web: las páginas públicas redirigen a la ruta con slug cuando reciben otra referencia y arman los enlaces con el slug. La carpeta dinámica sigue llamándose `[id]` para no mover la vista previa ni los imports; ahora contiene una referencia al espacio.

## Verificación

`DJANGO_DEBUG=1 uv run python manage.py test`, `npm run typecheck`, `npm run build`, `git diff --check` y prueba manual de `/venues/<slug>` y de la redirección desde UUID.

## Desvíos

- El slug admite vacío en el formulario: si queda vacío se genera desde el nombre (`unique_slug`, con sufijo `-2`, `-3`… ante colisiones). Así los espacios creados por código o tests siguen funcionando sin pasar slug.
- La redirección desde UUID se hace en `src/web/proxy.ts` con un 307 real. Las páginas también redirigen, pero Next lo resuelve como meta-refresh porque la respuesta ya empezó a transmitirse. Se usa 307 y no 308 porque el slug se puede editar.

## Resultado

`DJANGO_DEBUG=1 uv run python manage.py test`: 195 tests OK (los de admin necesitan `collectstatic` local por el storage con manifiesto, condición previa al cambio). `npm run typecheck` y `npm run build` OK. `git diff --check` sin errores. Con el servidor local: `/venues/el-taller-demo` y sus rutas responden 200; las URLs con UUID redirigen con 307 a la ruta con slug, conservando el resto del camino y la query; la vista previa privada sigue con UUID; un slug inexistente muestra «Este espacio no está disponible».
