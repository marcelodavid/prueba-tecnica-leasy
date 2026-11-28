# Decisiones

## Matriz de estados

| Estado actual | Confirmar (staff, `change_reservation`) | Poner en espera (staff, `hold_reservation`) | Cancelar (cliente dueño) |
|---|---|---|---|
| `requested` | ✅ → `confirmed` | ✅ → `on_hold` | ✅ → `cancelled` |
| `confirmed` | ❌ | ✅ → `on_hold` | ✅ → `cancelled` |
| `on_hold` | ❌ | ❌ | ✅ → `cancelled` |
| `cancelled` | ❌ | ❌ | ❌ |

Para poner en espera y para cancelar exigí además que la reserva no haya
comenzado (`starts_at > now`). Confirmar lo dejé como estaba en el starter.

Las reglas están en `ReservationLifecycleService` (`src/reservations/services.py`)
y los estados permitidos en `src/reservations/constants.py`.

### Ejemplos

| Caso | Quién / acción | Resultado |
|---|---|---|
| Reserva de Alice en Room A (`requested`, en 2 días); el pago no se acreditó | `manager` la pone en espera con el motivo "Pago pendiente" | `on_hold`; el detalle muestra el motivo y el listado el nuevo estado |
| La misma reserva | `operator` hace POST directo a `/hold/` | 403: tiene `change_reservation` pero no `hold_reservation` |
| Reserva de Alice en Room B (`confirmed`, en 4 días); la sala tiene un problema | `manager` la pone en espera | `on_hold`: una reserva confirmada también se puede pausar |
| Reserva de Alice en espera | Alice la cancela desde la app con "Cambio de planes" | 200 → `cancelled`; Alice solo vio "En revisión por el equipo", nunca el `hold_reason` |
| Reserva de Bob en Room A | Alice llama a `/cancel` con el id de esa reserva | 404 `reservation_not_found`, igual que un id inexistente |
| Reserva ya cancelada | Alice intenta cancelarla otra vez | 409 `reservation_invalid_transition` |
| Reserva que empezó hace 10 min | Alice intenta cancelarla, o `manager` ponerla en espera | API: 409 `reservation_already_started`. Backoffice: el formulario no aparece y un POST directo muestra "La reserva ya comenzó; no puede ponerse en espera." |
| Reserva en espera | `manager` intenta confirmarla | Mensaje "Solo las reservas solicitadas pueden confirmarse.", sin 500 |

## 1. ON_HOLD solo desde reservas vivas (`requested`, `confirmed`)

Entiendo ON_HOLD como una pausa operativa sobre una reserva que todavía puede
ocurrir, por eso lo limité a `requested` y `confirmed`. Incluí `confirmed` a
propósito: después de confirmar pueden aparecer problemas (un pago que no se
acreditó, una sala que queda inutilizable) y el equipo necesita frenar la
reserva sin cancelarla. Lo traté como una acción de supervisión separada de
confirmar: `hold_reservation` es un permiso distinto de `change_reservation`,
así que alguien puede editar y confirmar sin poder poner en espera.

- `cancelled` es terminal: no tiene sentido pausar algo que ya no va a ocurrir.
- Rechazo `on_hold → on_hold` como transición inválida. Sobrescribir el motivo
  sin avisar haría perder el motivo original.
- No implementé la salida de ON_HOLD (reanudar) porque no está en el alcance;
  hoy la única salida es que el cliente cancele. Si hiciera falta, agregaría
  `on_hold` a los estados que acepta `confirm_reservation`, o una acción
  "Reanudar" que vuelva al estado previo, y definiría qué permiso puede liberar
  el hold.
- El permiso lo valido en la vista con `permission_required`, no solo ocultando
  el formulario, y el motivo obligatorio lo valida el servicio.

## 2. Cancelación del cliente: dueño, estados y errores estables

- Permití cancelar desde `requested`, `confirmed` y `on_hold`. Una reserva en
  espera sigue siendo del cliente y no quise impedirle desistir mientras el
  equipo la revisa. Al cliente solo le muestro "En revisión por el equipo": el
  `hold_reason` es una nota interna y no lo expongo en el API.
- La propiedad la resuelvo en la misma consulta (`get(pk=..., customer_id=...)`).
  Una reserva ajena responde `404 reservation_not_found`, igual que una
  inexistente (lo explico en la alternativa descartada).
- Mantuve el formato problem del starter y su único `handle_app_error`. Solo
  agregué un mapa por `code` para responder 404 y 409 donde corresponde; el
  resto sigue con el 400 por familia. Los errores de validación del request
  (422) salen en el mismo formato con `code: "validation_error"`. Así el cliente
  decide qué mostrar según `code`, nunca según el texto.

## 3. Regla de `starts_at`: nada después de que la reserva comienza

El starter no tenía esta regla y sin ella se podía cancelar o pausar una
reserva en curso o que ya pasó. La puse en `Reservation.has_started` para que
hold y cancelación compartan la misma regla y el mismo error
(`reservation_already_started`); el detalle del backoffice también la usa para
no ofrecer el hold en una reserva iniciada. Decidí que se pueda cancelar hasta
el último momento: una ventana mínima o una penalidad por cancelación tardía
son reglas comerciales que el starter no modela, y no quise inventarlas.

## Alternativa descartada: responder 403 a reservas ajenas

Consideré distinguir "no existe" (404) de "existe pero no es tuya" (403). El
error sería más preciso, pero permite enumerar IDs: un cliente podría confirmar
que una reserva ajena existe. Preferí un 404 único que sale del propio filtro de
la consulta (`customer_id`) y no de un `if` posterior, así no hay ningún camino
de código en el que la reserva ajena llegue a cargarse. El costo es un mensaje
menos específico, en un caso que un cliente legítimo no puede provocar desde la
app.

## Notas adicionales

- **SQLite:** lo mantuve porque el assessment lo permite. En Docker el archivo
  vive en un volumen nombrado, fuera de la imagen, con un solo contenedor de
  backend. Pasar a PostgreSQL solo cambia `DATABASES` y suma un servicio al compose.
- **Imágenes base fijadas por digest:** fijé las imágenes base por digest
  (`tag@sha256:...`, dejando el tag por legibilidad) para que el build sea
  reproducible aunque el tag se republique. El costo es que los parches de
  seguridad de la base ya no llegan solos; en un repo con CI lo resolvería con
  un job de Dependabot o Renovate que abra PRs al actualizar el digest. Ese job
  queda fuera del alcance de esta prueba.
- **Admin de Django:** lo dejé como en el starter. Ahí se puede editar `status`
  directamente y saltarse las reglas del servicio, pero eso ya pasaba con
  confirmar y cancelar, y la feature se pidió para el backoffice, donde el
  permiso sí se valida en la vista. Para cerrarlo dejaría `status` de solo
  lectura en el admin y expondría las transiciones como admin actions que
  llamen a `ReservationLifecycleService`.
- **Tests:** prioricé tests de alto nivel (vistas del backoffice y endpoints del
  API con el test client) sobre muchos unit tests. En el servicio está la matriz
  parametrizada de hold; las reglas de cancelación las pruebo a través del API.
  Ante un fallo el diagnóstico es menos puntual, pero los tests cubren el
  comportamiento real (permiso, persistencia, render y formato de error) y no se
  rompen con refactors internos.
- **Uso de IA:** usé Claude como asistente para acelerar la implementación,
  escribir tests y revisar el código. El alcance, las reglas de negocio y los
  trade-offs de este documento los definí yo, y revisé cada cambio antes de
  integrarlo.
