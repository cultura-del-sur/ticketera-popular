# Plan 6.9 — Imagen única subida del evento

## Objetivo y aceptación

- Dado un evento administrable, cuando se sube un PNG, JPEG o WebP de hasta 1 MiB con texto alternativo, la API guarda una sola imagen y la vista pública la muestra con ese texto.
- Dado un evento con imagen, cuando se la reemplaza o elimina, el archivo anterior se borra del almacenamiento después de guardar el cambio.
- Un archivo demasiado grande, inválido o sin texto alternativo devuelve un error de campo sin cambiar la imagen anterior. Un usuario fuera del espacio no puede leer ni modificar el editor de imágenes.
- Si falta la imagen o falla su carga, la página pública conserva el fallback y el resto de la información sigue accesible.
- Desarrollo guarda en el filesystem local; staging y producción usan el bucket S3 compatible de Railway a través de `django-storages`. Credenciales fuera del código.

## Diseño y archivos

- Reemplazar el modelo de URLs `EventImage` por campos `image` y `image_alt` en `Event`. La migración hacia adelante descarta las URLs anteriores, que no son archivos locales para transferir. Las APIs exponen una imagen opcional, con URL generada en cada lectura.
- Mantener la escritura de la ficha del evento en JSON. Agregar acciones de subir y quitar imagen para eventos ya guardados, con autorización del espacio y validación en un servicio de catálogo. La creación dirige al editor para subirla tras guardar el evento.
- Servir media local solo en desarrollo. En staging y producción configurar el backend S3 con variables del entorno; usar URLs firmadas para lectura porque los buckets de Railway son privados.
- Actualizar editor, vista previa, páginas públicas y pruebas. `PublicEventImage` mantiene el fallback ante error de carga.

## Verificación

- Pruebas de servicio/API: subida válida, reemplazo y borrado físico, formato/tamaño/alt inválidos, acceso de otro espacio y lectura pública.
- Prueba de migración de URLs históricas; `makemigrations --check`.
- Suite backend focalizada y completa sobre SQLite, tests web, typecheck y build; `git diff --check`.
- Comprobación en staging del bucket queda a cargo de quien cree el bucket y configure sus credenciales.

## Pendiente humano

Crear bucket Railway y cargar sus credenciales separadas en staging y producción. La verificación real del bucket se hace allí; no requiere credenciales para implementar ni probar localmente.

## Resultado local (2026-12-11)

- Backend: 249 pruebas OK (18 omitidas). Las pruebas de imagen cubren PNG/JPEG/WebP, reemplazo y borrado físico, validaciones y permisos. Para la suite completa se ejecutó `collectstatic`, requerido por las pruebas del admin.
- Migración 0009→0010 probada con un evento y una URL histórica: el evento permanece, los campos de imagen comienzan vacíos y la tabla de URLs se elimina. Las URLs anteriores requieren una nueva subida por el administrador.
- Web: 14 pruebas OK, `typecheck` y build de producción OK. `makemigrations --check --dry-run` y `git diff --check` OK.
- Configuración de staging verificada con variables de ejemplo: selecciona S3 con URL firmada; sin variables del bucket falla al iniciar. Falta la comprobación real en Railway después de crear el bucket y cargar credenciales.

## Corrección de revisión

- Un `PendingImageDeletion` se guarda en la misma transacción que el reemplazo o la eliminación. El callback intenta borrar el archivo anterior; si falla, registra el error y conserva la fila para `reconcile_event_images`. La respuesta representa el cambio ya confirmado en la base.
- El archivo nuevo puede quedar sin referencia si una transacción exterior revierte o falla al confirmar. El comando recorre `events/` con el storage configurado, verifica la base y elimina objetos sin referencia después de 24 horas. La espera protege las transacciones en curso. Se debe ejecutar cada hora en local/staging/producción; la operación de Railway figura en `docs/deployment-operations.md`.
- Regresión: rollback exterior y fallo al confirmar dejan la base sin imagen; la reconciliación elimina el archivo huérfano. Un borrado que falla después del commit deja la respuesta exitosa, la imagen actual correcta y un pendiente durable; el siguiente intento elimina el archivo anterior. El caso se prueba para reemplazo y eliminación.
- Web: prueba del `FormData` enviado al endpoint con imagen y `image_alt`, éxito y error de campo, estado del editor y fallback ante error de carga.
- Límite: queda probar el comando y los flujos contra el bucket real de Railway tras crear el bucket, cargar credenciales y configurar su ejecución periódica.

## Ajuste del editor durante la prueba manual

- En la edición, Imagen del evento aparece como bloque 02 inmediatamente después de Información principal; Artistas y Precio pasan a 03 y 04. En la creación, donde la imagen todavía no se puede subir, los bloques siguen numerados 01, 02 y 03.
- El selector de archivo usa un botón visible con el estilo del editor. Los campos de la ficha se asocian a su formulario con el atributo `form`, lo que permite insertar el formulario independiente de imagen en el orden real de lectura y tabulación.
- Verificación: 18 pruebas web OK, `typecheck`, build y `git diff --check` OK. Una prueba de render confirma orden, números y asociación del formulario.

## Ajuste del selector tras revisión de UX

- El input nativo ocupaba todo el ancho y dejaba una zona de clic poco clara. Ahora un botón `Elegir imagen` abre el selector; el nombre del archivo se presenta aparte y las acciones de guardar/reemplazar y quitar comparten una fila adaptable. El campo nativo queda oculto y se opera desde el botón visible con foco de teclado.
- Se quitó el espaciado duplicado del bloque. Se consultaron `DESIGN.md` y `EXPERIENCE.md` de BMad para conservar la jerarquía del editor, el foco visible, el orden de lectura y los estados textuales.
- Verificación: 18 pruebas web OK, incluido el botón que abre el selector y muestra el archivo elegido; typecheck, build y `git diff --check` OK. La inspección visual automatizada no estuvo disponible porque el host de acceso al navegador informó que no estaba disponible.

## Zona para arrastrar y soltar

- El bloque 02 ahora presenta una zona delimitada para soltar una imagen y un botón `Elegir archivo` para teclado, táctil y sistemas sin drag and drop. Al seleccionar un archivo muestra su nombre; al arrastrar indica que se puede soltar. Rechaza en el cliente archivos que superan el límite vigente, tipos declarados distintos de JPEG/PNG/WebP y drops múltiples; el backend conserva la validación definitiva del contenido.
- Prueba web: el drop cambia el estado visible, conserva el objeto `File` hasta `uploadEventImage`, y expone los errores de tipo y tamaño. 18 pruebas web, typecheck, build y diff en verde. La vista del navegador conectado no estuvo disponible para inspección visual automatizada.

## Vista previa del archivo elegido

- Al elegir o soltar un archivo válido, el bloque muestra `Vista previa antes de guardar` separada de `Imagen actual`. Usa una URL de objeto local, sin subir el archivo hasta pulsar Guardar/Reemplazar. El texto alternativo ingresado se refleja en la vista previa.
- La URL temporal se libera al reemplazar la selección, al guardar, al quitar la imagen o al desmontar el componente. La prueba web comprueba la vista previa y estas liberaciones. 18 pruebas web, typecheck, build y diff en verde.

## Recorte y orden del bloque

- Siguiendo la jerarquía de `DESIGN.md` y el orden de lectura/teclado de `EXPERIENCE.md`, el bloque muestra primero la imagen actual o la vista previa seleccionada con el control de recorte; debajo queda la zona de drag and drop para elegir o cambiar archivo. Se retiró el rótulo `Archivo de imagen` y el único título de la selección es `Vista previa`.
- El recorte es rectangular y libre: marco movible y esquinas para redimensionar, operables con puntero o flechas del teclado. `Aplicar recorte` genera un nuevo `File` sin subirlo aún; Guardar/Reemplazar envía ese archivo. Se puede cancelar o volver a recortar desde el original. El resultado conserva el formato cuando el navegador lo admite y se rechaza si supera el límite vigente.
- Verificación: 19 pruebas web, incluidas geometría de recorte y carga del archivo recortado; typecheck, build y diff OK. La inspección visual automatizada del navegador sigue indisponible por el host de acceso.

## Revisión con ui-ux-pro-max y ui-sdk

- El flujo del bloque 02 queda en orden: imagen actual o vista previa y recorte, selector para arrastrar o elegir archivo, texto alternativo y acción de guardar. Los errores se muestran junto al campo y una selección inválida limpia la previa para evitar subir por accidente el archivo anterior.
- `FileInput` de ui-sdk provee zona de drop, botón de selección y validación de tipo, tamaño y cantidad. `ImageCropper` provee marco y cuatro esquinas con acceso por teclado. Se quitaron los controles numéricos de izquierda, arriba, ancho y alto. El recorte se genera con `cropImage` del SDK. `ui-ux-pro-max` guió la revisión del orden de lectura, alternativa al drag and drop, tamaño de objetivos y mensajes de estado.
- Las pruebas web verifican las propiedades del selector, vista previa, error, limpieza de URLs, archivo recortado enviado y ausencia de inputs de rango en el recortador. La compilación de producción y TypeScript pasan. Queda inspección visual manual en navegador porque el host automatizado no estuvo disponible.

## Selector FilePond

- A pedido de Nico, el selector del bloque 02 usa FilePond 4 con su adaptador React y los plugins de validación de tipo y tamaño. Acepta una imagen JPEG, PNG o WebP de hasta 1 MiB, permite arrastrarla o elegirla, y muestra el archivo seleccionado. La miniatura queda dentro de FilePond y el recorte se abre en modal.
- FilePond no procesa ni envía el archivo automáticamente: `instantUpload={false}`, `allowProcess={false}` y `server={null}`. Guardar/Reemplazar sigue usando `uploadEventImage` con el archivo original o recortado y el texto alternativo. Los errores del selector limpian una selección previa para evitar enviarla por accidente.
- Se verificaron 19 pruebas web, TypeScript, build y `git diff --check`. El navegador automatizado continúa sin acceso al host; queda revisión visual manual. La comprobación real de S3 sigue pendiente del bucket y credenciales.

## Recorte modal desde FilePond

- FilePond no incluye por sí solo el modal de Pintura mostrado en su demo: esa integración requiere una licencia aparte. Se integró `filepond-plugin-image-edit` con su botón de edición y un editor modal local que usa el recortador ya presente. `filepond-plugin-image-preview` da la miniatura dentro del selector. El ícono de lápiz de FilePond es el único acceso al recorte.
- Aplicar reemplaza la selección de FilePond por el archivo recortado y actualiza la vista previa; cancelar o presionar Escape conserva el archivo seleccionado. El archivo sigue enviándose solo al guardar la imagen del evento. El modal usa `<dialog>` nativo y mantiene el recorte con puntero y teclado, sin los cuatro controles numéricos.
- Las pruebas web cubren apertura, confirmación, cancelación y Escape, además del archivo que llega al envío. Queda comprobación visual manual porque el navegador automatizado no estuvo disponible.

## Corrección de la vista previa duplicada

- Se quitó la vista previa independiente que seguía apareciendo arriba del selector. FilePond muestra la miniatura del archivo seleccionado en su propia tarjeta; `Recortar imagen` abre exclusivamente el modal. La imagen ya guardada aparece debajo del selector solo cuando no hay una nueva selección.
- El estado del archivo y la URL temporal se simplificaron a una única selección. Se verificó que el árbol del formulario no renderice una imagen de vista previa adicional, y que aplicar o cancelar el recorte mantenga el archivo correcto.
- El editor local se inspeccionó en Chrome: con un archivo seleccionado, el diálogo nativo muestra solo el recortador y los botones Aplicar/Cancelar; detrás se ve la miniatura dentro de FilePond y no existe la vista previa independiente. El servidor local se reinició después del build para servir esta versión.
- Se quitó el botón adicional `Recortar imagen` debajo de FilePond. La prueba del formulario comprueba que no se renderiza y que el editor del plugin sigue conectado al modal.

## Límite de tamaño definido

- El máximo de 5 MB del issue #60 era un supuesto; Nico lo definió en 1 MiB (1.048.576 bytes). El mismo umbral se valida en FilePond, antes del envío, al aplicar un recorte y en la API. Los mensajes visibles indican `1 MB`.
- La regresión backend verifica que un archivo válido de exactamente 1 MiB se guarda y que uno de 1 MiB + 1 byte se rechaza sin alterar el archivo anterior. El límite es de carga, no una promesa de optimización de las imágenes públicas.

## Nombre inicial de la descripción

- El selector ya no muestra la línea `Archivo seleccionado`. El campo tiene el rótulo fijo `Nombre de la imagen`; al elegir un archivo, su nombre aparece como valor inicial editable. El usuario puede cambiarlo antes de guardar y un recorte conserva el texto editado.
- La prueba web comprueba ambos estados, el valor enviado al guardar y la ausencia de los rótulos anteriores. Pasaron 20 pruebas web, TypeScript y `git diff --check`.

## Separadores del editor

- Se retiraron las líneas horizontales decorativas del editor de eventos: encabezado, títulos de bloques, fieldsets de artistas y precio, acciones finales, calendario y controles de publicación. Se conservaron los bordes funcionales de campos, tarjetas y botones. Pasaron 20 pruebas web, TypeScript y `git diff --check`.

## Visibilidad del campo de nombre

- `Nombre de la imagen` solo se muestra cuando hay un archivo seleccionado para subir o reemplazar. Al guardar correctamente se limpia el valor y se oculta el campo; también se oculta si se quita o rechaza la selección. La prueba web cubre estos estados. Pasaron 20 pruebas web, TypeScript y `git diff --check`.
- FilePond también limpia el estado en su callback explícito `onremovefile`, además de `onupdatefiles([])`, para que quitar la miniatura oculte el campo sin depender del orden de callbacks. La regresión ejecuta ambas rutas.
- El aviso de hidratación inspeccionado en Chrome comparaba un atributo `cz-shortcut-listen` en `<body>` ausente del código de la app; se agregó `suppressHydrationWarning` solo al `<body>` para tolerar esa modificación previa a React. La web y API locales se reiniciaron y responden.
- Guardar/Reemplazar imagen queda inhabilitado cuando no hay archivo seleccionado. La prueba web verifica que se habilita tras elegir uno y se inhabilita de nuevo al guardarlo o quitarlo.

## Estado guardado de la imagen

- Antes de subir se muestra FilePond, el campo `Nombre de la imagen` solo con un archivo seleccionado y el botón Guardar. La respuesta exitosa de la API aporta la imagen guardada para mostrarla de inmediato.
- Después de guardar o al abrir un evento que ya tiene imagen, el bloque muestra solo la vista previa, el nombre final debajo y una X accesible en la esquina para quitarla. No quedan el drop, `Reemplazar imagen`, `Quitar imagen` separado ni el mensaje `Imagen guardada`. Al quitarla vuelve el selector inicial.
- Las pruebas web cubren guardado, estado inicial al recargar con imagen y retorno tras la X. Pasaron 21 pruebas, TypeScript y `git diff --check`.
- La X de la vista guardada reutiliza el estilo y el SVG de quitar de FilePond. El crédito visual de FilePond se desactiva con su opción `credits={false}`; la licencia MIT permanece en las dependencias. Pasaron 21 pruebas web, TypeScript y `git diff --check`.
- El selector vacío pasó de 158 a 190 px de altura mínima. Se igualaron los espacios de la tarjeta de imagen al borde punteado: 20 px desde el borde exterior en cada lado, compuestos de 16 px de margen de lista y 4 px de margen de ítem; el trazo punteado de 2 px deja 18 px libres desde el borde interior.

## Verificación previa al commit local

- Suite backend completa tras `collectstatic`: 253 OK, 18 omitidas. Web: 21 pruebas OK, TypeScript y build de producción OK. `makemigrations --check --dry-run` y `git diff --check` OK.
- Queda revisión independiente con BMad Code Review y comprobación real contra S3 de Railway cuando estén el bucket, las credenciales y el job horario de reconciliación.
## Code Review

### 2026-12-12

Revisión thorough, no-code de `origin/development...b193902` acotada a 50 archivos de la feature: 7 decisiones pendientes, 4 correcciones y 1 punto diferido. No se ejecutaron pruebas, builds ni pruebas S3 en esta revisión.

- [ ] [Review][Decision] Reemplazo desde el editor no es atómico — Con una imagen guardada solo se ofrece quitarla; si la siguiente carga falla, se pierde la anterior. `src/web/app/workspace/venues/[id]/events/event-image-form.tsx:146-152`. Opciones: agregar reemplazo directo conservando la imagen anterior hasta el éxito; aceptar explícitamente el flujo de quitar y luego subir. Recomendado: reemplazo directo — la API ya lo soporta y el ticket lo pide.
- [ ] [Review][Decision] Texto alternativo guardado no se corrige sin reupload — `event-image-form.tsx:146-152`. Opciones: permitir editar solo el texto; exigir reupload. Recomendado: editar solo el texto — evita retirar la imagen pública para una corrección de accesibilidad.
- [ ] [Review][Decision] Nombre de archivo como descripción predeterminada — `event-image-form.tsx:62,167` publica nombres como `IMG_0042.png` si no se editan. Opciones: campo descriptivo vacío; conservar nombre de archivo. Recomendado: vacío — el nombre del archivo no describe la imagen.
- [ ] [Review][Decision] Falta un máximo de dimensiones — `src/backend/catalog/services.py:164-179` limita bytes pero admite imágenes comprimidas de muchos píxeles. Opciones: definir límite de píxeles; aceptar lo permitido por Pillow y 1 MiB. Recomendado: definir límite según el tamaño de cartel esperado.
- [ ] [Review][Decision] Se publica metadata EXIF original — `src/backend/catalog/services.py:191` guarda los bytes originales, que pueden incluir ubicación. Opciones: recodificar y quitar metadata; publicar original. Recomendado: quitar metadata, definiendo la política de calidad/formato.
- [ ] [Review][Decision] Reconciliación periódica depende de operación externa — `docs/deployment-operations.md:67-78` indica un cron que aún no figura en la configuración de despliegue. Opciones: provisionar cron antes de aceptar uploads; tratarlo como requisito manual. Recomendado: provisionar cron porque el rollback depende de él.
- [ ] [Review][Patch] Fallos por objeto en reconciliación dejan exit status exitoso [src/backend/catalog/management/commands/reconcile_event_images.py:44]
- [ ] [Review][Patch] Falta prueba de conservación de imagen referenciada y envejecida [src/backend/catalog/test_images.py:150]
- [ ] [Review][Patch] Falta prueba de conservación de upload reciente dentro de la gracia [src/backend/catalog/test_images.py:150]
- [ ] [Review][Patch] Falta verificación integrada local del editor a la página pública [src/web/tests/event-image.test.mjs:1]
- [x] [Review][Defer] Límite de cuerpo multipart anterior a la validación [src/backend/catalog/rest.py:76] — deferred: confirmar límites del ingress; no se observan en el repositorio y el impacto queda sin verificar.
- [ ] [Review][Decision] Verificación S3 real pendiente — `src/backend/config/settings.py:120-133`; la prueba necesita bucket, credenciales y job horario. Opciones: probar al provisionarlos; mantener la historia bloqueada. Recomendado: probar entonces antes de cerrar la historia.

Rejected: la migración 0010 descarta las antiguas URLs externas de `EventImage`; es una decisión explícita en este plan y requiere nueva subida. La carga solo después de crear el evento también es explícita en el plan.
