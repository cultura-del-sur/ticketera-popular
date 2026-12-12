# 6.15 — Cancelar una fila nueva de artista

## Meta y alcance

Agregar en el formulario del evento un control accesible que quite una fila de artista recién agregada, sin guardar. Conservar los artistas persistidos y el texto ingresado en las demás filas. El alcance es web; no requiere backend ni migraciones.

## Criterios de aceptación

- **AC1:** Dado un evento con artistas persistidos, cuando agrego una fila y la cancelo, entonces se quita solo esa fila y, al recargar, los artistas persistidos siguen iguales.
- **AC2:** Dadas varias filas nuevas, cuando cancelo una intermedia, entonces las otras filas y sus valores escritos permanecen.
- **AC3:** Dado el editor de eventos, entonces el control de cancelar está disponible para teclado y lectores de pantalla solo en las filas nuevas. No hay control de cancelar en las filas persistidas.
- **AC4:** Cancelar una fila no llama a `saveEvent`, no envía el formulario y no altera los demás campos del evento.

## Diseño propuesto

- Archivos afectados: `src/web/app/workspace/venues/[id]/events/event-form.tsx`, `artist-rows.ts` y `src/web/tests/artist-rows.test.mjs`.
- Mantener un identificador estable por fila nueva y marcarla como local. Las filas de `initial.artists` son persistidas; la fila inicial del formulario de creación también es local. El control `type="button"` borra por identificador para no afectar otras filas, incluso después de cancelar una intermedia.
- Preservar los valores de todas las filas restantes. Evitar un índice como `key` de React para no trasladar estado de un input a otro al borrar.
- Pruebas web: cubrir la transición de filas locales y la reconstrucción desde artistas persistidos, con una fila nueva y varias filas nuevas. Ejecutar `npm test`, `npm run typecheck` y `npm run build` desde `src/web`.

## Orden y coordinación

`tickets.toml` mantiene `after = [9]` porque 6.15 comparte el editor con 6.9; cancelar una fila local no depende del upload ni del bucket. Nico autorizó adelantarla cuando los locks permitan editar. La base de esta rama es `origin/development` en `7b096a9` (#88), verificada el 2026-12-09. #60 sigue en Todo.

**Coordinación:** #82 y #87 siguen abiertos y modifican `event-form.tsx`. Nico autorizó expresamente avanzar con 6.15 el 2026-12-09 tras conocer ese estado. Se registró la excepción en #67 y `coordinacion.md`. No se integraron esas ramas. Antes del merge de 6.15, revisar sus cambios y resolver cualquier conflicto del editor.

## Verificación y revisión

Se agregó `artist-rows.ts` para mantener identidad estable y distinguir filas persistidas de filas nuevas. `event-form.tsx` usa esas filas, muestra «Cancelar esta fila» solo en las nuevas y construye el payload desde las filas restantes. El botón es de tipo `button`; la cancelación no llama a `saveEvent`.

### Línea de base, 2026-12-09

- `npm test`: 14/14 pruebas web actuales aprobadas. No cubren AC1–AC4.
- `npm run typecheck`: aprobado.
- `npm run build`: aprobado.
- CR del cambio disponible (solo plan y coordinación): los registros de HANDOFF, START y BLOCKED coinciden con #67 y los locks de #82/#87; no se detectaron defectos en esos documentos. `git diff --check` aprobado.
- La verificación de guardado/recarga, la revisión de código y la aprobación de AC1–AC4 siguen pendientes porque el formulario no se editó.

### Implementación y CR, 2026-12-09

- Prueba roja inicial: `artist-rows.test.mjs` falló porque faltaba el módulo. Tras implementar, `npm test`: **16/16 aprobadas**; `npm run typecheck` y `npm run build`: **aprobados**; `git diff --check`: **aprobado**.
- AC1: la prueba agrega y cancela una fila, verifica que la lista de artistas coincide con los persistidos y reconstruye el estado inicial desde ellos. Esta prueba simula la recarga; no se ejecutó una recarga real en navegador contra un evento persistido.
- AC2: la prueba cancela la fila nueva intermedia y verifica los valores y las claves estables de las otras dos.
- AC3–AC4: CR del componente: control con nombre accesible y `type="button"` solo para `isNew`; el handler cambia estado local y limpia errores de artistas, sin enviar ni guardar. Las filas persistidas no ofrecen cancelación.
- Hallazgo corregido en CR: al cancelar, se limpia también el error general `artists` además de los errores por índice para evitar mensajes obsoletos.
- Riesgo de integración: #82/#87 modifican el mismo formulario. Revisar el diff combinado antes de mergear. No hubo cambios backend ni migraciones.
