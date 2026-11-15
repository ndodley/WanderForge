type TripActionsProps = {
  isOwner: boolean
  isFavorite: boolean
  isPublic: boolean
  busy: boolean
  onToggleFavorite: () => void
  onToggleVisibility: () => void
  onDelete: () => void
}

/** Buttons on the Trip Detail page. Owners also see Make public/private and Delete. */
export function TripActions(props: TripActionsProps) {
  const { isOwner, isFavorite, isPublic, busy, onToggleFavorite, onToggleVisibility, onDelete } = props

  return (
    <div className="flex flex-wrap gap-2">
      <button className="btn-outline" onClick={onToggleFavorite} disabled={busy}>
        <span className={isFavorite ? 'text-red-500' : ''}>{isFavorite ? '♥' : '♡'}</span>
        {isFavorite ? 'Favorited' : 'Favorite'}
      </button>
      {isOwner && (
        <>
          <button className="btn-outline" onClick={onToggleVisibility} disabled={busy}>
            {isPublic ? '🔒 Make private' : '🌍 Make public'}
          </button>
          <button className="btn-danger" onClick={onDelete} disabled={busy}>
            Delete
          </button>
        </>
      )}
    </div>
  )
}
