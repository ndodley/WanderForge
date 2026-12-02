import type { Guide } from '../../api/guides'
import { formatDate, plural, shortUrl } from '../../utils/format'

type GuideCardProps = {
  guide: Guide
  deleting: boolean
  onDelete: () => void
}

/** One guide on My Guides: what it is, how much the agent can search, where it came from. */
export function GuideCard({ guide, deleting, onDelete }: GuideCardProps) {
  return (
    <article className="card flex flex-col gap-3">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="font-semibold text-ink">{guide.title}</h3>
          <p className="text-sm text-muted">
            {guide.destination && `📍 ${guide.destination} · `}
            {plural(guide.page_count, 'page')} · {plural(guide.chunk_count, 'passage')}
          </p>
        </div>
        <button className="btn-danger shrink-0 px-3 py-1.5 text-sm" onClick={onDelete} disabled={deleting}>
          {deleting ? 'Deleting…' : 'Delete'}
        </button>
      </div>

      <p className="text-sm text-secondary">
        {guide.source_url ? (
          <a href={guide.source_url} target="_blank" rel="noopener noreferrer" className="text-brand hover:underline">
            {shortUrl(guide.source_url)}
          </a>
        ) : (
          <span className="text-faint">No source link</span>
        )}
        {guide.license && ` · ${guide.license}`}
      </p>
      <p className="text-xs text-faint">
        {guide.file_name} · added {formatDate(guide.created_at)}
      </p>
    </article>
  )
}
