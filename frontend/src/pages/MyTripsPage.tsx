import { useEffect, useState } from 'react'
import { errorMessage } from '../api/errors'
import { getMyTrips, type TripSummary } from '../api/trips'

/** Placeholder for Step 7: proves authenticated API calls work by listing your trips. */
export function MyTripsPage() {
  const [trips, setTrips] = useState<TripSummary[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    getMyTrips()
      .then((data) => active && setTrips(data))
      .catch((err) => active && setError(errorMessage(err)))
    return () => {
      active = false
    }
  }, [])

  return (
    <section>
      <h1>My Trips</h1>
      {error && <p className="error">{error}</p>}
      {!trips && !error && <p className="muted">Loading…</p>}
      {trips?.length === 0 && <p className="muted">No trips yet. Planning comes in Step 7.</p>}

      <ul className="trip-list">
        {trips?.map((trip) => (
          <li key={trip.id} className="card">
            <strong>{trip.title}</strong>
            <span className="muted">
              {trip.destination} · {trip.num_days} days · {trip.travelers} traveler(s) · ${trip.total_cost} of $
              {trip.budget}
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}
