import { LICENSE_OPTIONS, MAX_UPLOAD_MB, OTHER_LICENSE, type GuideUploadState } from '../../hooks/guides/useGuideUpload'
import { plural } from '../../utils/format'
import { ErrorMessage } from '../common/ErrorMessage'

/** "Add a guide" card on My Guides (Step A8b): a PDF plus optional title, destination, source and license. */
export function GuideUploadForm({ upload }: { upload: GuideUploadState }) {
  const { uploading, error, uploaded, handleSubmit } = upload

  return (
    <section className="card flex flex-col gap-4">
      <div>
        <h2 className="text-lg font-semibold text-ink">Add a guide</h2>
        <p className="text-sm text-muted">
          A PDF up to {MAX_UPLOAD_MB} MB. The planner searches it when you plan a trip and cites pages like "(Kyoto
          Wikivoyage, p. 11)".
        </p>
      </div>

      {uploaded && (
        <p className="rounded-lg border border-brand-edge bg-brand-soft px-4 py-3 text-sm text-brand-strong">
          ✓ Added "{uploaded.title}": {plural(uploaded.page_count, 'page')} →{' '}
          {plural(uploaded.chunk_count, 'searchable passage')}.
        </p>
      )}
      <ErrorMessage message={error} />

      <form key={upload.formKey} onSubmit={handleSubmit} className="flex flex-col gap-4">
        <label className="label">
          PDF file
          <input
            className="input file:mr-3 file:rounded-md file:border-0 file:bg-brand-soft file:px-3 file:py-1 file:font-medium file:text-brand-strong file:transition hover:border-brand-accent hover:file:bg-brand-tint disabled:cursor-not-allowed disabled:opacity-60"
            type="file"
            accept="application/pdf,.pdf"
            onChange={(e) => upload.chooseFile(e.target.files?.[0] ?? null)}
            disabled={uploading}
          />
        </label>

        <div className="grid gap-4 sm:grid-cols-2">
          <label className="label">
            Title
            <input
              className="input"
              value={upload.title}
              onChange={(e) => upload.setTitle(e.target.value)}
              maxLength={200}
              placeholder="e.g. Kyoto Wikivoyage"
              disabled={uploading}
            />
          </label>
          <label className="label">
            Destination
            <input
              className="input"
              value={upload.destination}
              onChange={(e) => upload.setDestination(e.target.value)}
              maxLength={120}
              placeholder="e.g. Kyoto"
              disabled={uploading}
            />
          </label>
          <label className="label">
            Source link (optional)
            <input
              className="input"
              type="url"
              value={upload.sourceUrl}
              onChange={(e) => upload.setSourceUrl(e.target.value)}
              maxLength={500}
              placeholder="https://en.wikivoyage.org/wiki/Kyoto"
              disabled={uploading}
            />
          </label>
          <label className="label">
            License (optional)
            <select
              className="input"
              value={upload.licenseChoice}
              onChange={(e) => upload.setLicenseChoice(e.target.value)}
              disabled={uploading}
            >
              {LICENSE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            {upload.licenseChoice === OTHER_LICENSE && (
              <input
                className="input"
                value={upload.customLicense}
                onChange={(e) => upload.setCustomLicense(e.target.value)}
                maxLength={100}
                placeholder="e.g. CC BY-NC 4.0"
                aria-label="Your license"
                disabled={uploading}
                autoFocus
              />
            )}
          </label>
        </div>

        <p className="text-xs text-muted">
          Only upload guides you're allowed to use, such as Wikivoyage pages (CC BY-SA 4.0) or your own notes. The
          source and license are shown under "Sources" on trips that cite the guide.
        </p>

        <button className="btn self-start" type="submit" disabled={uploading}>
          {uploading ? 'Reading and indexing…' : 'Upload guide'}
        </button>
        {uploading && (
          <p className="text-sm text-muted">
            This takes a few seconds; the first upload after a restart can take a minute.
          </p>
        )}
      </form>
    </section>
  )
}
