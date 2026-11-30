import { Link } from 'react-router'
import type { TripSummary } from '../../api/trips'
import { formatMoney, plural } from '../../utils/format'
import { StarRating } from '../common/StarRating'

/** Clickable summary card used on My Trips, Explore and Favorites. */
export function TripCard({ trip, showOwner = false }: { trip: TripSummary; showOwner?: boolean }) {
  const overBudget = trip.total_cost > trip.budget

  return (
    <Link
      to={`/trips/${trip.id}`}
      className="card flex flex-col gap-3 transition hover:-translate-y-0.5 hover:border-brand-edge-strong hover:shadow-md"
    >
      <div className="flex items-start justify-between gap-2">
        <h3 className="font-semibold text-ink">{trip.title}</h3>
        {trip.is_favorite && (
          <span className="text-red-500" aria-label="Favorite">
            ♥
          </span>
        )}
      </div>

      <p className="text-sm text-muted">
        📍 {trip.destination} · {plural(trip.num_days, 'day')} · {plural(trip.travelers, 'traveler')}
      </p>

      <p className="text-sm">
        <span className={overBudget ? 'font-medium text-red-600 dark:text-red-400' : 'font-medium text-brand'}>
          {formatMoney(trip.total_cost)}
        </span>
        <span className="text-muted"> of {formatMoney(trip.budget)} budget</span>
      </p>

      <div className="mt-auto flex items-center justify-between text-sm text-muted">
        {trip.avg_rating !== null ? (
          <span className="flex items-center gap-1">
            <StarRating value={trip.avg_rating} /> {trip.avg_rating}
          </span>
        ) : (
          <span>No reviews yet</span>
        )}
        {showOwner ? (
          <span>by {trip.owner_username}</span>
        ) : (
          <span className={trip.is_public ? 'text-brand' : ''}>{trip.is_public ? 'Public' : 'Private'}</span>
        )}
      </div>
    </Link>
  )
}
