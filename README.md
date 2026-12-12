# Ticketera Popular

Aplicación para espacios culturales independientes. El código está en `src/`:

| Carpeta | Aplicación | Tecnología |
| --- | --- | --- |
| `src/web/` | Sitio público y panel de gestión | Next.js |
| `src/backend/` | API, administración y procesos de pago y puerta | Django + PostgreSQL |
| `src/mobile/` | Escáner QR conectado para puerta | React Native + Expo |

## Probar web y backend en local

Requiere Docker, Python 3.14, `uv`, Node.js 24 y npm. Desde la raíz del repositorio:

### Con `ticketera-dev` (recomendado)

`./ticketera-dev` levanta todo desde una terminal: PostgreSQL en Docker y el backend y la web en el host (sin Docker, para que el autoreload sea inmediato). Muestra los logs en pestañas (Tab o 1-3 para cambiar, T para la vista combinada, q para salir) y los guarda en `.logs/`.

- `./ticketera-dev --migrate`: aplica las migraciones antes de iniciar el backend.
- `./ticketera-dev -s`: un único stream combinado, sin pestañas.
- `./ticketera-dev --no-web` o `--no-backend`: levanta solo una parte.
- `./ticketera-dev logs backend -f`: sigue el log de un proceso.
- `./ticketera-dev down`: detiene PostgreSQL y procesos que hayan quedado de una sesión anterior.

Si falta `src/backend/.env`, lo crea a partir de `.env.example`. Si `node_modules` está desactualizado, corre `npm ci`. El backend usa el puerto que Docker publica para PostgreSQL, aunque `compose.override.yaml` lo cambie.

### Paso a paso

1. Iniciar PostgreSQL: `docker compose up -d postgres`.
2. En `src/backend/`, ejecutar `uv sync --python 3.14`, configurar las variables de `.env.example` en el entorno y ejecutar `uv run python manage.py migrate`.
3. En `src/backend/`, iniciar la API: `uv run python manage.py runserver 127.0.0.1:8000`.
4. En `src/web/`, ejecutar `npm ci` e iniciar la web con `API_BASE_URL=http://127.0.0.1:8000 npm run dev -- --hostname 127.0.0.1`.
5. Abrir [la web local](http://127.0.0.1:3000) y [Django Admin](http://127.0.0.1:8000/admin/). Si la base está vacía, crear un administrador con `uv run python manage.py createsuperuser` desde `src/backend/`.

La cuenta de Mercado Pago, el servicio de correo y el staging real todavía no están configurados. `PAYMENTS_LIVE_ENABLED=0` mantiene deshabilitado el inicio de pagos reales. La prueba de teléfono e impresora se hará con El Taller después de la prueba manual local.

## Comprobaciones

- Backend: desde `src/backend/`, `DJANGO_DEBUG=1 uv run python manage.py test` con PostgreSQL local configurado.
- Web: desde `src/web/`, `npm test`, `npm run typecheck` y `npm run build`.
- Móvil: desde `src/mobile/`, `npm run typecheck` y `npm test`.

Para configuración de despliegue, consultar [operaciones](docs/deployment-operations.md). Para el ensayo previo al primer evento, consultar [preparación del evento](docs/first-event-readiness.md). La implementación anterior está conservada en la rama `archive/development-pre-rebuild-2026-11-09`; ver [guía del legado](docs/legacy-reference.md).
