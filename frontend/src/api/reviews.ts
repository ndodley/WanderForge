import { api } from './client'

export type Review = {
  id: number
  username: string
  rating: number
  comment: string
  created_at: string
}

export function getReviews(tripId: number) {
  return api<Review[]>(`/trips/${tripId}/reviews/`)
}

/** Creates the user's review, or updates it if they already reviewed this trip. */
export function saveReview(tripId: number, rating: number, comment: string) {
  return api<Review>(`/trips/${tripId}/reviews/`, { method: 'POST', body: { rating, comment } })
}
