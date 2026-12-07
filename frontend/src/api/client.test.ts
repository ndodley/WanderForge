import { describe, expect, it } from 'vitest'
import { ApiError } from './client'
import { errorMessage, isLimitReached } from './errors'

describe('API error messages', () => {
  it('turns Django REST Framework errors into one readable message', () => {
    expect(new ApiError(429, { detail: "You've made 2 edits in the last hour." }).message).toBe(
      "You've made 2 edits in the last hour.",
    )
    expect(new ApiError(400, { destination: ['Please enter a place to visit.'] }).message).toBe(
      'destination: Please enter a place to visit.',
    )
    expect(new ApiError(400, { non_field_errors: ['Wrong email or password.'] }).message).toBe(
      'Wrong email or password.',
    )
    expect(new ApiError(500, undefined).message).toBe('Request failed (500)')
  })

  it('knows when a usage limit was reached', () => {
    expect(isLimitReached(new ApiError(429, { detail: 'Too many' }))).toBe(true)
    expect(isLimitReached(new ApiError(400, { detail: 'Bad input' }))).toBe(false)
    expect(isLimitReached(new Error('network'))).toBe(false)
  })

  it('has a friendly message when the server cannot be reached', () => {
    expect(errorMessage(new TypeError('Failed to fetch'))).toBe('Could not reach the server. Is Django running?')
  })
})
