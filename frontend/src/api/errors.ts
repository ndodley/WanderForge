import { ApiError } from './client'

/** A friendly message for any error thrown by an API call. */
export function errorMessage(err: unknown): string {
  if (err instanceof ApiError) return err.message
  return 'Could not reach the server. Is Django running?'
}
