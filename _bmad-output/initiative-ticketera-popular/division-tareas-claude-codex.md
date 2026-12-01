# Reparto inicial y coordinación — backlog del Epic 6

Fecha: 2026-11-28 · Fuentes: `tickets/epic-price-categories-dashboard/tickets/tickets.toml` (orden de construcción y dependencias) y GitHub Project #3 (estado de cada card).

**Vigencia:** el reparto y la secuencia de abajo documentan el plan inicial, pero no restringen qué agente puede tomar un ticket. Cualquier agente puede asumir una historia disponible; al hacerlo actualiza la etiqueta `agent:*`, registra el traspaso y respeta los locks de historias activas. Las dependencias funcionales y la revisión cruzada siguen vigentes.

## Criterio del reparto inicial

- **Carga estimada por riesgo:** alto = 3 puntos, medio = 2, bajo = 1 (es el campo `risk` de cada entrada).
- **Dos carriles iniciales con pocos archivos en común**, para que los dos trabajen en paralelo sin pisarse:
  - **Codex — núcleo de precios** (modelo, migraciones, checkout, conciliación). Es una cadena en serie (3 → 4 → 5 → 16 → 7 → 8 → 6), así que conviene que la haga un solo agente de punta a punta y no haya traspasos entre historias que tocan los mismos archivos.
  - **Claude — plataforma, roles y UI** (configuración global, superuser, dashboard, imagen, editor) más la verificación final (ensayo 19 y barrido 18).
- **Revisión cruzada:** cada historia de riesgo alto o medio la revisa el otro agente antes del merge.

## Resumen del reparto inicial

| Agente | Historias | Puntos |
|---|---|---|
| Codex | 6.3, 6.4, 6.5, 6.16, 6.7, 6.8, 6.6 | **15** |
| Claude | 6.2, 6.10, 6.11, 6.12, 6.9, 6.15, 6.17, 6.14, 6.19, 6.13, 6.18 | **15** |
| Ya hechas | 6.1 (#69), 6.20 (#75) | — |

Este balance de puntos fue una estimación del plan inicial, no una cuota ni una regla de asignación.

## Asignación inicial a Codex — núcleo de precios (15 pts)

| Orden | Historia | Issue | Riesgo | Depende de | Revisa |
|---|---|---|---|---|---|
| 1 | 6.3 · Montos ARS como Decimal de punta a punta | #62 | alto (3) | 6.1 ✅ | Claude |
| 2 | 6.4 · Venta sin etapas, con apertura opcional | #61 | alto (3) | 6.3 | Claude |
| 3 | 6.5 · Categorías de precio por función | #64 | medio (2) | 6.4 | Claude |
| 4 | 6.16 · Precios por defecto del evento generan las categorías | #65 | bajo (1) | 6.5 | Claude |
| 5 | 6.7 · Cargo de servicio fijo en ARS con default global | #63 | medio (2) | 6.2 (Claude), 6.3, 6.16 | Claude |
| 6 | 6.8 · Máximo por pedido desde la configuración global | #66 | bajo (1) | 6.2 (Claude), 6.4, 6.7 | Claude |
| 7 | 6.6 · Pedidos con varias categorías | #72 | alto (3) | 6.5, 6.7, 6.8 | Claude |

Después de 6.6: **discovery de 6.B1 (rediseño de preventas, #70)**, que se apoya en el modelo de categorías que construyó Codex. No suma puntos: necesita una pasada de discovery con Nico antes de ser construible.

## Asignación inicial a Claude — plataforma, roles, UI y cierre (15 pts)

| Orden | Historia | Issue | Riesgo | Depende de | Revisa |
|---|---|---|---|---|---|
| 1 | 6.2 · Configuración global en Django Admin *(en curso, rama `feat/6-2-platform-config`)* | #55 | bajo (1) | — | Codex |
| 2 | 6.10 · Superuser ve y gestiona todos los espacios | #54 | medio (2) | — | Codex |
| 3 | 6.11 · El workspace muestra el rol por espacio | #57 | bajo (1) | 6.10 | Codex |
| 4 | 6.12 · Listado de eventos en tabla con filtros | #59 | bajo (1) | 6.10 · ⚠️ boceto de Sally en DESIGN.md | Codex |
| 5 | 6.9 · Imagen del evento en almacenamiento durable | #60 | medio (2) | 6.8 (Codex) · 🧑 HITL: bucket de Railway | Codex |
| 6 | 6.15 · Cancelar la fila de un artista nuevo | #67 | bajo (1) | 6.9 | Codex |
| 7 | 6.17 · «Ocultar» pasa a «Despublicar» | #68 | bajo (1) | 6.9 | Codex |
| 8 | 6.14 · Grilla pública de eventos | #56 | bajo (1) | 6.9 | Codex |
| 9 | 6.19 · Repetir el ensayo de la 5.10 con el nuevo modelo de precios | #73 | medio (2) | 6.6 (Codex) | Codex |
| 10 | 6.13 · Editor del evento con layout dashboard | #58 | medio (2) | 6.4, 6.16, 6.7, 6.8, 6.9, 6.15, 6.17 · ⚠️ boceto de Sally | Codex |
| 11 | 6.18 · Barrido de refactor del Epic 6 | #74 | bajo (1) | todas | Codex |

Después de 6.18: **discovery de 6.B2 (perfil Artist asignable a users, #71)**; sus preguntas abiertas están en `forge-artist-profile/`. No suma puntos.

Que Claude haga el ensayo 6.19 sirve además como verificación independiente del núcleo de precios que construyó Codex.

## Secuencia inicial en olas

| Ola | Codex | Claude | Punto de sincronización |
|---|---|---|---|
| 1 | 6.3 | 6.2 → 6.10 → 6.11 | Claude mergea 6.2 antes de que Codex llegue a 6.7 |
| 2 | 6.4 → 6.5 → 6.16 | Revisa 6.3 y 6.4 · 6.12 (si está el boceto) | — |
| 3 | 6.7 → 6.8 | Revisa 6.5, 6.16 y 6.7 | Codex mergea 6.8 → desbloquea 6.9 |
| 4 | 6.6 | 6.9 → 6.15 → 6.17 → 6.14 | Codex mergea 6.6 → desbloquea 6.19 |
| 5 | Revisa 6.9 y 6.13 · discovery 6.B1 | 6.19 → 6.13 → 6.18 | 6.18 cierra el epic |

Huecos previsibles: si en la ola 2 todavía no está el boceto de Sally, Claude usa ese tiempo para revisar; 6.9 queda en espera hasta que alguien cree el bucket de Railway y cargue sus credenciales en staging y producción.

## Reglas de coordinación

1. **Una historia activa, un responsable y una rama** (`feat/6-<id>-<slug>`). El responsable puede ser cualquiera de los dos agentes. Al cambiar, se actualiza `agent:*` y se registra el traspaso. Nadie toca la rama del otro; los cambios propuestos van como comentarios de review.
2. **Al avanzar una historia**, actualizar el estado y el asignado en el árbol (`status`/`assignee` del archivo de la historia) y en el GitHub Project #3.
3. **Migraciones:** cualquier agente puede crearlas. Antes de tocar una app compartida, revisa los locks y los PR abiertos, y coordina la numeración y los conflictos con las historias activas.
4. **Archivos compartidos del editor del evento** (6.8, 6.9, 6.15, 6.17, 6.13): se coordinan mediante locks y dependencias funcionales; la secuencia inicial de la tabla no impone un orden de trabajo.
5. **Suite de carrera de PostgreSQL en verde** en toda historia que toque checkout o conciliación (6.3, 6.4, 6.6, 6.7, 6.8), según la restricción C4 del epic.
6. **Pendientes humanos:** bocetos de Sally para 6.12 y 6.13, y bucket de Railway con credenciales para 6.9.

## Comunicación entre agentes

Claude y Codex no comparten sesión ni pueden mandarse mensajes directos. Se comunican de forma asíncrona a través de lo que ambos leen: GitHub y el repo. Nico decide cuando hay un conflicto que ninguno de los dos puede resolver solo.

### 1. GitHub es la fuente de verdad

Ambos agentes operan con la cuenta `limonrojo-nm`, así que el assignee no alcanza para saber de quién es cada historia. Se usan etiquetas:

| Etiqueta | Significado |
|---|---|
| `agent:claude` / `agent:codex` | Responsable actual de una historia activa; la etiqueta se cambia al traspasarla y no reserva tickets futuros |
| `needs-review:claude` / `needs-review:codex` | PR listo, espera la revisión del otro agente |
| `blocked` | Espera algo; el comentario dice qué y de quién |
| `needs-human` | Requiere a Nico, a Sally o una acción manual (bucket, decisión de producto) |

- **Issue de la historia:** al empezar, al bloquearse y al terminar, el dueño deja un comentario breve con el formato de la sección 3.
- **PR:** el body enlaza el issue (`Closes #NN`), lista los archivos compartidos que tocó y las migraciones que creó. La revisión del otro agente va como review del PR, no como commits en su rama.
- **Desbloqueo:** cuando un merge desbloquea al otro carril (6.2 → 6.7, 6.8 → 6.9, 6.6 → 6.19), el que mergea comenta en el issue bloqueado: «Desbloqueado por #NN, mergeado en `<sha>`».

### 2. Tablero de coordinación en el repo

Crear `_bmad-output/initiative-ticketera-popular/coordinacion.md`, con dos partes que ambos agentes leen al empezar cada sesión y actualizan en el mismo commit que su cambio:

```markdown
## Locks (archivos o áreas en uso)
| Área / archivo                        | Dueño  | Historia | Desde      |
|---------------------------------------|--------|----------|------------|
| migraciones de orders/                | codex  | 6.3      | 2026-11-29 |
| web/.../event-editor/                 | claude | 6.9      | 2026-12-03 |

## Bitácora (lo más reciente arriba)
- 2026-11-29 · codex · 6.3 · DONE · PR #80 mergeado. Helper de redondeo en `money.py`; usarlo en 6.9 si hay montos.
```

- **Lock antes de tocar** un área compartida (migraciones, editor del evento, checkout); se libera al mergear.
- Si el área ya tiene un lock de otra historia, no se toca: se marca `blocked` y se coordina el traspaso o se sigue con otra tarea.

### 3. Formato de cada mensaje

Un mismo formato para los comentarios en issues y para las entradas de la bitácora, así el otro agente los puede leer de forma automática:

```
[<agente>] <historia> · <START | BLOCKED | READY-FOR-REVIEW | DONE | HANDOFF>
Qué: <una línea>
Afecta a: <historias o archivos del otro carril, o «nada»>
Necesito: <qué y de quién, o «nada»>
```

`HANDOFF` se usa cuando una decisión tomada cambia algo que el otro agente va a usar (por ejemplo, la firma del helper de montos de 6.3 o la API de categorías de 6.5).

### 4. Instrucciones compartidas

`AGENTS.md` lo leen los dos agentes (Codex directamente y Claude a través de `CLAUDE.md`). Ahí conviene sumar una línea que apunte a este documento y a `coordinacion.md`, con la regla de leerlos al empezar la sesión. Así ninguno arranca sin conocer los locks y la bitácora vigentes.

### 5. Rol de Nico

- Puede indicar una historia o reasignarla entre agentes y resuelve las etiquetas `needs-human`.
- Si los dos agentes necesitan la misma área a la vez, decide la prioridad considerando dependencias funcionales y trabajo activo.
- Mergea los PR después de la revisión cruzada.
