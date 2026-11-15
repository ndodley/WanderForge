import type { ReactNode } from 'react'
import type { TripSummary } from '../../api/trips'
import { EmptyState } from '../common/EmptyState'
import { ErrorMessage } from '../common/ErrorMessage'
import { Spinner } from '../common/Spinner'
import { TripCard } from './TripCard'

type TripGridProps = {
  trips: TripSummary[] | null
  loading: boolean
  error: string
  showOwner?: boolean
  empty: { title: string; text: string; action?: ReactNode }
}

/** Handles the loading, error, empty and list states for any list of trips. */
export function TripGrid({ trips, loading, error, showOwner, empty }: TripGridProps) {
  if (loading) return <Spinner label="Loading trips…" />
  if (error) return <ErrorMessage message={error} />
  if (!trips || trips.length === 0) return <EmptyState {...empty} />

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {trips.map((trip) => (
        <TripCard key={trip.id} trip={trip} showOwner={showOwner} />
      ))}
    </div>
  )
}
