type StarRatingProps = {
  value: number
  onChange?: (value: number) => void // when given, the stars become clickable
  size?: 'sm' | 'lg'
}

/** Shows 1–5 stars. Read-only by default; pass onChange to let the user pick a rating. */
export function StarRating({ value, onChange, size = 'sm' }: StarRatingProps) {
  const textSize = size === 'lg' ? 'text-2xl' : 'text-base'

  return (
    <div className={`flex ${textSize}`} aria-label={`${value} out of 5 stars`}>
      {[1, 2, 3, 4, 5].map((star) => {
        const filled = star <= Math.round(value)
        const color = filled ? 'text-amber-400' : 'text-slate-300'
        return onChange ? (
          <button
            key={star}
            type="button"
            className={`${color} px-0.5 transition hover:scale-110`}
            onClick={() => onChange(star)}
            aria-label={`${star} star${star === 1 ? '' : 's'}`}
          >
            ★
          </button>
        ) : (
          <span key={star} className={color}>
            ★
          </span>
        )
      })}
    </div>
  )
}
