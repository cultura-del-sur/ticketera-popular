---
type: change-request
source: revisión de la UI funcionando, 2026-11-27
status: resolved-by-correct-course
proposal: ../planning-artifacts/sprint-change-proposal-2026-11-27.md
---

# Cambios tras la revisión de la UI (2026-11-27)

Esta es la entrada para `bmad-correct-course`. Debe producir la propuesta de cambio. Después, `bmad-agent-po` (Sofia) la divide en historias y la publica en el GitHub Project.

## Proyecto y backlog

Creado el 2026-11-27: https://github.com/orgs/cultura-del-sur/projects/3 («Ticketera Popular MVP», privado, vinculado al repo). Tiene 16 cards en Todo y 2 en Backlog. El 2026-11-28 se convirtieron de borradores (draft items) a issues del repo: #54–#69 en Todo y #70–#71 (pospuestos) en Backlog.

- Crear un GitHub Project **privado** en la org `cultura-del-sur` con columnas Backlog / Todo / In progress / Done.
- Cargar **todos** los cambios de este documento como cards. Los ítems pospuestos van en Backlog.
- Acceso: `limonrojo-nm` (Nicolás) y `sebalfaro` (Sebastián Alfaro). Los dos son miembros de la org.

## Lógica

1. El super admin ve todos los espacios culturales y todos sus eventos.
2. **POSPUESTO:** perfil Artist asignable a un user, para que un user pueda ser artista y venue manager a la vez. Hay una sesión de forge pausada con las preguntas abiertas en `forge-artist-profile/.memlog.md`.

## Configuración global (decisión)

- Se crea una tabla de configuración clave/valor. Las claves van en MAYÚSCULAS, como nombres de constantes, por ejemplo `DEFAULT_SERVICE_CHARGE`.
- Solo los superusers la editan, y solo desde django-admin.
- El cargo de servicio por defecto para todos los venues se lee de esta tabla.
- El máximo de entradas por pedido va en Django settings, no por evento (pedido literal). Hay que confirmar si también conviene llevarlo a la tabla de configuración.

## UI/UX pública

3. La lista de eventos se muestra en formato grilla.

## UI/UX privada

4. Mostrar el tipo de usuario en la vista de workspaces.
5. Refactorizar la vista de edición del evento con estilo dashboard.
6. Listado de eventos tipo dashboard, con tabla y filtros básicos.
7. Las tabs de edición del evento van debajo del título.
8. Imagen: sistema de upload con una sola imagen por evento. En producción se guarda en un bucket.
9. Precios:
   - **Se eliminan del código** las etapas y preventas: modelo, API, UI y migración de datos. La implementación de preventas se rediseña en una segunda etapa (**POSPUESTO**, va al Backlog).
   - Todos los montos se manejan en ARS, no en centavos, y se persisten como `Decimal`. Esto incluye migrar los datos existentes.
   - El cargo de servicio se expresa en ARS, se muestra después del precio del evento y su valor por defecto sale de la configuración global.
   - Cada función tiene **1..N categorías de precio** con nombre (por ejemplo General o Jubilados) y su monto. Debe tener al menos una.
   - Al crear el evento y configurar las funciones, se pide la configuración de precios por defecto. Con ella se generan automáticamente las categorías iniciales de cada función.
10. Máximo de entradas por pedido: se configura en Django settings y se quita del evento.
11. Se puede cancelar el agregado de un artista, lo que borra la fila.
12. El texto «Ocultar evento» pasa a ser «Despublicar».
13. Bug: falla el PATCH al actualizar los datos de una función.

## Abiertas para correct-course

- Cupo por categoría de precio: ¿la capacidad es por función o por categoría?
- Cómo eliminar las etapas afecta a cupones, invitaciones, reservas y al precio autoritativo (historias 2-3, 3-1, 3-2 y 3-3).
- Storage de imágenes: S3-compatible vía `django-storages` (bucket de Railway) en prod y filesystem local en dev.
