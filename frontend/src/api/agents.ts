import { api } from './client'
import type { TripDetail } from './trips'

export type PlanRequest = {
  destination: string
  num_days: number
  travelers: number
  budget: number
  interests: string
  start_date: string | null
}

/** Asks the planner agent for an itinerary. Django saves it and returns the new trip. */
export function planTrip(request: PlanRequest) {
  return api<TripDetail>('/agents/plan/', { method: 'POST', body: request })
}
