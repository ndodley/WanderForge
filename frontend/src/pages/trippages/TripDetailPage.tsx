import { Link, useParams } from 'react-router'
import { ErrorMessage } from '../../components/common/ErrorMessage'
import { Spinner } from '../../components/common/Spinner'
import { ReviewForm } from '../../components/reviews/ReviewForm'
import { ReviewList } from '../../components/reviews/ReviewList'
import { BudgetCard } from '../../components/trips/BudgetCard'
import { DayCard } from '../../components/trips/DayCard'
import { ReviseTripPanel } from '../../components/trips/ReviseTripPanel'
import { TripActions } from '../../components/trips/TripActions'
import { TripSources } from '../../components/trips/TripSources'
import { TripSummaryCard } from '../../components/trips/TripSummaryCard'
import { useReviews } from '../../hooks/reviews/useReviews'
import { useReviseTrip } from '../../hooks/trips/useReviseTrip'
import { useTripDetail } from '../../hooks/trips/useTripDetail'
import { formatDate, plural, tripDayDate } from '../../utils/format'

export function TripDetailPage() {
  const tripId = Number(useParams().id)
  const detail = useTripDetail(tripId)
  // After a review is saved, reload the trip so the average rating updates.
  const { reviews, myReview, submitReview } = useReviews(tripId, detail.refreshTrip)
  // Follow-up edits (owner only): after the agent changes some days, reload the trip.
  const revise = useReviseTrip(tripId, detail.refreshTrip)

  const { trip, loading, error, isOwner } = detail
  if (loading) return <Spinner label="Loading trip…" />
  if (error || !trip) return <ErrorMessage message={error || 'Trip not found.'} />

  const title = trip.title
  function confirmDelete() {
    if (window.confirm(`Delete "${title}"? This can't be undone.`)) detail.handleDelete()
  }

  return (
    <article className="flex flex-col gap-8">
      {/* Header */}
      <header className="flex flex-col gap-4">
        <Link to={isOwner ? '/my-trips' : '/explore'} className="text-sm text-brand">
          ← Back to {isOwner ? 'My Trips' : 'Explore'}
        </Link>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="page-title">{trip.title}</h1>
            <p className="mt-1 text-muted">
              📍 {trip.destination} · {plural(trip.num_days, 'day')} · {plural(trip.travelers, 'traveler')}
              {trip.start_date && ` · starts ${formatDate(trip.start_date)}`}
              {!isOwner && ` · by ${trip.owner_username}`}
            </p>
            {trip.planned_with && <p className="mt-1 text-sm text-faint">Planned with {trip.planned_with}</p>}
          </div>
          <TripActions
            isOwner={isOwner}
            isFavorite={trip.is_favorite}
            isPublic={trip.is_public}
            busy={detail.busy}
            onToggleFavorite={detail.handleToggleFavorite}
            onToggleVisibility={detail.handleToggleVisibility}
            onDelete={confirmDelete}
          />
        </div>
        <ErrorMessage message={detail.actionError} />
      </header>

      {/* Summary and budget */}
      <section className="grid gap-4 md:grid-cols-3">
        <TripSummaryCard summary={trip.summary} interests={trip.interests} />
        <BudgetCard totalCost={trip.total_cost} budget={trip.budget} isPublic={trip.is_public} />
      </section>

      {/* Follow-up edits: only the owner can ask the agent to change the trip */}
      {isOwner && <ReviseTripPanel numDays={trip.num_days} revise={revise} />}

      {/* Itinerary */}
      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-semibold text-ink">Itinerary</h2>
        {trip.days.map((day) => (
          <DayCard
            key={day.id}
            day={day}
            date={tripDayDate(trip.start_date, day.day_number)}
            updated={revise.result?.changedDays.includes(day.day_number) ?? false}
          />
        ))}
      </section>

      {/* Guides the plan cites (Step A8b) */}
      <TripSources sources={trip.sources} />

      {/* Reviews: owners can't review their own trip */}
      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-semibold text-ink">
          Reviews {trip.avg_rating !== null && <span className="text-base text-muted">· ★ {trip.avg_rating}</span>}
        </h2>
        {!isOwner && <ReviewForm key={myReview?.id ?? 'new'} existing={myReview} onSave={submitReview} />}
        {reviews && <ReviewList reviews={reviews} />}
      </section>
    </article>
  )
}
