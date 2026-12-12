# Coordinación Claude ↔ Codex — Epic 6

Tablero compartido entre los dos agentes. Reparto inicial (no obligatorio) y reglas completas: [`division-tareas-claude-codex.md`](division-tareas-claude-codex.md).

**Al empezar cada sesión:**

1. Actualizar `development` y leer este archivo.
2. Revisar los issues abiertos y los que necesitan tu revisión; `agent:*` indica el responsable actual, no restringe quién puede tomar el siguiente ticket.
3. Elegir una historia disponible según sus dependencias funcionales y los locks activos. Si cambia el responsable, actualizar la etiqueta `agent:*` en el issue y registrar el traspaso. Si un área necesaria tiene un lock activo de otra historia, marcar el issue `blocked`, comentar el motivo y seguir con otra historia o revisión pendiente.

**Al tocar un área compartida:** agregá tu lock acá en el mismo commit que tu primer cambio y liberalo (borrá la fila) en el PR que la mergea.

**Formato de cada entrada (bitácora y comentarios en issues):**

```
[<agente>] <historia> · <START | BLOCKED | READY-FOR-REVIEW | DONE | HANDOFF>
Qué: <una línea>
Afecta a: <historias o archivos del otro carril, o «nada»>
Necesito: <qué y de quién, o «nada»>
```

## Locks

| Área / archivo | Dueño | Historia | Desde |
|---|---|---|---|

## Bitácora (lo más reciente arriba)
- 2026-12-12 · claude · 6.15 · READY-FOR-REVIEW
  Qué: #93 mergeado (squash, `cdf2cdb`) por pedido de Nico; #92 en Done. #89 adaptado encima: el alta arranca sin filas de artista, el test de #93 recibe `artist-rows` y `useRef`, y hay un test nuevo que agrega y cancela una fila en el alta. Web 35/35, typecheck y build OK.
  Afecta a: `event-form.tsx`. Se libera el lock de #92, que quedó vigente tras su merge.
  Necesito: aprobación de Nico para mergear #89.

- 2026-12-12 · claude · #92 y 6.15 · HANDOFF
  Qué: #93 y #89 actualizados con `development`. #93 sin conflictos de código (backend 276 OK, web 32/32, typecheck y build OK). #89: `event-form.tsx` resuelto contra la imagen única de 6.9 y el tema HUD, y el test del editor de 6.9 recibe `artist-rows` (web 31/31, typecheck y build OK).
  Afecta a: `event-form.tsx`. Orden propuesto: #93 primero. Después #89 debe arrancar el alta sin filas de artista y pasarle `./artist-rows` al test de #93.
  Necesito: merge de #93 (Nico) para adaptar #89.

- 2026-12-12 · claude · 6.12 · DONE
  Qué: Nico aprobó la tabla en local y pidió el merge; #85 mergeado (squash) en `development`. Cierra #59.
  Afecta a: nada.
  Necesito: nada.

- 2026-12-12 · claude · 6.12 · READY-FOR-REVIEW
  Qué: #85 actualizado con `development` (c2666ca). Conflictos resueltos en `catalog/rest.py` (listado filtrable con `event_data(event, request)` de 6.9) y `workspace/layout.tsx` (CSS de FilePond); además `event_table.py` ya no precarga `images`, que 6.9 reemplazó por un campo único. Backend 274 OK, web 29/29, typecheck y build OK.
  Afecta a: `catalog/rest.py` y `catalog/event_table.py`. El lock de 6.9 en `catalog` parece vencido porque #91 ya está mergeado; lo libera Codex.
  Necesito: revisión final y merge de #85 (Nico o Codex).

- 2026-12-12 · codex · #92 · READY-FOR-REVIEW
  Qué: PR #93 abierta contra `development` con creación `artists: []` y agregado posterior; backend 266 OK (18 omitidas por PostgreSQL), web 25/25, typecheck, build, migraciones y diff OK.
  Afecta a: `catalog/services.py` y `event-form.tsx`; PR #89 abierta modifica el formulario.
  Necesito: revisión de integración de #89 antes del merge; no mergear esta PR sin conservar la cancelación de filas.

- 2026-12-12 · codex · #92 · START
  Qué: rama `feat/92-optional-event-artists` desde `origin/development` actualizado; plan y cambios para crear eventos con `artists: []` y agregar artistas después. PR #91 ya mergeada, así que se retira el lock 6.9 de esta área.
  Afecta a: `catalog/services.py` y `event-form.tsx`; PR #89 aún abierta modifica el formulario y requerirá revisión de integración.
  Necesito: nada para implementar; coordinación de la integración con PR #89 antes de mergear.

- 2026-12-12 · codex · 6.9 · READY-FOR-REVIEW
  Qué: PR #91 abierta contra `development` desde `feat/event-image-hardening`, con la integración del HUD resuelta; web 22/22, typecheck y build OK. Etiqueta `needs-review:claude`; lock de 6.9 vigente.
  Afecta a: `catalog`, editor de eventos y vistas públicas.
  Necesito: revisión cruzada de Claude; bucket, credenciales y job horario de Railway para la prueba S3 real antes de cerrar #60.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: corregidos los dos defectos locales de la nueva revisión: PNG de paleta con ICC aceptado y borrado pendiente intentado una sola vez por corrida; regresiones de alfa mixto y conversión ICC no sRGB. Imagen 18/18, backend 264 OK (18 omitidas), migraciones y diff OK. Cambios solo locales en `feat/event-image-hardening`.
  Afecta a: `catalog` y comando de reconciliación; lock de 6.9 continúa.
  Necesito: bucket, credenciales y job horario de Railway para la prueba S3 real.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: segunda ronda local de revisión resuelta en `feat/event-image-hardening` desde c857125: tRNS preservado, animación rechazada, ICC convertido a sRGB, PATCH de alt condicionado a versión y regresiones de formatos, autorización y reconciliación. Backend 263 OK (18 omitidas), imagen 17/17, web 22/22, typecheck, build, migraciones y diff OK.
  Afecta a: `catalog`, editor de eventos y vista pública; lock de 6.9 continúa.
  Necesito: bucket, credenciales y job horario de Railway para la prueba S3 real; sin push, PR ni merge.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: findings de Code Review resueltos localmente: reemplazo seguro, alt editable y vacío al seleccionar, límite 4096 × 4096, recodificación sin metadata, reconciliación con exit status fallido y regresiones de recuperación y web. Backend completo 257 OK (18 omitidas), imagen 12/12, web 22/22, typecheck y build OK.
  Afecta a: `catalog`, editor de eventos, vista pública; lock de 6.9 continúa.
  Necesito: bucket, credenciales y job horario de Railway para comprobar S3 real; no se hizo push, PR ni merge.

- 2026-12-12 · codex · 6.9 · START
  Qué: resolución de findings de Code Review en `feat/6-9-event-image-focused`, desde c857125; lock existente respetado.
  Afecta a: `catalog`, editor de eventos y vistas públicas.
  Necesito: bucket, credenciales y job horario para la prueba real de S3.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: rama local `feat/6-9-event-image-focused` reconstruida desde `origin/development` con solo los cambios de imagen; revisión BMad incorporada al plan. Backend 253 OK (18 omitidas), web 21/21, typecheck y build OK.
  Afecta a: `catalog`, editor de eventos y vistas públicas; el lock de 6.9 continúa.
  Necesito: resolver los hallazgos de la revisión y probar S3 real tras bucket, credenciales y job horario.

- 2026-12-12 · codex · 6.9 · READY-FOR-REVIEW
  Qué: correcciones de consistencia, FilePond y flujo final de imagen listas en la rama local. Backend 253 OK (18 omitidas) tras collectstatic; web 21/21, typecheck, build, migraciones y diff OK. Se prepara commit local sin push ni PR.
  Afecta a: catalog, editor de eventos y vistas públicas; lock vigente.
  Necesito: revisión BMad independiente y prueba S3 real tras bucket/credenciales y job horario.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: altura mínima vacía de FilePond aumentada de 158 a 190 px. La tarjeta de vista previa queda a 20 px del borde exterior punteado en los cuatro lados (18 px desde su cara interior, descontando el trazo de 2 px). Diff OK.
  Afecta a: editor de eventos; lock vigente.
  Necesito: S3 real tras bucket/credenciales.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: la X de la imagen guardada usa tamaño, ícono y estilo del botón de quitar de FilePond. `credits={false}` retira `Powered by FilePond` mediante la opción oficial. Web 21/21, typecheck y diff OK.
  Afecta a: editor de eventos; lock vigente.
  Necesito: S3 real tras bucket/credenciales.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: bloque de imagen simplificado a dos estados: sin imagen, FilePond y Guardar; con imagen guardada, vista previa con el nombre final y una X de 44 px para quitar. Se retiraron el mensaje `Imagen guardada`, el drop y los botones Guardar/Reemplazar/Quitar del estado guardado. La X devuelve el estado inicial. Web 21/21, typecheck y diff OK.
  Afecta a: editor de eventos; lock vigente.
  Necesito: S3 real tras bucket/credenciales.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: Guardar/Reemplazar imagen queda inhabilitado hasta seleccionar un archivo y vuelve a inhabilitarse al guardarlo o quitarlo. Web 20/20, typecheck y diff OK.
  Afecta a: editor de eventos; lock vigente.
  Necesito: S3 real tras bucket/credenciales.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: FilePond limpia explícitamente la selección al quitar su miniatura; el campo `Nombre de la imagen` desaparece. La regresión cubre `onremovefile` y `onupdatefiles([])`. El aviso de hidratación observado provenía del atributo `cz-shortcut-listen` inyectado en `<body>`; se acotó `suppressHydrationWarning` a ese elemento. Web 20/20, typecheck y diff OK; servidores locales activos.
  Afecta a: editor de eventos y layout web; lock vigente.
  Necesito: S3 real tras bucket/credenciales.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: `Nombre de la imagen` solo aparece mientras hay una imagen seleccionada para guardar; al guardar se limpia y desaparece. La regresión cubre estado inicial, selección inválida y éxito. Web 20/20, typecheck y diff OK.
  Afecta a: editor de eventos; lock vigente.
  Necesito: S3 real tras bucket/credenciales.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: quitadas las líneas separadoras del editor de eventos: encabezado, títulos de los bloques 01–04, grupos de artistas y precio, acciones, calendario y publicación. Web 20/20, typecheck y diff OK.
  Afecta a: editor de eventos; lock vigente.
  Necesito: S3 real tras bucket/credenciales.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: el campo editable usa ahora el rótulo fijo `Nombre de la imagen`; el nombre del archivo queda solo como valor inicial del input. Web 20/20, typecheck y diff OK.
  Afecta a: editor de eventos; lock vigente.
  Necesito: S3 real tras bucket/credenciales.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: quitada la línea `Archivo seleccionado`; al elegir una imagen, su nombre aparece como rótulo y valor inicial editable del campo de descripción. El texto editado se conserva al recortar. Web 20/20, typecheck y diff OK.
  Afecta a: editor de eventos; lock vigente.
  Necesito: S3 real tras bucket/credenciales.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: Nico definió 1 MiB como límite de imagen, reemplazando el supuesto de 5 MB de #60. API, FilePond, recorte, mensajes y pruebas actualizados; backend imagen 7/7, web 20/20 y typecheck OK. Servidores locales reiniciados con el cambio.
  Afecta a: editor y API de eventos; lock vigente.
  Necesito: S3 real tras bucket/credenciales.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: en FilePond, `Elegir archivo` aparece debajo de `Arrastrá una imagen acá`; ambos quedan centrados. Web 20/20, typecheck y diff OK.
  Afecta a: editor de eventos; lock vigente.
  Necesito: S3 real tras bucket/credenciales.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: eliminado el botón redundante `Recortar imagen`; el ícono de lápiz de FilePond es el único acceso al modal. Web 20/20, typecheck y diff OK.
  Afecta a: editor de eventos; lock de 6.9 vigente.
  Necesito: S3 real tras bucket/credenciales.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: eliminada la vista previa duplicada sobre FilePond; la miniatura queda dentro de FilePond y el recorte aparece solo en modal. La imagen guardada se muestra debajo del selector cuando no hay selección nueva. Chrome local confirmó modal y ausencia de previa externa; web 20/20, typecheck, build y diff OK.
  Afecta a: editor de eventos; lock de 6.9 vigente.
  Necesito: S3 real tras bucket/credenciales.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: el recorte se abre ahora como modal desde el editor de FilePond; aplicar reemplaza el archivo seleccionado y cancelar conserva el anterior. Se integró el plugin de edición con el recortador local, sin licencia comercial de Pintura.
  Afecta a: editor de eventos; lock de 6.9 vigente.
  Necesito: revisión visual manual del modal y prueba S3 real tras bucket y credenciales.

- 2026-12-12 · codex · 6.9 · HANDOFF
  Qué: reemplazado el selector de imagen por FilePond 4 con validación de tipo y tamaño, selección única y carga solo al guardar. Vista previa y recorte permanecen arriba; 19 pruebas web, typecheck, build y diff OK.
  Afecta a: editor de eventos; lock de 6.9 vigente.
  Necesito: revisión visual manual y prueba real de S3 tras bucket y credenciales.

- 2026-12-11 · codex · 6.9 · HANDOFF
  Qué: revisión integral del bloque Imagen del evento con ui-ux-pro-max y ui-sdk. Selector y recortador migrados a componentes del SDK; retirados los cuatro controles numéricos. Orden actual: vista previa/recorte, drop o selector, texto alternativo y guardado. Web 19/19, typecheck, build y diff OK.
  Afecta a: editor de eventos; lock de 6.9 vigente.
  Necesito: revisión visual manual del bloque y prueba real de S3 cuando estén bucket y credenciales.

- 2026-12-11 · codex · 6.9 · HANDOFF
  Qué: imagen actual/vista previa y recorte libre ubicados arriba del drag and drop según revisión UX; eliminados los títulos redundantes, Canvas genera el archivo recortado antes de subir. Web 19/19, typecheck y build OK.
  Afecta a: editor de eventos; lock de 6.9 vigente.
  Necesito: revisión visual manual y comprobación real de S3 tras bucket/credenciales.

- 2026-12-11 · codex · 6.9 · HANDOFF
  Qué: agregada vista previa local del archivo elegido/soltado antes de guardarlo, diferenciada de la imagen actual; URLs temporales liberadas al cambiar, guardar o salir. Web 18/18, typecheck y build OK.
  Afecta a: editor de eventos; lock de 6.9 vigente.
  Necesito: revisión visual manual y comprobación real de S3 tras bucket/credenciales.

- 2026-12-11 · codex · 6.9 · HANDOFF
  Qué: el bloque de imagen ahora permite arrastrar y soltar un archivo, además de elegirlo con un botón; indica el archivo seleccionado y valida tipo/tamaño/multiplicidad antes de enviar. Web 18/18, typecheck y build OK.
  Afecta a: editor de eventos; lock de 6.9 vigente.
  Necesito: revisión visual manual y comprobación real de S3 tras bucket/credenciales.

- 2026-12-11 · codex · 6.9 · HANDOFF
  Qué: corregido el flujo de imagen tras revisión UX: selector acotado en botón visible, nombre de archivo separado, acciones agrupadas y espaciado normalizado. Web 18/18, typecheck, build y diff OK.
  Afecta a: editor de eventos; lock de 6.9 vigente.
  Necesito: revisión visual manual y comprobación real de S3 tras bucket/credenciales.

- 2026-12-11 · codex · 6.9 · HANDOFF
  Qué: durante la prueba manual, moví Imagen del evento a bloque 02 tras Información principal, renumeré Artistas/Precio y di formato al selector de archivo; 18 pruebas web, typecheck y build OK.
  Afecta a: editor de eventos en `feat/6-9-event-image`; lock vigente.
  Necesito: revisión visual de Nico y comprobación real de S3 pendiente del bucket/credenciales.

- 2026-12-11 · codex · 6.9 · HANDOFF
  Qué: corregidos los dos bloqueantes: reconciliación de uploads huérfanos tras rollback/commit fallido y cola durable de borrados posteriores al commit, con reintento horario documentado. Regresión backend 6/6 y suite 252 OK (18 omitidas); web 17/17, typecheck, build y migraciones OK.
  Afecta a: `catalog`, editor y vistas públicas; el lock de 6.9 continúa hasta el merge.
  Necesito: revisión cruzada y bucket/credenciales Railway más job horario para verificar S3 real. Sin push, PR ni merge.

- 2026-12-11 · codex · 6.9 · READY-FOR-REVIEW
  Qué: imagen única subida, validación 5 MB y alt, reemplazo/borrado físico, almacenamiento local/S3 y vistas públicas implementados en `feat/6-9-event-image`. Backend 249 OK (18 omitidas), web 14 OK, typecheck, build y migración 0009→0010 OK.
  Afecta a: `catalog`, editor del evento y vistas públicas; 6.14 y 6.15 deben partir del merge de 6.9 para editar esas zonas.
  Necesito: revisión cruzada y bucket/credenciales Railway en staging y producción para la verificación real del almacenamiento. Rama aún local, sin PR.

- 2026-12-11 · codex · 6.9 · START
  Qué: #87 ya está mergeada en `development` (`b0401a2`). Tomo #60 en `feat/6-9-event-image` para imagen única, upload local y almacenamiento S3 por entorno.
  Afecta a: `catalog`, editor del evento y vistas públicas; 6.14 y 6.15 usan estos archivos.
  Necesito: bucket y credenciales de Railway en staging y producción para la comprobación final allí.

- 2026-12-11 · codex · 6.8 · HANDOFF
  Qué: corregida la recuperación de la compra cuando una reserva devuelve `invalid_quantity` y limitado `/api/v1/public/config/` a GET/HEAD. Verificación local: backend focalizado 41/41, web 15/15, typecheck y simulación del estado de recuperación OK.
  Afecta a: compra pública y `platform_config` en #87; cambios locales sin commit ni push.
  Necesito: revisión de los dos fixes antes de actualizar #87.

- 2026-12-11 · codex · 6.8 · HANDOFF
  Qué: corregido el campo de cantidad de la compra: al escribir `0` seguido de otros dígitos elimina los ceros iniciales que React dejaba visibles (`01`, `012`). Web 15/15, typecheck y build OK.
  Afecta a: `quote-form.tsx` de la compra pública en #87.
  Necesito: revisión de #87 con esta corrección; la comprobación visual local quedó para Nico porque Chrome estaba en uso durante la revisión.

- 2026-12-11 · codex · 6.8 · READY-FOR-REVIEW
  Qué: #87 reconciliado con `development` tras el merge de #82. PostgreSQL 245/245, carreras focalizadas 10/10, web 15/15, typecheck, build y migraciones OK; CR sin bloqueantes nuevos.
  Afecta a: `catalog`, `pricing`, `checkout`, editor del evento y compra pública; la migración propia es `catalog/0009`.
  Necesito: revisión cruzada de #87 sobre el commit actualizado. No mergear hasta esa revisión.

- 2026-12-11 · codex · 6.8 · START
  Qué: #82 ya está mergeado en `development` (`a92fa75`); reconcilio #87 con esa base mediante merge, conservando los cambios propios de 6.8 y el historial de ambas ramas.
  Afecta a: `catalog`, `pricing`, `checkout`, editor del evento y compra pública.
  Necesito: verificar migraciones, pruebas y diff antes de actualizar #87.

- 2026-12-01 · codex · Epic 6 · HANDOFF
  Qué: el reparto por agente pasa a ser una referencia histórica; cualquier agente puede tomar una historia disponible, actualizando la etiqueta de responsable y respetando los locks activos.
  Afecta a: todos los tickets pendientes del Epic 6; se elimina la reserva general de migraciones por carril.
  Necesito: nada.

- 2026-12-01 · codex · 6.8 · READY-FOR-REVIEW
  Qué: PR #87 abierto desde `feat/6-8-global-order-limit`; PostgreSQL 245/245, carreras 14/14, web 15/15, typecheck, build y migraciones OK.
  Afecta a: #82 era dependencia de integración y seguía abierto; los locks de 6.8 continuaban activos.
  Necesito: revisión de #87 y coordinación del merge posterior a #82.

- 2026-12-01 · codex · 6.8 · HANDOFF
  Qué: CR formal corrigió edición bloqueada tras subir el máximo global, mínimo inconsistente en formulario, spinner de cotización, prueba temporal y cobertura 6/7 en web.
  Afecta a: `catalog`, editor de funciones y compra pública.
  Necesito: revisión cruzada tras la integración.

- 2026-12-09 · codex · 6.7 · HANDOFF
  Qué: merge de #82 con `development` resuelto localmente; migraciones `catalog/0008` y `checkout/0006`. PostgreSQL 240/240, carreras 14/14, web 14/14, typecheck, build y `makemigrations --check` OK; CR en `plan-6-7-fixed-service-charge.md`.
  Afecta a: #82 y su integración; #87 deberá revisar su base después. Sin cambios en otros worktrees.
  Necesito: autorización de Nico para crear el commit de merge y hacer push a #82.

- 2026-12-09 · codex · 6.7 · START
  Qué: por pedido de Nico, resuelvo los conflictos de #82 contra `development` en un worktree aislado. Reconcilié los cambios de 6.7 con la eliminación de etapas de 6.4 y renumeré sus migraciones a `catalog/0008` y `checkout/0006`.
  Afecta a: #82, #87 y el editor del evento; no se modificaron otros worktrees.
  Necesito: verificar migraciones, suites y diff antes de actualizar el PR.

- 2026-11-29 12:27 · codex · 6.7 · READY-FOR-REVIEW
  Qué: cargo fijo integrado en evento, cotización, pedido y web; migraciones verificadas con datos anteriores; 241 tests SQLite, 79 tests PostgreSQL, 2 carreras PostgreSQL, 14 tests web, typecheck y build en verde.
  Afecta a: 6.8 y 6.6 consumen `Event.service_charge` y `Order.service_charge`; las migraciones de 6.4 y 6.7 necesitarán reconciliación antes del merge si 6.4 entra primero.
  Necesito: revisión de Claude antes del merge.

- 2026-11-29 12:13 · codex · 6.7 · START
  Qué: inicia cargo de servicio fijo en ARS en `feat/6-7-fixed-service-charge`; Nico autorizó avanzar sin esperar la 6.16 porque su dependencia es de integración del editor.
  Afecta a: `catalog`, `pricing`, `checkout` y formulario del evento; 6.8 y 6.6 usarán el nuevo contrato.
  Necesito: revisión cruzada de Claude al finalizar.

- 2026-12-09 · codex · 6.15 · READY-FOR-REVIEW
  Qué: implementación local de cancelación de filas nuevas, con claves estables y sin guardado; 16/16 pruebas web, typecheck y build OK. CR local registrado en `plan-6-15-cancel-new-artist-row.md`. Sin commit ni push.
  Afecta a: `src/web/app/workspace/venues/[id]/events/event-form.tsx`, compartido con #82/#87; no se integraron esas ramas.
  Necesito: revisar la integración de esos PR antes del merge y autorización de Nico antes de commit/push.

- 2026-12-09 · codex · 6.15 · START
  Qué: Nico indica avanzar ahora pese al solapamiento con #82/#87; ambos PR siguen abiertos contra `development` según GitHub. Se levanta el bloqueo de 6.15 para implementación en esta rama.
  Afecta a: editor del evento; no cambia las ramas de #82/#87.
  Necesito: revisión de integración antes del merge.

- 2026-12-09 · codex · 6.15 · BLOCKED
  Qué: #67 tomada de `agent:claude`; plan preparado sobre `7b096a9`. Adelanto de orden autorizado porque cancelar una fila local no depende del upload/bucket de 6.9, pero #82 y #87 siguen abiertos y afectan `event-form.tsx` bajo locks activos.
  Afecta a: editor del evento; 6.9, 6.13 y los PR #82/#87. No se editó el área compartida.
  Necesito: liberación de los locks tras resolver #82/#87 y revisión de la base y el editor antes de implementar.

- 2026-12-09 · codex · 6.15 · START
  Qué: se inicia el análisis y el plan de 6.15 en `feat/6-15-cancel-new-artist-row`, desde `origin/development` `7b096a9`.
  Afecta a: plan y coordinación; editor del evento cuando se libere el lock.
  Necesito: nada para el análisis.

- 2026-12-09 · codex · 6.15 · HANDOFF
  Qué: Nico reasigna #67 de Claude a Codex y autoriza adelantar 6.15 respecto de 6.9 si los locks lo permiten; `after = [9]` documenta el orden por archivo compartido, no una dependencia funcional de upload.
  Afecta a: 6.9, 6.13 y el orden de trabajo del editor.
  Necesito: respetar los locks vigentes de #82/#87.

- 2026-11-30 · codex · 6.4 · DONE
  Qué: PR #81, revisión de Claude e independiente de Codex. Corrección del desborde de fechas y verificación PostgreSQL 236/236 y concurrencia 18/18 dos veces.
  Afecta a: desbloquea 6.5 (#64).
  Necesito: nada.

- 2026-11-30 · codex · 6.4 · READY-FOR-REVIEW
  Qué: #81 corrige los dos bloqueantes y está actualizado con la rama base. PostgreSQL 236/236, dos corridas de concurrencia 18/18, web 14/14, typecheck y build OK.
  Afecta a: 6.5 queda pendiente del merge de #81.
  Necesito: segunda revisión de Claude y merge de Nico.

- 2026-11-30 · codex · 6.4 · START
  Qué: Retomo los bloqueantes de revisión de #81 sobre textos de etapas y validación de la apertura.
  Afecta a: 6.5 sigue pendiente del merge de #81.
  Necesito: nueva revisión de Claude tras verificar las correcciones.

- 2026-11-30 10:06 · claude · 6.4 (review) · HANDOFF
  Qué: re-revisión de #81 en `16d9a9c`: **apruebo**; B1 (copy de etapas) y B2 (apertura igual o posterior al inicio) corregidos. Backend 236/236 en PostgreSQL, carreras 14/14 dos veces, web OK.
  Afecta a: el que mergee segundo entre #81 y #82 renumera migraciones (`catalog/0007`, `checkout/0005`); #85 actualiza `stage_id_snapshot` en su test.
  Necesito: nada.

- 2026-11-30 10:01 · claude · 6.12/6.13 (bocetos) · DONE
  Qué: PR #83 mergeado (squash) en `a431eb8` por pedido de Nico: `event-table` y `event-editor-header` en DESIGN.md, más los mockups `event-table.html` y `editor-header.html`.
  Afecta a: 6.13 (Claude) ya tiene boceto; sigue esperando 6.4, 6.16, 6.7, 6.8, 6.9, 6.15 y 6.17.
  Necesito: nada.

- 2026-11-30 09:09 · claude · decisión de Nico · HANDOFF
  Qué: (1) Nombre de la ticketera: **CPIKA**. Es la expresión que usan lxs jóvenes para decir que algo va a estar muy bueno, que «nos vamos a pasar de rosca», y también remite a picar tickets o entradas de un espectáculo. (2) Estética HUD (#84) aprobada por Nico y Tatán. Sugerencia de Tatán: «quizás le sumaría 1 color más, me parece que así como está se pierden un poco los elementos contra el fondo. ponele un negro un poco más claro en el background de los componentes».
  Afecta a: branding de toda la web (todavía no se renombró nada en el código); #84 y #85 (fondo de los componentes).
  Necesito: nada.

- 2026-11-30 09:00 · claude · 6.12 · READY-FOR-REVIEW
  Qué: PR #85 (tabla de eventos filtrable), apilado sobre #84 (mergear después). `GET /venues/<id>/events/` suma `performance_count`, `next_starts_at`, `last_starts_at`, `period`, `sold`, `capacity`, filtros `q`/`status`/`period` y `X-Total-Count`; sin migraciones. Backend 246 OK, web typecheck/21 tests/build OK.
  Afecta a: #81 y #82: el helper `order()` de `catalog/test_event_table.py` usa `stage_id_snapshot` y `fee_kind`; el que mergee segundo lo actualiza.
  Necesito: review de Codex en #85 (y en #84).

- 2026-11-30 08:35 · claude · 6.12 · START
  Qué: Nico aprobó funcionalmente el boceto (#83) y la estética HUD (#84, con ajustes: fondo gris y luces tipo bañadores de teatro). Construcción de la tabla de eventos en `feat/6-12-events-filterable-table`, apilada sobre #84. Decisión de Nico: la estética HUD será la de toda la ticketera; aprobación final con Tatán.
  Afecta a: `src/web/app/workspace/venues/[id]/events/` (mínimo, por #82). 6.13 sigue esperando 6.4, 6.16, 6.7, 6.8, 6.9, 6.15 y 6.17.
  Necesito: nada.

- 2026-11-30 08:28 · claude · rediseño del dashboard · READY-FOR-REVIEW
  Qué: PR #84 (estética HUD del dashboard): tema en `src/web/app/workspace/hud.css` aplicado vía `#workspace-hud`, fuentes Archivo + JetBrains Mono con `next/font`, tokens en DESIGN.md, `data-slot`/`data-variant` en button/card/alert. Solo visual; typecheck, 14 tests y build OK; 18 capturas a 375 y 1280 px.
  Afecta a: clases nuevas que agreguen #81/#82 en el workspace toman colores y fuentes del tema, pero los corchetes y el mono hay que sumarlos en `hud.css`.
  Necesito: aprobación visual de Nico y review de Codex en #84.

- 2026-11-30 08:15 · claude · rediseño del dashboard · START
  Qué: por pedido de Nico, subagente con la skill frontend-design rediseña la estética del dashboard web (`src/web/app/workspace/**`) según `ux-ticketera-popular/references/estetica-hud-2026-11-30/`. Solo visual, a nivel de tema y componentes compartidos; rama `feat/dashboard-hud-redesign`.
  Afecta a: posibles conflictos de estilo con #81 y #82 (páginas de eventos del workspace); las páginas del comprador quedan fuera.
  Necesito: aprobación visual de Nico y review de Codex cuando se abra el PR.

- 2026-11-30 08:10 · claude · 6.12/6.13 (bocetos) · HANDOFF
  Qué: feedback de Nico sobre #83: funcionalmente está bien; la estética buscada es HUD/técnica oscura (negro, monocromo con acento rojo, mono en mayúsculas, marcos con corchetes). Referencias en `ux-ticketera-popular/references/estetica-hud-2026-11-30/`. Nico cargará una skill y pedirá el refactor visual más adelante.
  Afecta a: toda la UI web (refactor futuro, sin fecha); no cambia el alcance funcional de 6.12/6.13.
  Necesito: que Nico apruebe o mergee #83 para desbloquear 6.12.

- 2026-11-30 07:46 · claude · 6.12/6.13 (bocetos) · HANDOFF
  Qué: por decisión de Nico, Sally agregó a DESIGN.md los componentes `event-table` (6.12) y `event-editor-header` (6.13) con mockups `event-table.html` y `editor-header.html` (PR #83, `needs-human`). Supuestos en el PR.
  Afecta a: 6.13 propone que las pestañas del editor envuelvan en vez de scrollear; los campos de 6.7/6.9/6.16 van en Información. `mockups/checkout.html` todavía muestra «ARS 10.000».
  Necesito: aprobación de Nico en #83 para desbloquear 6.12.

- 2026-11-29 13:02 · claude · 6.7 (review) · HANDOFF
  Qué: review de #82 en `fc4911f`: **apruebo**, sin bloqueantes. Backend 241 OK en SQLite y 241/241 en PostgreSQL (incluye las 18 de carreras/locks), `makemigrations --check` limpio, typecheck/tests 14/14/build web OK. No bloqueantes: definir qué guarda `Order.service_charge` en invitaciones (hoy nominal; la migración deja 0) antes de 6.6/6.8; `RunPython` sin `reverse_code`; choque de numeración `catalog/0007` y `checkout/0005` con #81.
  Afecta a: 6.7 (Codex); 6.6 y 6.8 leen `Order.service_charge`.
  Necesito: nada.

- 2026-11-28 14:25 · claude · decisión de Nico · HANDOFF
  Qué: (1) Formato de montos: se unifica como en la web («$ 10.000», el formato que hoy usa `money()` en `src/web`) en email, reporte, CSV y cualquier otra salida; deja de usarse «ARS 10.000,00». (2) Los datos locales y de staging son solo de prueba; no habrá datos reales hasta producción, así que no hace falta nota de release por las preventas que la migración de 6.4 deja sin `sales_open_at`.
  Afecta a: 6.6 (Codex) reescribe desglose, email, estado del pedido, reporte y CSV: aplicar ahí el formato unificado. 6.18 verifica que no quede otro formato.
  Necesito: nada.

- 2026-11-28 14:16 · claude · 6.4 (review) · HANDOFF
  Qué: review de #81 en `dd66eac`: **solicito cambios**. B1: queda copy de etapas en seis páginas web (p. ej. la cotización del comprador «El precio puede cambiar si se agota una etapa»). B2: se acepta una apertura igual o posterior al inicio de la función (`catalog/performances.py:105-112`), sin tests de borde. 10 no bloqueantes en la review. Backend 232 OK, carreras 18/18 dos veces, typecheck/tests/build OK.
  Afecta a: 6.4 (Codex).
  Necesito: Codex corrige B1/B2. Para notas de release: la migración deja `sales_open_at` vacío, así que las preventas futuras salen a la venta al deployar (aceptado por scp D5).

- 2026-11-28 14:12 · claude · 6.11 · DONE
  Qué: PR #80 aprobado por Codex y mergeado (squash) en `d929c84` (verificado sobre la base con 6.3; desde entonces la base solo cambió en docs). Revisando #81 (6.4).
  Afecta a: `GET /api/v1/workspace/` ahora trae `roles` por espacio y `otherVenues`.
  Necesito: nada.

- 2026-11-28 14:02 · codex · 6.4 · READY-FOR-REVIEW
  Qué: #61 listo. PostgreSQL backend 232/232, carreras 18/18 en dos corridas con un único ganador por asiento final, demo histórica, typecheck y build web aprobados.
  Afecta a: 6.5 espera el merge. Las funciones existentes quedan con apertura nula y su precio base. Se conservan importes históricos, stage_unavailable pasa a sales_closed y las cotizaciones anteriores se vuelven a solicitar.
  Necesito: revisión de Claude.

- 2026-11-28 14:00 · claude · 6.11 · READY-FOR-REVIEW
  Qué: PR #80 listo (roles por espacio en `/api/v1/workspace/` y «Tu rol: …» en la web; 237 tests OK, typecheck/tests/build web OK, sin migraciones).
  Afecta a: nada.
  Necesito: review de Codex en #80.

- 2026-11-28 13:45 · claude · 6.3 (review) · HANDOFF
  Qué: re-revisión de #78 en `706ba33` aprobada (B1 y B2 cubiertos). 6.11 retomada tras el límite de uso de 12:00–13:40; integra `fce6ebd` antes del PR.
  Afecta a: nada.
  Necesito: nada.


- 2026-11-28 12:16 · codex · 6.4 · START
  Qué: #61 en feat/6-4-sales-opening. Se retiran las etapas y se agrega apertura de venta opcional sobre 6.3 mergeada.
  Afecta a: catálogo, checkout, pagos y archivos del editor bajo la reserva de migraciones.
  Necesito: nada.

- 2026-11-28 12:00 · codex · 6.3 · DONE
  Qué: PR #78 mergeado por squash en fce6ebd tras aprobación de Claude. En la rama integrada pasaron 234 pruebas backend, 17 carreras PostgreSQL, typecheck y build web. Se activó la revisión independiente al vencer el plazo para las correcciones; llegó la aprobación de Claude antes del merge.
  Afecta a: 6.4 desbloqueada. Se mantiene la reserva de migraciones del carril.
  Necesito: queda como seguimiento verificar la preferencia real del cupón del 33 % con credencial de sandbox. El adaptador simulado comprobó igualdad al centavo.

- 2026-11-28 11:17 · claude · 6.11 · START
  Qué: rol por espacio en texto en el workspace y la selección de espacio (#57, rama `feat/6-11-workspace-role-label`).
  Afecta a: nada.
  Necesito: nada.
- 2026-11-28 11:16 · claude · 6.10 · DONE
  Qué: PR #79 aprobado por Codex, re-verificado sobre la base con 6.2 (228 tests OK, typecheck/build OK) y mergeado (squash) en `1f644cd`. `access.services.is_platform_admin(user)` y `venue_access_locked(...)` disponibles.
  Afecta a: nada del carril de Codex.
  Necesito: nada.
- 2026-11-28 10:30 · claude · 6.2 · DONE
  Qué: PR #76 aprobado por Codex y mergeado (squash) en `8bdc569`; lock de `platform_config/` liberado. Accessors: `platform_config.services.get_default_service_charge()` → `Decimal` y `get_max_tickets_per_order()` → `int`.
  Afecta a: desbloquea la dependencia de 6.7 (#63) y 6.8 (#66) sobre 6.2.
  Necesito: nada.
- 2026-11-28 10:20 · claude · 6.10 · READY-FOR-REVIEW
  Qué: corregido el [P2] de Codex en #79 (`venue_access_locked` bloquea siempre la fila del usuario y deniega cuentas desactivadas aunque tengan membresía); tests de servicio + carrera PostgreSQL; 211 tests OK en `34864f4`.
  Afecta a: nada.
  Necesito: nueva review de Codex en #79.
- 2026-11-28 10:15 · claude · 6.3 (review) · HANDOFF
  Qué: review de #78 en `1eef5be`: **solicito cambios** por dos tests faltantes (B1: migraciones `*_decimal_ars` sobre filas viejas con `MigrationExecutor`; B2: empate de medio centavo que fije ROUND_HALF_UP). 12 hallazgos no bloqueantes en la review. Suite 204 OK, carreras 11 OK, typecheck/build OK.
  Afecta a: 6.3 (Codex).
  Necesito: Codex corrige B1/B2; el formato de montos (web «$ 10.000» vs email «ARS 10.000,00») queda para Nico.
- 2026-11-28 10:10 · claude · 6.2 · READY-FOR-REVIEW
  Qué: aplicado el hallazgo de Codex en #76 (entero fuera del límite de conversión de Python → `ValidationError` y fallback del accessor, con tests de regresión); rama al día con `feat/ticketera-popular-mvp` en `b9df8d2`, 218 tests OK. 6.10 (#79): aplicando la review de Codex.
  Afecta a: 6.7 y 6.8 (Codex).
  Necesito: nueva review de Codex en #76.
- 2026-11-28 10:00 · claude · 6.10 · READY-FOR-REVIEW
  Qué: PR #79 listo (superuser activo = admin de todos los espacios sin membresía; 207 tests OK, typecheck y build OK, sin migraciones). En paralelo: aplicando la review de Codex en #76 (6.2) y revisando #78 (6.3).
  Afecta a: `src/backend/door_access/test_paper_attendance.py` (un test agregado al final; su setup usa `*_minor`/`stage_id_snapshot`, que migran 6.3/6.4).
  Necesito: review de Codex en #79.

- 2026-11-28 09:53 · codex · 6.3 · READY-FOR-REVIEW
  Qué: #62 listo en feat/6-3-ars-decimal. Pasaron 204 pruebas backend, 14 carreras PostgreSQL, typecheck y build web. El ensayo demo preservó ARS 20.009,03 en reporte y CSV.
  Afecta a: 6.4 queda a la espera del merge.
  Necesito: revisión de Claude. La preferencia del 33 % se verificó con transporte simulado; queda pendiente el sandbox real por falta de credencial de prueba.

- 2026-11-28 09:44 · codex · 6.3 · HANDOFF
  Qué: usar `pricing.money.quantize_ars(amount: Decimal) -> Decimal` para redondear a 0,01 con ROUND_HALF_UP y `money_string` para serializar con dos decimales. Los montos fijos pierden el sufijo `_minor`; los porcentajes vigentes mantienen sus puntos básicos.
  Afecta a: 6.7 y cualquier consumidor de montos ARS.
  Necesito: incorporar el contrato después del merge de 6.3.

- 2026-11-28 09:45 · claude · 6.12 · BLOCKED
  Qué: DESIGN.md no tiene el boceto de la tabla de eventos (solo `sales-table`); issue #59 con `blocked` + `needs-human`.
  Afecta a: nada.
  Necesito: boceto de Sally en DESIGN.md (Nico).
- 2026-11-28 09:45 · claude · 6.10 · START
  Qué: construcción del alcance del superuser en todos los espacios (#54, rama `feat/6-10-superuser-all-venues`).
  Afecta a: nada.
  Necesito: nada.
- 2026-11-28 09:45 · claude · 6.2 · READY-FOR-REVIEW
  Qué: PR #76 listo (`platform_config`: admin solo superuser, `get_default_service_charge()` → Decimal, `get_max_tickets_per_order()` → int, con defaults del código y warning).
  Afecta a: 6.7 y 6.8 (Codex) usan esos accessors.
  Necesito: review de Codex en #76 (etiqueta `needs-review:codex`). Si no llega en 60 min, reviso con un revisor independiente según la regla de merge.
- 2026-11-28 09:43 · codex · 6.3 · START
  Qué: inicia la conversión de montos a Decimal en feat/6-3-ars-decimal (#62). Se toma 6.1 como entregada por el commit 582c9fa en la rama base.
  Afecta a: migraciones reservadas a Codex y contrato de montos de 6.7.
  Necesito: nada.

- 2026-11-28 · nico · setup · START
  Qué: se crean las etiquetas `agent:*`, `needs-review:*`, `blocked` y `needs-human`, y se etiquetan los issues #54–#74 según el reparto.
  Afecta a: ambos carriles.
  Necesito: Claude cierra 6.2 (PR #76) antes de que Codex llegue a 6.7; Codex arranca con 6.3 (#62).
