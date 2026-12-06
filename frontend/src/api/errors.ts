import { ApiError } from './client'

/** A friendly message for any error thrown by an API call. */
export function errorMessage(err: unknown): string {
  if (err instanceof ApiError) return err.message
  return 'Could not reach the server. Is Django running?'
}

/** True when the server refused because a usage limit was reached (429 Too Many Requests, Phase 3). */
export function isLimitReached(err: unknown): boolean {
  return err instanceof ApiError && err.status === 429
}
