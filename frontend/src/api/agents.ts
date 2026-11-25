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

export type RevisionResult = {
  changed_days: number[] // e.g. [2]
  change_summary: string // e.g. "Day 2 now uses free walks and a market lunch, saving $85."
  trip: TripDetail
}

/** Owner only: asks the agent to change part of a saved trip, e.g. "Make day 2 cheaper". */
export function reviseTrip(tripId: number, instruction: string) {
  return api<RevisionResult>(`/agents/trips/${tripId}/revise/`, { method: 'POST', body: { instruction } })
}
