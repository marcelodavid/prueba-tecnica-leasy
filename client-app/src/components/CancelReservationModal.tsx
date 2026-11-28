import { useEffect, useRef, useState, type FormEvent } from 'react'
import { api, errorMessage, isStale, isUnauthorized, type Reservation } from '../api'

const REASON_MAX_LENGTH = 500

type Props = {
  token: string
  reservation: Reservation
  onCancelled: (reservation: Reservation) => void
  onClose: () => void
  onStale: () => void
  onUnauthorized: () => void
}

export function CancelReservationModal({
  token,
  reservation,
  onCancelled,
  onClose,
  onStale,
  onUnauthorized,
}: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const [reason, setReason] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    const dialog = dialogRef.current
    if (dialog && !dialog.open) {
      dialog.showModal()
    }
  }, [])

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setSubmitting(true)
    setError(null)
    try {
      onCancelled(await api.cancelReservation(token, reservation.id, reason))
    } catch (err) {
      if (isUnauthorized(err)) {
        onUnauthorized()
        return
      }
      setError(errorMessage(err))
      setSubmitting(false)
      if (isStale(err)) {
        // The reservation changed elsewhere: refresh the list behind the modal.
        onStale()
      }
    }
  }

  return (
    <dialog ref={dialogRef} onClose={onClose}>
      <form className="stack" onSubmit={handleSubmit}>
        <h2>Cancelar reserva · {reservation.room_name}</h2>
        <label>
          Motivo
          <textarea
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            maxLength={REASON_MAX_LENGTH}
            rows={4}
            required
            autoFocus
          />
        </label>
        {error && <p className="error">{error}</p>}
        <div className="actions">
          <button type="button" className="secondary" onClick={onClose} disabled={submitting}>
            Volver
          </button>
          <button type="submit" className="danger" disabled={submitting}>
            {submitting ? 'Cancelando…' : 'Confirmar cancelación'}
          </button>
        </div>
      </form>
    </dialog>
  )
}
