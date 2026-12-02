import { api } from './client'

export type TimeOfDay = 'morning' | 'afternoon' | 'evening'
export type Category = 'sightseeing' | 'food' | 'culture' | 'shopping' | 'nature' | 'nightlife' | 'other'

export type Activity = {
  id: number
  order: number
  time_of_day: TimeOfDay
  name: string
  description: string
  location: string
  category: Category
  estimated_cost: number
}

export type Day = {
  id: number
  day_number: number
  title: string
  notes: string
  weather: string // e.g. "Light rain, 4–9°C (39–48°F)"; empty if unknown
  activities: Activity[]
}

/** Shape returned by list endpoints (My Trips, Explore, Favorites). */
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

/** A guide the plan cites, e.g. "(Kyoto Wikivoyage, p. 11)" (Step A8b). */
export type TripSource = {
  title: string
  pages: number[]
  source_url: string
  license: string
}

/** Full trip with days and activities (Trip Detail). */
export type TripDetail = TripSummary & {
  start_date: string | null
  interests: string
  summary: string
  planned_with: string // AI model(s) that wrote the plan, e.g. "gpt-6-luna"; empty for stub/sample trips
  days: Day[]
  sources: TripSource[] // the owner's guides that the plan cites; empty if none
  updated_at: string
}

/** The logged-in user's own trips. */
export function getMyTrips() {
  return api<TripSummary[]>('/trips/')
}

/** Public trips from every user. */
export function getExploreTrips() {
  return api<TripSummary[]>('/trips/explore/')
}

/** Trips the user has favorited. */
export function getFavoriteTrips() {
  return api<TripSummary[]>('/trips/favorites/')
}

export function getTrip(id: number) {
  return api<TripDetail>(`/trips/${id}/`)
}

/** Owner only: e.g. { is_public: true } or { title: "New name" }. */
export function updateTrip(id: number, changes: Partial<Pick<TripDetail, 'title' | 'is_public'>>) {
  return api<TripDetail>(`/trips/${id}/`, { method: 'PATCH', body: changes })
}

/** Owner only. */
export function deleteTrip(id: number) {
  return api<void>(`/trips/${id}/`, { method: 'DELETE' })
}

/** Adds or removes the trip from favorites. Returns the new state. */
export function toggleFavorite(id: number) {
  return api<{ is_favorite: boolean }>(`/trips/${id}/favorite/`, { method: 'POST' })
}
