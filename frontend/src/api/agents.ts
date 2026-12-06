import { api } from './client'
import { streamApi, type AgentEvent } from './stream'
import type { TripDetail } from './trips'

export type PlanRequest = {
  destination: string
  num_days: number
  travelers: number
  budget: number
  interests: string
  start_date: string | null
  model?: string // model picker: an id from getModelChoices(); omit for the server's default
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

// --- Live progress (Step A7): same work as above, with the agent's steps streamed ---

export type PlanDone = { type: 'done'; trip: TripDetail }
export type ReviseDone = { type: 'done' } & RevisionResult

/** Plans a trip and reports each agent step through onEvent. Resolves with the saved trip. */
export function planTripStream(request: PlanRequest, onEvent: (event: AgentEvent) => void) {
  return streamApi<PlanDone>('/agents/plan/stream/', request, onEvent)
}

/** Owner only: changes part of a trip and reports each agent step through onEvent. */
export function reviseTripStream(tripId: number, instruction: string, onEvent: (event: AgentEvent) => void) {
  return streamApi<ReviseDone>(`/agents/trips/${tripId}/revise/stream/`, { instruction }, onEvent)
}

// --- AI usage and limits (Phase 3) ---

export type AiUsage = {
  limited: boolean // false for staff users and in stub mode (no limits)
  today: { plans: number; edits: number; cost: number } // cost = estimated US dollars, e.g. 0.0412
  hour: { plans: number; edits: number }
  limits: { plans_per_hour: number; edits_per_hour: number; daily_budget: number } // 0 = no limit
}

/** Today's AI use and what's left. Over a limit, plan and edit requests get a 429 with a friendly detail. */
export function getAiUsage() {
  return api<AiUsage>('/agents/usage/')
}

// --- Model picker ---

export type ModelChoice = {
  id: string // e.g. "gemini:gemini-3.6-flash" (sent back as PlanRequest.model)
  label: string // e.g. "gemini-3.6-flash · Google"
  model: string
  provider: string
  default: boolean
}

export type ModelChoices = { default: string; mode: 'ai' | 'stub'; models: ModelChoice[] }

/** The models users may pick on Plan a trip. Only these are accepted by the server. */
export function getModelChoices() {
  return api<ModelChoices>('/agents/models/')
}
