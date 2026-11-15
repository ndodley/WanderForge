import { api } from './client'

export type TripSummary = {
  id: number
  title: string
  destination: string
  num_days: number
  travelers: number
  budget: number
  total_cost: number
  is_public: boolean
  owner_username: string
  avg_rating: number | null
  is_favorite: boolean
  created_at: string
}

/** The logged-in user's own trips. */
export function getMyTrips() {
  return api<TripSummary[]>('/trips/')
}
