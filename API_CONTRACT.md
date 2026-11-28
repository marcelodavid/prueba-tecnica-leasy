# Contrato base del API cliente

Base URL local:

- `http://127.0.0.1:8000/api/v1`

## Auth

### `POST /auth/login`

Request:

```json
{
  "email": "alice@example.com",
  "password": "demo1234"
}
```

Response `200`:

```json
{
  "access_token": "jwt-token",
  "token_type": "bearer"
}
```

### `GET /auth/me`

Header:

```text
Authorization: Bearer <token>
```

Response `200`:

```json
{
  "id": "uuid",
  "email": "alice@example.com",
  "display_name": "Alice Stone"
}
```

## Reservations

### `GET /reservations/`

Header:

```text
Authorization: Bearer <token>
```

Response `200`:

```json
[
  {
    "id": "uuid",
    "room_name": "Room A",
    "status": "requested",
    "starts_at": "2026-04-20T15:00:00-05:00",
    "ends_at": "2026-04-20T17:00:00-05:00",
    "cancel_reason": null
  }
]
```

`status` puede ser `requested`, `confirmed`, `on_hold` o `cancelled`.
`hold_reason` es interno del backoffice y no se expone al cliente.

### `POST /reservations/{reservation_id}/cancel`

Header:

```text
Authorization: Bearer <token>
```

Request:

```json
{
  "reason": "Cambio de planes"
}
```

`reason` es obligatorio (se recortan espacios) y admite hasta 500 caracteres.

Response `200`: la reserva actualizada, con la misma forma que un item de
`GET /reservations/`.

```json
{
  "id": "uuid",
  "room_name": "Room A",
  "status": "cancelled",
  "starts_at": "2026-04-20T15:00:00-05:00",
  "ends_at": "2026-04-20T17:00:00-05:00",
  "cancel_reason": "Cambio de planes"
}
```

Errores (formato de la sección "Error format"):

| HTTP | `code` | Cuándo |
|---:|---|---|
| 400 | `reservation_reason_required` | `reason` ausente, `null` o vacío |
| 401 | `auth_invalid_token` | Token inválido o expirado |
| 404 | `reservation_not_found` | La reserva no existe o pertenece a otro cliente |
| 409 | `reservation_invalid_transition` | El estado no es `requested`, `confirmed` ni `on_hold` |
| 409 | `reservation_already_started` | La reserva ya comenzó (`starts_at <= now`) |
| 422 | `validation_error` | Request inválido: `reason` no es texto o supera 500 caracteres, o `reservation_id` no es UUID. `errors` lista cada campo (`loc`, `msg`, `type`) |

## Error format

Los errores de dominio y auth deben mantenerse en este formato:

```json
{
  "type": "urn:assessment:problem:auth_invalid_credentials",
  "title": "Authentication Failed",
  "status": 401,
  "detail": "Invalid email or password.",
  "code": "auth_invalid_credentials",
  "instance": "/api/v1/auth/login",
  "errors": null
}
```

El endpoint de cancelación sigue este mismo contrato. Los errores de validación
del request en cualquier endpoint también usan este formato, con
`code: "validation_error"` (422) y el detalle por campo en `errors`.
