export type ReservationStatus = 'requested' | 'confirmed' | 'on_hold' | 'cancelled'

export interface Reservation {
  id: string
  room_name: string
  status: ReservationStatus
  starts_at: string
  ends_at: string
  cancel_reason: string | null
}

export class ApiError extends Error {
  readonly status: number
  readonly code: string | null

  constructor(status: number, code: string | null, detail: string) {
    super(detail)
    this.status = status
    this.code = code
  }
}

const API_BASE = '/api/v1'

async function request<T>(
  path: string,
  { method = 'GET', token, body }: { method?: string; token?: string; body?: unknown } = {},
): Promise<T> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const data = await response.json().catch(() => null)

  if (!response.ok) {
    // Domain and auth errors follow the API problem format: { code, detail, ... }.
    throw new ApiError(response.status, data?.code ?? null, data?.detail ?? response.statusText)
  }
  return data as T
}

export const api = {
  login: (email: string, password: string) =>
    request<{ access_token: string }>('/auth/login', {
      method: 'POST',
      body: { email, password },
    }),

  listReservations: (token: string) => request<Reservation[]>('/reservations/', { token }),

  cancelReservation: (token: string, reservationId: string, reason: string) =>
    request<Reservation>(`/reservations/${reservationId}/cancel`, {
      method: 'POST',
      token,
      body: { reason },
    }),
}

const ERROR_MESSAGES: Record<string, string> = {
  auth_invalid_credentials: 'Correo o contraseña incorrectos.',
  reservation_reason_required: 'Debes indicar un motivo de cancelación.',
  reservation_not_found: 'La reserva ya no está disponible.',
  reservation_invalid_transition: 'Esta reserva ya no se puede cancelar.',
  reservation_already_started: 'La reserva ya comenzó, no se puede cancelar.',
}

export function isUnauthorized(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401
}

// 404/409: the reservation no longer exists for this customer or changed state.
export function isStale(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 404 || error.status === 409)
}

export function errorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return 'No se pudo conectar con el servidor.'
  }
  return (error.code && ERROR_MESSAGES[error.code]) || 'Ocurrió un error inesperado. Inténtalo de nuevo.'
}
