import type { Guide } from '../../api/guides'
import { EmptyState } from '../../components/common/EmptyState'
import { ErrorMessage } from '../../components/common/ErrorMessage'
import { Spinner } from '../../components/common/Spinner'
import { GuideCard } from '../../components/guides/GuideCard'
import { GuideUploadForm } from '../../components/guides/GuideUploadForm'
import { useGuideUpload } from '../../hooks/guides/useGuideUpload'
import { useGuides } from '../../hooks/guides/useGuides'

/** My Guides (Step A8b): upload travel guide PDFs the planner can search, see them, delete them. */
export function MyGuidesPage() {
  const { guides, loading, error, actionError, deletingId, addGuide, removeGuide } = useGuides()
  const upload = useGuideUpload(addGuide)

  function confirmDelete(guide: Guide) {
    const message = `Delete "${guide.title}"? The planner won't search it anymore. Trips that cite it keep their text.`
    if (window.confirm(message)) removeGuide(guide)
  }

  return (
    <section className="flex flex-col gap-6">
      <div>
        <h1 className="page-title">My Guides</h1>
        <p className="mt-1 text-muted">Travel guides the planner searches and cites when it plans your trips.</p>
      </div>

      <GuideUploadForm upload={upload} />
      <ErrorMessage message={actionError} />

      {loading ? (
        <Spinner label="Loading guides…" />
      ) : error ? (
        <ErrorMessage message={error} />
      ) : guides && guides.length > 0 ? (
        <div className="grid gap-4 md:grid-cols-2">
          {guides.map((guide) => (
            <GuideCard
              key={guide.id}
              guide={guide}
              deleting={deletingId === guide.id}
              onDelete={() => confirmDelete(guide)}
            />
          ))}
        </div>
      ) : (
        <EmptyState
          title="No guides yet"
          text="Upload a travel guide above. When you plan a trip to that place, the agent searches it for tips."
        />
      )}
    </section>
  )
}
