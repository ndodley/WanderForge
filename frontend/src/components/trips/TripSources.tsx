import type { TripSource } from '../../api/trips'
import { shortUrl } from '../../utils/format'

/** "Sources" on the Trip Detail page (Step A8b): the travel guides this plan cites. Hidden when there are none. */
export function TripSources({ sources }: { sources: TripSource[] }) {
  if (sources.length === 0) return null

  return (
    <section className="card flex flex-col gap-2">
      <h2 className="font-semibold text-ink">Sources</h2>
      <p className="text-sm text-muted">Parts of this plan come from these travel guides.</p>
      <ul className="flex flex-col gap-1 text-sm text-secondary">
        {sources.map((source) => (
          <li key={source.title}>
            <span className="font-medium text-ink">{source.title}</span> (p. {source.pages.join(', ')})
            {source.source_url && (
              <>
                {' · '}
                <a
                  href={source.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-brand hover:underline"
                >
                  {shortUrl(source.source_url)}
                </a>
              </>
            )}
            {source.license && ` · ${source.license}`}
          </li>
        ))}
      </ul>
    </section>
  )
}
