import type { ReviseTripState } from '../../hooks/trips/useReviseTrip'
import { AiUsageNote } from '../agents/AiUsageNote'
import { ErrorMessage } from '../common/ErrorMessage'
import { ProgressSteps } from '../common/ProgressSteps'

/** Example requests; "day 2" only appears for trips that have a day 2. */
function ideasFor(numDays: number) {
  const day = numDays >= 2 ? 2 : 1
  return [`Make day ${day} cheaper`, 'Add more local street food', `Make day 1 more relaxed`, 'Swap a museum for time outdoors']
}

/** Owner-only box on the Trip Detail page: ask the agent to change part of the trip (Step A6). */
export function ReviseTripPanel({ numDays, revise }: { numDays: number; revise: ReviseTripState }) {
  const { instruction, setInstruction, revising, error, limitReached, result, steps, handleSubmit } = revise

  if (revising) {
    return (
      <section className="card">
        <ProgressSteps
          title="Updating your trip…"
          steps={steps}
          note="The agent changes only what you asked for and re-checks the budget for the whole trip."
        />
      </section>
    )
  }

  return (
    <section className="card flex flex-col gap-3">
      <div>
        <h2 className="text-lg font-semibold text-ink">Change this trip</h2>
        <p className="text-sm text-muted">Ask for a change. Days you don't mention stay exactly the same.</p>
      </div>

      {result && (
        <p className="rounded-lg border border-brand-edge bg-brand-soft px-4 py-3 text-sm text-brand-strong">
          ✓ {result.summary}{' '}
          <span className="text-brand">
            (Updated: day {result.changedDays.join(', day ')})
          </span>
        </p>
      )}

      <form onSubmit={handleSubmit} className="flex flex-col gap-3 sm:flex-row">
        <input
          className="input"
          placeholder='e.g. "Make day 2 cheaper"'
          value={instruction}
          onChange={(e) => setInstruction(e.target.value)}
          maxLength={300}
          aria-label="What should the agent change?"
        />
        <button className="btn shrink-0" type="submit">
          Update trip
        </button>
      </form>

      <div className="flex flex-wrap gap-2">
        {ideasFor(numDays).map((idea) => (
          <button
            key={idea}
            type="button"
            onClick={() => setInstruction(idea)}
            className="rounded-full border border-line-strong px-3 py-1 text-xs text-secondary transition hover:border-brand-accent hover:text-brand"
          >
            {idea}
          </button>
        ))}
      </div>

      <ErrorMessage message={error} tone={limitReached ? 'error' : 'warning'} />
      <AiUsageNote kind="edit" />
    </section>
  )
}
