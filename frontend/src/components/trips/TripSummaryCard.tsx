/** The trip's summary text and interest tags. */
export function TripSummaryCard({ summary, interests }: { summary: string; interests: string }) {
  const tags = interests
    .split(',')
    .map((tag) => tag.trim())
    .filter(Boolean)

  return (
    <div className="card md:col-span-2">
      <h2 className="font-semibold text-ink">Summary</h2>
      <p className="mt-2 text-secondary">{summary || 'No summary.'}</p>
      {tags.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-2">
          {tags.map((tag) => (
            <span key={tag} className="rounded-full bg-brand-soft px-3 py-1 text-xs text-brand-strong">
              {tag}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}
