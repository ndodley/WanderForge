import type { Review } from '../../api/reviews'
import { useReviewForm } from '../../hooks/reviews/useReviewForm'
import { ErrorMessage } from '../common/ErrorMessage'
import { StarRating } from '../common/StarRating'

type ReviewFormProps = {
  existing?: Review
  onSave: (rating: number, comment: string) => Promise<void>
}

/** Star rating + comment form. Shows "Update" when the user already reviewed the trip. */
export function ReviewForm({ existing, onSave }: ReviewFormProps) {
  const { rating, setRating, comment, setComment, saving, error, saved, handleSubmit } = useReviewForm(
    existing,
    onSave,
  )

  return (
    <form onSubmit={handleSubmit} className="card flex flex-col gap-3">
      <h3 className="font-semibold text-slate-900">{existing ? 'Update your review' : 'Leave a review'}</h3>
      <StarRating value={rating} onChange={setRating} size="lg" />
      <textarea
        className="input min-h-24"
        placeholder="What did you think of this itinerary? (optional)"
        value={comment}
        onChange={(e) => setComment(e.target.value)}
      />
      <ErrorMessage message={error} />
      {saved && <p className="text-sm text-teal-700">Thanks! Your review was saved.</p>}
      <button className="btn self-start" type="submit" disabled={saving}>
        {saving ? 'Saving…' : existing ? 'Update review' : 'Post review'}
      </button>
    </form>
  )
}
