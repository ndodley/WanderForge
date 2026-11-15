import { Link } from 'react-router'
import { TripGrid } from '../../components/trips/TripGrid'
import { useMyTrips } from '../../hooks/trips/useMyTrips'

export function MyTripsPage() {
  const { data, loading, error } = useMyTrips()

  return (
    <section className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="page-title">My Trips</h1>
        <Link to="/plan" className="btn">
          + Plan a new trip
        </Link>
      </div>

      <TripGrid
        trips={data}
        loading={loading}
        error={error}
        empty={{
          title: 'No trips yet',
          text: 'Plan your first trip and it will show up here.',
          action: (
            <Link to="/plan" className="btn">
              Plan a trip
            </Link>
          ),
        }}
      />
    </section>
  )
}
