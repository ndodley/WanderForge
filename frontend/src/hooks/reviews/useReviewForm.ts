import { useState, type FormEvent } from 'react'
import { errorMessage } from '../../api/errors'
import type { Review } from '../../api/reviews'

/** State and submit logic for the review form. Starts with the user's existing review, if any. */
export function useReviewForm(existing: Review | undefined, onSave: (rating: number, comment: string) => Promise<void>) {
  const [rating, setRating] = useState(existing?.rating ?? 0)
  const [comment, setComment] = useState(existing?.comment ?? '')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState(false)

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    if (rating === 0) {
      setError('Pick a rating from 1 to 5 stars.')
      return
    }
    setSaving(true)
    setError('')
    setSaved(false)
    try {
      await onSave(rating, comment)
      setSaved(true)
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return { rating, setRating, comment, setComment, saving, error, saved, handleSubmit }
}
