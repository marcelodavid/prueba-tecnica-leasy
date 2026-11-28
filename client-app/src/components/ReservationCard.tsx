import type { Reservation, ReservationStatus } from '../api'

const STATUS_LABELS: Record<ReservationStatus, string> = {
  requested: 'Solicitada',
  confirmed: 'Confirmada',
  on_hold: 'En espera',
  cancelled: 'Cancelada',
}

// Mirrors the backend rule for a nicer UX; the API remains the source of truth.
const CANCELLABLE_STATUSES: ReservationStatus[] = ['requested', 'confirmed', 'on_hold']

function canCancel(reservation: Reservation): boolean {
  return (
    CANCELLABLE_STATUSES.includes(reservation.status) &&
    new Date(reservation.starts_at) > new Date()
  )
}

function formatDate(value: string): string {
  return new Date(value).toLocaleString('es-PE', { dateStyle: 'medium', timeStyle: 'short' })
}

type Props = {
  reservation: Reservation
  onCancel: () => void
}

export function ReservationCard({ reservation, onCancel }: Props) {
  return (
    <article className="card">
      <div className="topbar">
        <h2>{reservation.room_name}</h2>
        <span className={`badge badge-${reservation.status}`}>
          {STATUS_LABELS[reservation.status] ?? reservation.status}
        </span>
      </div>
      <p className="muted">
        {formatDate(reservation.starts_at)} – {formatDate(reservation.ends_at)}
      </p>
      {reservation.status === 'on_hold' && <p className="muted">En revisión por el equipo.</p>}
      {reservation.cancel_reason && (
        <p className="muted">Motivo de cancelación: {reservation.cancel_reason}</p>
      )}
      {canCancel(reservation) && (
        <button className="danger" onClick={onCancel}>
          Cancelar reserva
        </button>
      )}
    </article>
  )
}
