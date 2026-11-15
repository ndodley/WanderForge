import { useCallback } from 'react'
import { getReviews, saveReview } from '../../api/reviews'
import { useAuth } from '../../auth/useAuth'
import { useApi } from '../useApi'

/** Loads a trip's reviews, finds the user's own review, and saves new or updated reviews. */
export function useReviews(tripId: number, onSaved?: () => Promise<void> | void) {
  const { user } = useAuth()
  const load = useCallback(() => getReviews(tripId), [tripId])
  const { data: reviews, loading, error, reload } = useApi(load)

  const myReview = reviews?.find((review) => review.username === user?.username)

  async function submitReview(rating: number, comment: string) {
    await saveReview(tripId, rating, comment)
    reload()
    await onSaved?.()
  }

  return { reviews, loading, error, myReview, submitReview }
}
