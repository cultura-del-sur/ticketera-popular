# Plan 6.8 — Máximo global de entradas por pedido

## Objetivo y criterios

- Dado `MAX_TICKETS_PER_ORDER=6`, cuando el comprador abre checkout, ve «máximo 6 entradas por pedido».
- Dado ese máximo, cuando cotiza 7, recibe `invalid_quantity` con el 6 en mensaje y campo; una reserva con un quote previo de 7 también se rechaza si el máximo baja a 6.
- Dado un evento en el editor o en la API, no se ofrece ni persiste un límite propio.
- La validación de capacidad de la función consulta el accessor global al guardar.

## Integración y archivos

Rama y worktree propios desde `origin/feat/ticketera-popular-mvp` (6.2 y 6.4 integradas). Se incorporó `origin/feat/6-7-fixed-service-charge` mediante merge local `--no-commit --no-ff`; #82 no se modifica. El PR de 6.8 deberá declarar dependencia de #82. Se conservaron las vistas y tests de 6.4 al resolver conflictos y se renumeraron migraciones de 6.7 después de 6.4 (`catalog/0008`, `checkout/0006`); el campo del evento se elimina en `catalog/0009`.

Afecta `catalog` (modelo, API, servicios, migración), `pricing`, `checkout`, `platform_config` (endpoint público), editor de evento y página de compra. El endpoint público de configuración lleva el máximo sin presentarlo como propiedad del evento. El endpoint autorizado de defaults también lo entrega al formulario de funciones.

## Verificación prevista

- `DJANGO_DEBUG=1 TICKETERA_TEST_SQLITE=1 python manage.py test --noinput`
- Suite backend completa sobre PostgreSQL y carreras de checkout/concurrencia.
- `python manage.py makemigrations --check --dry-run --noinput`
- `npm test`, `npm run typecheck`, `npm run build` en `src/web`.
- `git diff --check` y búsqueda de usos del campo retirado.

## Resultado

Implementación revisada y lista localmente. `Event.max_tickets_per_order` sale del modelo, API de evento y editor; la configuración global se consulta en cotización, validación de quote, reserva y capacidad. El máximo se publica en `/api/v1/public/config/` y en defaults autorizados para el formulario de funciones. La UI de compra muestra «máximo 6 entradas por pedido» con el seed actual, y un intento de 7 muestra el 6.

- PostgreSQL completo tras CR: 245/245 OK; incluye pruebas de concurrencia.
- Suite específica de carreras PostgreSQL: 14/14 OK; regresión de cambio de límite también pasó en la suite completa.
- Backend enfocado SQLite: 91 OK, 3 omitidas por requerir PostgreSQL.
- Web tras CR: 15/15, typecheck y build OK.
- `makemigrations --check --dry-run --noinput`, `git diff --check` y `git diff --cached --check`: OK.
- El admin requiere `collectstatic` en este worktree para su manifest; se generó localmente y la suite completa PostgreSQL pasó.

La suite inicial detectó un test de publicación con fecha fija que ya había quedado en el pasado y un helper de test que creaba `Order` con `fee_kind`/`fee_value` antiguos. Se ajustaron al contrato actual. La integración de #82 sigue sin commit porque el usuario pidió consulta antes de commit o push.

## Code Review

### 2026-12-01

CR formal sobre el diff staged de 6.8 + integración local de #82: 7 correcciones, 8 observaciones rechazadas por contrato explícito, alcance de #82 o impacto bajo. El lente de casos límite devolvió vacío; los otros tres entregaron hallazgos.

- [x] [Review][Patch] Editar una función con capacidad intacta queda bloqueado si sube el máximo global (`catalog/performances.py`).
- [x] [Review][Patch] El editor de una función muestra mínimo 1 mientras el backend usa el máximo global (`performances/[performanceId]/page.tsx`).
- [x] [Review][Patch] Un valor inválido durante una cotización pendiente deja el indicador de carga encendido (`quote-form.tsx`).
- [x] [Review][Patch] La prueba de publicación vence el 10 de diciembre por usar el reloj real (`catalog/test_publication.py`).
- [x] [Review][Patch] Falta el lock específico de 6.8 en coordinación (`coordinacion.md`).
- [x] [Review][Patch] La prueba de capacidad no demuestra que lee un valor global distinto del seed 6 (`catalog/test_performances.py`).
- [x] [Review][Patch] Falta verificación automatizada de la etiqueta visible en la compra (`quote-form.tsx`).

Rejected: la regla de capacidad mínima usa el máximo global por criterio explícito; refrescar la configuración mientras una página ya está abierta excede el contrato actual y el backend vuelve a validar; los detalles de invitaciones, migración histórica y reversión pertenecen a #82; la integración de #82 en el diff es intencional; `quote_changed` conserva el contrato de cotización vencida y nombra el máximo.

Las siete correcciones se aplicaron. La nueva prueba web renderiza `QuoteForm` y verifica la etiqueta y el atributo `max=6`. PostgreSQL completo 245/245, carreras 14/14, web 15/15, typecheck y build OK tras los cambios.

## Publicación

Rama `feat/6-8-global-order-limit` publicada; PR #87 abierto contra `feat/ticketera-popular-mvp`. #82 permanece abierto y es dependencia explícita antes del merge. No se fusionó el PR.

## Integración con `development` (2026-12-11)

- #82 fue mergeado por squash en `development` (`a92fa75`). Se fusionó esa base en la rama de #87, conservando los dos padres y aplicando el diff propio de 6.8 al árbol actual. No se reescribió la historia ni se modificó otra rama.
- El merge directo produjo conflictos `add/add` por el linaje anterior al squash. La resolución retiene las migraciones de 6.7 que ya están en `development` y agrega únicamente `catalog/0009_remove_event_max_tickets_per_order.py` para 6.8. Se preservaron la coordinación y el plan de 6.7 de la base.
- CR de integración: el diff contra `development` elimina el límite del evento, conecta cotización, reserva y capacidad con la configuración global, publica el máximo y lo muestra en la compra. No se encontraron bloqueantes nuevos.
- Verificación posterior al merge: backend PostgreSQL **245/245**; suite focalizada de carreras PostgreSQL **10/10**; web **15/15**, typecheck y build; `makemigrations --check --dry-run --noinput` y `git diff origin/development --check` aprobados.
- #87 queda listo para nueva revisión cruzada sobre el commit de integración; no se fusionó el PR.

## Corrección del campo de cantidad (2026-12-11)

- En revisión manual, Nico detectó que el input numérico conservaba `01` o `012` al escribir sobre `0`. React comparaba el valor del DOM y el estado numérico como equivalentes y no reemplazaba el texto visible.
- `quote-form.tsx` elimina los ceros iniciales del valor visible antes de recalcular; la validación del máximo y el flujo de cotización permanecen en el mismo handler.
- Verificación: web **15/15**, typecheck, build y `git diff --check` OK. La comprobación visual en Chrome quedó pendiente porque el navegador estaba siendo usado durante la revisión.
