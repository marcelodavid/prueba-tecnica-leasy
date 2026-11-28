# Mini app cliente

React + TypeScript + Vite. Permite que un cliente:

- haga login (`POST /api/v1/auth/login`)
- vea sus reservas (`GET /api/v1/reservations/`)
- cancele una reserva con motivo (`POST /api/v1/reservations/{id}/cancel`)

## Correr en local

Con el backend levantado en `http://127.0.0.1:8000` (ver README raíz):

```bash
cd client-app
npm ci
npm run dev
```

Abrir <http://localhost:5173> e ingresar con `alice@example.com` / `demo1234`.

Vite hace proxy de `/api` al backend, así que la app y el API comparten origen
y no hace falta configurar CORS. En Docker, nginx cumple el mismo rol.

## Estructura

- `src/api.ts`: cliente HTTP, tipos y traducción de `code` del API a mensajes.
- `src/App.tsx`: sesión (token en `sessionStorage`).
- `src/components/`: login, listado, tarjeta de reserva y modal de cancelación.

Un `401` del API cierra la sesión; el resto de errores se muestra según su
`code` estable.
