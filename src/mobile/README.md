# Ticketera Popular Puerta

App de escaneo conectada, creada con Expo SDK 58. Copiá `.env.example` a `.env` y configurá las direcciones accesibles desde el teléfono. La API debe usar HTTPS fuera del desarrollo local. Nunca pongas claves privadas en variables `EXPO_PUBLIC_*`.

```sh
npm install
npm start
```

Una persona con cuenta activa y asignación de puerta inicia sesión en la app. El token móvil dura 12 horas y se guarda en SecureStore. La cámara lee un QR por vez; la siguiente lectura requiere tocar **Escanear otra entrada**. Si la red falla, **Reintentar este código** consulta de nuevo el mismo token y el servidor devuelve el resultado idempotente.

Para probar en un teléfono físico, configurá una URL de API que el teléfono pueda alcanzar. El backend valida la asignación en cada lectura y admisión. La mesa web manual se abre con `EXPO_PUBLIC_WEB_BASE_URL`.

Antes de usar con público real, configurar un caché compartido en el backend para que el límite de intentos de inicio de sesión cubra todos los procesos. La prueba de puerta con teléfono, VoiceOver/TalkBack, texto ampliado, movimiento reducido y latencia de dos segundos se hará cuando haya dispositivo y personal disponible.
