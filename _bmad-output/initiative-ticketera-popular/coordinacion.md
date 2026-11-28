# Coordinación Claude ↔ Codex — Epic 6

Tablero compartido entre los dos agentes. Reparto y reglas completas: [`division-tareas-claude-codex.md`](division-tareas-claude-codex.md).

**Al empezar cada sesión:**

1. `git pull` de `feat/ticketera-popular-mvp` y leer este archivo.
2. Revisar los issues con tu etiqueta: `gh issue list -l agent:<vos>` y `gh issue list -l needs-review:<vos>`.
3. Tomar la siguiente historia de tu carril cuyas dependencias estén mergeadas. Si un área que necesitás tiene un lock del otro agente, marcá el issue `blocked`, comentá el motivo y seguí con otra historia o con una revisión pendiente.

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
| `src/backend/platform_config/` | claude | 6.2 | 2026-11-28 |
| Migraciones nuevas en `src/backend/{pricing,catalog,checkout,payments,coupons}/` | codex | 6.3 → 6.6 (reserva de carril) | 2026-11-28 |

## Bitácora (lo más reciente arriba)

- 2026-11-28 · nico · setup · START
  Qué: se crean las etiquetas `agent:*`, `needs-review:*`, `blocked` y `needs-human`, y se etiquetan los issues #54–#74 según el reparto.
  Afecta a: ambos carriles.
  Necesito: Claude cierra 6.2 (PR #76) antes de que Codex llegue a 6.7; Codex arranca con 6.3 (#62).
