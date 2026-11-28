import { useCallback, useEffect, useState } from 'react'
import { api, errorMessage, isUnauthorized, type Reservation } from '../api'
import { CancelReservationModal } from './CancelReservationModal'
import { ReservationCard } from './ReservationCard'

type Props = {
  token: string
  onLogout: () => void
}

export function ReservationsPage({ token, onLogout }: Props) {
  const [reservations, setReservations] = useState<Reservation[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [cancelling, setCancelling] = useState<Reservation | null>(null)

  const loadReservations = useCallback(() => {
    api
      .listReservations(token)
      .then(setReservations)
      .catch((err) => (isUnauthorized(err) ? onLogout() : setError(errorMessage(err))))
      .finally(() => setLoading(false))
  }, [token, onLogout])

  useEffect(() => {
    loadReservations()
  }, [loadReservations])

  function handleCancelled(updated: Reservation) {
    setReservations((current) => current.map((r) => (r.id === updated.id ? updated : r)))
    setCancelling(null)
  }

  return (
    <main className="container">
      <header className="topbar">
        <h1>Mis reservas</h1>
        <button className="secondary" onClick={onLogout}>
          Cerrar sesión
        </button>
      </header>

      {loading && <p>Cargando reservas…</p>}
      {error && <p className="error">{error}</p>}
      {!loading && !error && reservations.length === 0 && <p>No tienes reservas.</p>}

      <div className="stack">
        {reservations.map((reservation) => (
          <ReservationCard
            key={reservation.id}
            reservation={reservation}
            onCancel={() => setCancelling(reservation)}
          />
        ))}
      </div>

      {cancelling && (
        <CancelReservationModal
          token={token}
          reservation={cancelling}
          onCancelled={handleCancelled}
          onClose={() => setCancelling(null)}
          onStale={loadReservations}
          onUnauthorized={onLogout}
        />
      )}
    </main>
  )
}
