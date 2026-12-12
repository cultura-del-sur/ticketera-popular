---
name: Ticketera Popular
description: Visual contract for the pilot's public, management, and admission surfaces.
status: final
colors:
  # Tema HUD del espacio de trabajo web (src/web/app/workspace/hud.css). Oscuro por defecto; claro con el selector de tema.
  workspace-dark:
    background: '#141416'
    surface: '#24242a'  # --hud-surface: tarjetas, paneles, filas, tabla, campos y barra de tabs
    foreground: '#ededed'
    text-soft: '#a8a8ae'
    line: '#4a4a52'
    input-border: '#96969c'
    accent: '#ff5544'
    accent-foreground: '#000000'
    ring: '#ff5544'
  workspace-light:
    background: '#f2f2f4'
    surface: '#ffffff'  # --hud-surface
    foreground: '#000000'
    text-soft: '#555555'
    line: '#cfcfcf'
    input-border: '#6b6b6b'
    accent: '#c8102e'
    accent-foreground: '#ffffff'
    ring: '#c8102e'
typography:
  workspace-display:
    fontFamily: 'Archivo (next/font/local), ancho 62 %'
    fontWeight: 800
    textTransform: uppercase
    lineHeight: 0.9
  workspace-body:
    fontFamily: 'Archivo (next/font/local), ancho 100 %'
    fontWeight: 400
  workspace-label:
    fontFamily: 'JetBrains Mono (next/font/local)'
    fontSize: 11px
    fontWeight: 500
    letterSpacing: 0.12em
    textTransform: uppercase
components:
  offer-card:
    base: 'shadcn/ui Card on web; native platform container in Expo'
  price-breakdown:
    base: 'shadcn/ui Separator and text hierarchy'
  status-banner:
    base: 'shadcn/ui Alert on web; native platform status panel in Expo'
  admission-result:
    base: 'native platform result panel in Expo; shadcn/ui Alert on web'
  sales-table:
    base: 'shadcn/ui Table, responsive row summary on narrow screens'
  event-table:
    base: 'shadcn/ui Table, Input and Select; responsive row summary on narrow screens'
  event-editor-header:
    base: 'heading, shadcn/ui Badge with adjacent status text, and link navigation for section tabs'
  publication-status:
    base: 'shadcn/ui Badge with adjacent status text'
  paper-list:
    base: 'print typography and ruled rows independent of screen chrome'
sources:
  - ../../planning-artifacts/prds/prd-ticketera-popular-2026-11-10/prd.md
  - ../architecture-ticketera-popular/architecture-ticketera-popular.md
created: 2026-11-11
updated: 2026-11-30
---

# Ticketera Popular — Design Spine

## Brand & Style

[ASSUMPTION] Until the collective defines a brand, the pilot inherits shadcn/ui defaults on the Next.js public and management surfaces and native platform conventions in Expo. Event imagery can express the culture of each show, while transactional controls keep a consistent appearance. This is a usable visual baseline, not a proposed logo or brand direction.

**Espacio de trabajo web (desde 2026-11-30).** El panel de gestión usa una estética HUD, según la [referencia de Nico](references/estetica-hud-2026-11-30/README.md): fondo gris muy oscuro con una retícula fina, grano estático y luces de ambiente difusas, monocromo blanco y gris, y un único acento rojo. Los paneles tienen línea fina y esquinas en corchete. Los títulos van en grotesca condensada y pesada, en mayúsculas. Las etiquetas y los datos van en monoespaciada chica y en mayúsculas. Los botones son bloques cuadrados con corchetes. Los marcadores numerados son bloques blancos con texto negro. La implementación vive en `src/web/app/workspace/hud.css` y solo se aplica dentro de `#workspace-hud`. Las páginas para compradores no cambian.

La intención es que esta estética pase a ser la apariencia general de Ticketera Popular, incluidas las páginas para compradores, en una etapa posterior. La aprobación final la dan Nico y Tatán juntos.

## Colors

Web background, foreground, border, focus, primary, and destructive colors inherit the installed shadcn/ui theme. Expo uses platform semantic colors. No custom brand color is defined. Status meanings must be legible in text and iconography as well as color. Verify contrast of the actual installed theme and event-image overlays before implementation.

Tokens del espacio de trabajo web (frontmatter `colors`). Los tokens de shadcn (`--background`, `--foreground`, `--accent`, `--ring`, etc.) se redefinen en `body:has(#workspace-hud)`. `--hud-surface` es la superficie de los componentes: tarjetas, paneles, filas de lista, tabla, campos y barra de tabs. Queda un escalón por encima del fondo de la página para que los componentes se despeguen, según la sugerencia de Tatán. Además, `--hud-line`, `--hud-corner`, `--hud-grid` y `--hud-zebra` dibujan las líneas, los corchetes, la retícula y las filas alternas. Lo que está anidado dentro de un panel, como la tarjeta de función del calendario o los grupos de etapas, usa el tono del fondo como hundido.

| Par | Oscuro | Claro |
| --- | --- | --- |
| Superficie sobre fondo | `#24242a` / `#141416`: 1,2:1, más línea `#4a4a52` y corchetes | `#ffffff` / `#f2f2f4`: 1,1:1, más línea `#cfcfcf` y corchetes |
| Texto sobre fondo | `#ededed` / `#141416`: 15,7:1 | `#000000` / `#f2f2f4`: 18,8:1 |
| Texto sobre superficie | `#ededed` / `#24242a`: 13,2:1 | `#000000` / `#ffffff`: 21:1 |
| Texto secundario sobre fondo | `#a8a8ae` / `#141416`: 7,8:1 | `#555555` / `#f2f2f4`: 6,7:1 |
| Texto secundario sobre superficie | `#a8a8ae` / `#24242a`: 6,5:1 | `#555555` / `#ffffff`: 7,5:1 |
| Acento sobre fondo, como texto o anillo de foco | `#ff5544` / `#141416`: 5,8:1 | `#c8102e` / `#f2f2f4`: 5,3:1 |
| Acento sobre superficie | `#ff5544` / `#24242a`: 4,9:1 | `#c8102e` / `#ffffff`: 5,9:1 |
| Texto sobre el botón de acento | `#000000` / `#ff5544`: 6,6:1 | `#ffffff` / `#c8102e`: 5,9:1 |
| Borde de campo sobre superficie | `#96969c` / `#24242a`: 5,3:1 | `#6b6b6b` / `#ffffff`: 5,3:1 |
| Borde de campo sobre fondo | `#96969c` / `#141416`: 6,3:1 | `#6b6b6b` / `#f2f2f4`: 4,8:1 |
| Peor caso bajo las luces de ambiente (dos manchas superpuestas en su pico, sobre el fondo) | texto secundario 6,1:1; acento 4,6:1 | texto secundario 5,8:1; acento 4,6:1 |

**Luces de ambiente.** Detrás del contenido hay cuatro manchas de luz difusa, como los tachos de un escenario: ámbar, magenta, azul profundo y el rojo del acento, apagado.

- Cada mancha es un `radial-gradient` que se desvanece solo, sin `filter: blur()`.
- Solo se animan `transform` y `opacity`, en ciclos de 34 a 54 s. Los colores se cruzan y el tono del ambiente cambia despacio, sin destellos.
- Los paneles y los campos son opacos, así que la luz nunca queda debajo del texto de un formulario.
- Con `prefers-reduced-motion: reduce` las manchas quedan fijas. Con `prefers-contrast: more`, `forced-colors` o impresión, desaparecen.
- Un botón en el encabezado, junto al selector de tema, pausa y reanuda las luces (WCAG 2.2.2). Es un `<button>` de 44 px con `aria-pressed`. La elección se guarda en el navegador. Con movimiento reducido, el botón no aparece porque las luces ya están fijas.
- En el tema claro, la capa baja al 45 % de opacidad.

El rojo se reserva para:

- la acción que confirma cada formulario, como guardar, publicar o aplicar;
- el anillo de foco;
- la tab activa;
- el día elegido en el calendario;
- el total registrado;
- el punto final de los títulos.

Los enlaces y los estados son blancos o grises. El estado nunca depende solo del color: «Publicado» es un bloque blanco, «Programado» lleva borde punteado y los demás estados llevan borde fino, siempre con el texto del estado.

## Typography

Web type inherits the installed shadcn/ui and Tailwind typography. Expo uses platform text styles and dynamic type.

En el espacio de trabajo web, las fuentes se sirven con `next/font/local` desde `src/web/app/fonts/` (subconjunto latino, con su licencia OFL al lado), así que el build no necesita red:

- **Archivo** (licencia OFL, eje de ancho variable). Al 62 % de ancho, en peso 800 y mayúsculas, se usa para los títulos `h1` a `h3` y las cifras grandes. Al 100 % de ancho y peso 400, se usa para el texto corrido y la ayuda de los campos.
- **JetBrains Mono** (licencia OFL). Se usa en 11 o 12 px y mayúsculas para las etiquetas, las tabs, los estados, los botones, los encabezados de tabla y los importes, con cifras tabulares.

La monoespaciada en mayúsculas nunca se usa para párrafos. La lista en papel conserva Arial y no usa mayúsculas forzadas. Event title, performance date and time, available price, and primary action form the public reading hierarchy. Numeric price details in `price-breakdown` and `sales-table` align for comparison; QR and human codes use a legible, selectable style rather than decorative display type.

## Layout & Spacing

Web spacing inherits Tailwind's scale. The public event page places performance selection before checkout; management views prioritize the event and performance currently in scope. Narrow layouts stack content and keep the primary action visible without hiding fee details. The scanner dedicates its central area to camera framing and reserves a persistent result region below it. The `paper-list` prints without navigation or interactive controls.

## Components

Composition references: [checkout](mockups/checkout.html) illustrates the monetary hierarchy, [scanner](mockups/scanner.html) illustrates the result region, [event-table](mockups/event-table.html) illustrates the venue's event list, and [editor-header](mockups/editor-header.html) illustrates the event editor header. Mock colors are illustrative until the web theme is installed. The spines take precedence if a mock conflicts with them.

| Component | Visual contract |
| --- | --- |
| `offer-card` | Separate each performance by date and time. Show one clear availability label, current price when saleable, and one action. Distinguish unpublished admin preview from public cards. |
| `price-breakdown` | Show original ticket price, quantity, discount, service fee, and total as separate aligned rows. Total has the strongest text weight. Never collapse the fee into the base price. |
| `status-banner` | Pair a concise status title with an action or next step when one exists. Pending and failure states stay visually distinct. |
| `admission-result` | Large, readable success, duplicate, pending, invalid, or retry result. Show the short code and performance context; only authorized staff see buyer details. A scan result should remain visible until the next deliberate scan. |
| `sales-table` | Stable columns for sale date, channel, base price, discount, fee, total, and payment outcome. Narrow views use labeled row summaries, preserving every amount and its meaning. |
| `event-table` | Columnas estables para evento, próxima función, funciones, estado de publicación y vendidas sobre capacidad, con búsqueda y dos filtros guardados en la URL. En pantallas angostas cada fila es un resumen con etiquetas que conserva todos los datos. Detalle en [`event-table`](#event-table). |
| `event-editor-header` | Título del evento y su estado de publicación en texto como encabezado de todas las secciones del editor, con las tabs justo debajo. Las tabs se acomodan en varias líneas en pantallas angostas. Detalle en [`event-editor-header`](#event-editor-header). |
| `publication-status` | Text labels distinguish draft, scheduled, public, and hidden performance states; include the effective time where relevant. |
| `paper-list` | Print header identifies event, performance, generation time, and snapshot status. Confirmed sold tickets and pending attempts occupy visibly separate sections. Rows leave writing space for door marks. |

| State | `status-banner` and `admission-result` appearance |
| --- | --- |
| Approved or admitted | Success title, check icon, explicit ticket or order context, and the next action. |
| Pending | Clock icon and “Pendiente” text; no ticket-validity cue. |
| Duplicate | Repeated-entry icon, “Ya registrada” title, and earlier admission evidence for authorized staff. |
| Invalid or failed | Error icon, plain-language reason, and safe next step. |
| Timeout or offline | Connection icon, “Sin confirmar” title, and a retry action; never success styling. |

These states use the installed theme's semantic roles and must preserve readable text and icon distinctions without color perception. The exact web theme and its contrast pairs are a scaffold-time acceptance gate.

### `event-table`

Listado de eventos de un espacio para Superadmin y Administración del espacio (historia 6.12, R16). Reemplaza la lista de tarjetas actual de la página de eventos del workspace. Sigue el patrón de `sales-table`: tabla de shadcn/ui en pantallas anchas y resumen con etiquetas por fila en pantallas angostas. Referencia: [event-table](mockups/event-table.html).

**Anatomía.** De arriba hacia abajo:

1. Encabezado de la página: contexto «El Taller · Administración del espacio» (el rol en texto, como en 6.11), título «Eventos» y la acción «Crear evento».
2. Barra de filtros: búsqueda, estado de publicación, período y «Limpiar filtros» cuando hay algún filtro activo.
3. Recuento de resultados: «12 eventos» o, con filtros, «3 de 12 eventos».
4. Tabla o, en pantallas angostas, lista de resúmenes.

**Columnas.**

| Columna | Contenido | Formato |
| --- | --- | --- |
| Evento | Título del evento como enlace al editor. Si el evento está desactivado, debajo dice «Desactivado». | Texto que se parte en varias líneas; nunca se trunca. |
| Próxima función | Fecha y hora de la próxima función en la zona horaria del espacio. Sin funciones futuras: «Sin próximas · última vie 14 nov». Sin funciones: «Sin funciones». | Fecha corta: «Vie 4 dic · 20:00». |
| Funciones | Cantidad de funciones del evento, de cualquier estado. | Número alineado a la derecha. |
| Estado | Estado de publicación del evento con las etiquetas de `publication-status`: «Borrador privado», «Programado», «Publicado» o «Despublicado». Si está programado, agrega la fecha efectiva: «Programado · 1 dic, 10:00». | Badge con texto; el color nunca es la única señal. |
| Vendidas | Entradas emitidas sobre capacidad total, sumando todas las funciones del evento. | «128 / 200», cifras tabulares alineadas a la derecha. Una barra fina de proporción es decorativa y opcional. |

La tabla no muestra montos. Si más adelante se agrega una columna de recaudación, se escribe como en la web: «$ 10.000».

**Filtros.** Los tres se combinan y se guardan en la URL, de modo que recargar o compartir el enlace conserva la vista:

| Filtro | Control | Valores | Parámetro propuesto |
| --- | --- | --- | --- |
| Buscar | Campo de texto con etiqueta visible «Buscar por título» | Texto libre; no distingue mayúsculas ni acentos | `q` |
| Estado | Select «Estado» | «Todos», «Borrador privado», «Programado», «Publicado», «Despublicado» | `estado` |
| Período | Select «Período» | «Todos», «Próximos», «Pasados» | `periodo` |

- Sin parámetros, la tabla muestra todos los eventos. Ningún filtro oculta eventos por defecto.
- «Próximos» incluye los eventos con al menos una función que todavía no empezó y los eventos sin funciones. «Pasados» incluye los eventos cuyas funciones ya empezaron todas.
- Orden fijo: primero los eventos con próxima función, de la más cercana a la más lejana; después los eventos sin funciones; al final los pasados, del más reciente al más antiguo. No hay ordenamiento por columna en el piloto.
- Los filtros funcionan como un formulario GET, así que sirven sin JavaScript. Con JavaScript, los selects se aplican al cambiar y la búsqueda se aplica al dejar de escribir o al presionar Enter.

**Estados.**

| Estado | Apariencia |
| --- | --- |
| Cargando | Encabezado y filtros visibles; cinco filas esqueleto con la misma altura que las reales; la región de resultados tiene `aria-busy="true"`. |
| Sin eventos | «Todavía no hay eventos en este espacio.» con la acción «Crear evento». No se muestran los filtros. |
| Sin resultados | «Ningún evento coincide con estos filtros.» con la acción «Limpiar filtros». Los filtros quedan visibles con sus valores. |
| Error | Alert «No pudimos cargar los eventos.» con la acción «Reintentar». Los filtros conservan sus valores. |
| Sin acceso | «No tenés acceso a estos eventos.» con el enlace «Mis espacios», sin datos del espacio. |

**Pantallas angostas.** Por debajo de 640 px cada fila se convierte en una tarjeta de resumen. El título va arriba como enlace y debajo hay una lista de pares etiqueta y valor: «Próxima función», «Funciones», «Estado» y «Vendidas». Se ven los mismos datos que en la tabla, sin desplazamiento horizontal. La búsqueda ocupa todo el ancho; los dos selects quedan uno al lado del otro y bajan a una columna si no entran.

**Accesibilidad.**

- La tabla usa `<table>`, un `<caption>` visualmente oculto («Eventos de El Taller») y encabezados `th scope="col"`.
- En pantallas angostas se muestra una lista (`ul`, una `dl` por evento) en lugar de reacomodar la tabla con CSS, para que los lectores de pantalla lean pares etiqueta y valor. Solo una de las dos versiones está visible y expuesta a la vez.
- Cada filtro tiene etiqueta visible. El recuento de resultados es una región `role="status"` y anuncia el nuevo total después de filtrar, sin mover el foco.
- La celda «Vendidas» tiene un nombre accesible completo: «128 entradas vendidas de 200».
- El enlace de cada fila es el título del evento, no un «Ver» genérico.

**Copy.** «Eventos», «Crear evento», «Buscar por título», «Estado», «Período», «Todos», «Próximos», «Pasados», «Limpiar filtros», «12 eventos», «3 de 12 eventos», «Sin funciones», «Sin próximas · última …», «Desactivado» y los mensajes de la tabla de estados.

### `event-editor-header`

Encabezado común de todas las secciones del editor del evento (historia 6.13, R17). Va en el layout del evento, de modo que se ve igual en Información, Funciones, Cupones e invitaciones, Artistas y Ventas. Referencia: [editor-header](mockups/editor-header.html).

**Anatomía.** De arriba hacia abajo:

1. Enlace «← Volver a eventos», que lleva a `event-table` con los filtros que tenía.
2. Contexto: «El Taller · Administración del espacio», con el rol en texto como en 6.11.
3. Título del evento como `h1`, con el valor guardado y no el que se está editando. Se parte en varias líneas y nunca se trunca.
4. Estado de publicación del evento con las etiquetas de `publication-status`. Si está programado, agrega la fecha efectiva: «Programado · se publica el 1 dic, 10:00». Si el evento está desactivado, agrega «Desactivado».
5. Acción secundaria «Abrir vista previa ↗», como hoy.
6. Tabs de secciones justo debajo, sin otro contenido en el medio: «Información», «Funciones», «Cupones e invitaciones», «Artistas» y «Ventas».

Las acciones de publicar y despublicar siguen en su panel de la sección Información; el encabezado solo informa el estado. Los campos que agregan 6.7, 6.9 y 6.16 (cargo de servicio, imagen y precios por defecto) van en Información y no suman tabs.

**Tabs.** Son enlaces de navegación, porque cada sección tiene su propia URL. La tab actual tiene subrayado grueso y `aria-current="page"`. Una sección con cambios sin guardar muestra un punto junto a su nombre y el texto oculto «(cambios sin guardar)».

**Estados.**

| Estado | Apariencia |
| --- | --- |
| Cargando | Enlace de volver y tabs visibles; el título y el estado son bloques esqueleto. |
| Cambios sin guardar | Punto en la tab actual. Si se intenta ir a otra tab, volver a eventos o abrir la vista previa, aparece el diálogo «Tenés cambios sin guardar». Los botones son «Seguir editando», que tiene el foco por defecto, y «Salir sin guardar». Cerrar o recargar la pestaña del navegador usa el aviso nativo. |
| Error de campo | El error queda en su campo dentro de la sección, como pide UX-DR18. El encabezado no repite errores. |
| Cambio de publicación | Después de publicar, programar o despublicar, el estado del encabezado se actualiza con los datos del servidor. |
| Error al cargar | Alert «No pudimos cargar el evento.» con «Reintentar» y «← Volver a eventos». Sin tabs. |
| Sin acceso | «No tenés acceso a este evento.» con «← Volver a eventos». Sin título ni tabs, para no filtrar datos del evento. |

**Pantallas angostas.** El título baja de tamaño, sigue partiéndose en líneas y no se trunca. El estado y «Abrir vista previa ↗» pasan debajo del título. Las tabs se acomodan en dos o más líneas, sin desplazamiento horizontal, y cada una mantiene un área táctil de al menos 44 px de alto.

**Accesibilidad.**

- El título es el único `h1` de la página. Cada sección empieza con su propio `h2`.
- Las tabs están en un `nav` con `aria-label="Secciones del evento"`. Se recorren con Tab en orden de lectura y tienen foco visible.
- El estado de publicación es texto, no solo color. El badge y su fecha forman una sola frase para el lector de pantalla.
- El título de la página del navegador nombra la sección y el evento: «Funciones · La Gran Obra».
- El diálogo de cambios sin guardar atrapa el foco mientras está abierto y, al cerrarlo, lo devuelve al control que lo abrió.

**Copy.** «← Volver a eventos», «Abrir vista previa ↗», «Secciones del evento», los nombres de las tabs, «Tenés cambios sin guardar», «Si salís de esta sección, se pierden los cambios que no guardaste.», «Seguir editando», «Salir sin guardar», «No pudimos cargar el evento.», «Reintentar» y «No tenés acceso a este evento.».

## Do's and Don'ts

| Do | Don't |
| --- | --- |
| Keep monetary and admission evidence readable under pressure | Use event artwork as the only carrier of essential text |
| Keep status labels explicit across web, mobile, email, and print | Encode valid, pending, or duplicate states by color alone |
| Preserve the same labels for price, fee, and total in checkout and reports | Recast the fee as an unexplained surcharge |

## Open visual decisions

- Brand name, logo, palette, typeface, and artwork policy await collective direction.
- Dark mode is not specified. The inherited theme must be checked on every supported surface before enabling it.
- Paper-list typography and density need a print trial with El Taller staff before the door rehearsal.
