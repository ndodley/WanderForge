import type { Review } from '../../api/reviews'
import { formatDate } from '../../utils/format'
import { StarRating } from '../common/StarRating'

/** All reviews for a trip. */
export function ReviewList({ reviews }: { reviews: Review[] }) {
  if (reviews.length === 0) return <p className="text-slate-500">No reviews yet.</p>

  return (
    <div className="flex flex-col gap-3">
      {reviews.map((review) => (
        <div key={review.id} className="card">
          <div className="flex items-center justify-between">
            <span className="font-medium text-slate-900">{review.username}</span>
            <StarRating value={review.rating} />
          </div>
          {review.comment && <p className="mt-2 text-slate-600">{review.comment}</p>}
          <p className="mt-2 text-xs text-slate-400">{formatDate(review.created_at)}</p>
        </div>
      ))}
    </div>
  )
}
