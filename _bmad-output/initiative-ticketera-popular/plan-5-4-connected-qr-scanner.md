---
status: pending-field-validation
story: "5.4"
date: 2026-11-26
---

# Story 5.4 — Connected QR Scanner

## Goal and acceptance

- An assigned worker signs in on a phone, chooses a door performance, and scans QR tickets. The Expo SDK 58 app calls the 5.2 admission command. The outcome remains visible beneath the camera until the worker explicitly chooses another scan.
- Admitted, duplicate, pending, invalid, wrong-performance and timeout outcomes have distinct text and screen-reader announcements. Duplicate purchaser details appear only after an authorized server result. Colors add emphasis but are not the sole signal.
- Offline or timed-out requests show `Sin confirmar`, keep the scanned code for a safe retry, and offer a web door desk route. A failed request never advances to an admitted state.
- During the later door rehearsal, measure a valid scan result under two seconds and check VoiceOver, TalkBack, dynamic type, and reduced motion on real devices.

## Implementation

- Scaffold `mobile/` from the official Expo SDK 58 blank TypeScript template. Use the SDK-aligned `expo-camera`, `expo-secure-store`, `expo-network`, and `expo-linking` packages. `CameraView` scans QR only; callback is disabled while a request or result is on screen. A separate button deliberately arms the next scan.
- Native sign-in uses `/api/v1/door/mobile-sign-in/`, returning a signed 12-hour bearer token stored in SecureStore. Bearer authentication is accepted only on door read/admission views and rechecks active user and assignment every request. The web desk keeps session authentication. Failed logins are limited per IP and username in Django cache; production must provide a shared cache across workers.
- API calls use an eight-second timeout and do not queue offline admissions. The mobile client does not parse or trust QR content beyond sending it as an opaque code. The backend authoritatively resolves it.
- The interface uses system font scaling, high-contrast semantic surface colors, accessibility labels/live regions and explicit announcements. No animation is required; reduced motion leaves the flow intact.

## Official sources

- [Expo SDK 58 reference](https://docs.expo.dev/versions/v58.0.0/) confirms React Native 0.88 and React 19.3 target.
- [Expo Camera](https://docs.expo.dev/versions/v58.0.0/sdk/camera/) documents `CameraView`, `barcodeScannerSettings`, `onBarcodeScanned`, and camera permissions.
- [Expo SecureStore](https://docs.expo.dev/versions/v58.0.0/sdk/securestore/) documents encrypted local token storage.
- [Expo Network](https://docs.expo.dev/versions/v58.0.0/sdk/network/) documents connectivity state.
- [React Native AccessibilityInfo](https://reactnative.dev/docs/accessibilityinfo) documents announcements and reduced-motion state.

## Verification and pending field work

- Test bearer expiry, inactive user, assignment revocation, login throttling and confinement to door routes; verify existing web session access.
- Typecheck Expo app and run its pure state/response tests. `expo-doctor` validates dependency alignment.
- Real phone scanning, screen-reader/dynamic-type inspection, and the two-second connected pilot measurement require the agreed manual rehearsal. No field result is claimed now.

Completed: `manage.py test door_access` on PostgreSQL (15/15), isolated SQLite (14 pass, one PostgreSQL race skip), `npm test` (3/3 response safety cases), `npm run typecheck`, `npx expo-doctor` (20/20), and Metro exports for Android and iOS. The mobile bearer is rejected after 12 hours, when the account is deactivated, or after a door assignment is revoked. Existing session-authenticated web desk requests still pass. Real device, assistive-technology and timing evidence remains pending.
