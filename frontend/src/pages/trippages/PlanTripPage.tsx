import { AiUsageNote } from '../../components/agents/AiUsageNote'
import { ErrorMessage } from '../../components/common/ErrorMessage'
import { ProgressSteps } from '../../components/common/ProgressSteps'
import { ModelSelect } from '../../components/trips/ModelSelect'
import { INTEREST_IDEAS, usePlanTripForm } from '../../hooks/trips/usePlanTripForm'

export function PlanTripPage() {
  const form = usePlanTripForm()

  if (form.planning) {
    return (
      <div className="card mx-auto mt-10 max-w-lg">
        <ProgressSteps
          title={`Planning your trip to ${form.destination}…`}
          steps={form.steps}
          note="This can take up to a minute for longer trips."
        />
      </div>
    )
  }

  return (
    <section className="card mx-auto max-w-2xl">
      <h1 className="page-title">Plan a trip</h1>
      <p className="mt-1 mb-6 text-muted">Tell the agent what you want. It builds and saves the itinerary.</p>

      <form onSubmit={form.handleSubmit} className="grid gap-4 sm:grid-cols-2">
        <label className="label sm:col-span-2">
          Destination
          <input
            className="input"
            placeholder="e.g. Rome, Italy"
            value={form.destination}
            onChange={(e) => form.setDestination(e.target.value)}
            maxLength={200}
            required
            autoFocus
          />
        </label>

        <label className="label">
          Number of days (1–14)
          <input
            className="input"
            type="number"
            min={1}
            max={14}
            value={form.numDays}
            onChange={(e) => form.setNumDays(e.target.value)}
            required
          />
        </label>

        <label className="label">
          Travelers (1–10)
          <input
            className="input"
            type="number"
            min={1}
            max={10}
            value={form.travelers}
            onChange={(e) => form.setTravelers(e.target.value)}
            required
          />
        </label>

        <label className="label">
          Total budget (USD)
          <input
            className="input"
            type="number"
            min={0}
            step="1"
            value={form.budget}
            onChange={(e) => form.setBudget(e.target.value)}
            required
          />
        </label>

        <label className="label">
          Start date (optional)
          <input
            className="input"
            type="date"
            value={form.startDate}
            onChange={(e) => form.setStartDate(e.target.value)}
          />
        </label>

        <div className="label sm:col-span-2">
          <label htmlFor="interests">Interests (optional)</label>
          <input
            id="interests"
            className="input"
            placeholder="e.g. history, pasta, museums"
            value={form.interests}
            onChange={(e) => form.setInterests(e.target.value)}
            maxLength={300}
          />
          <div className="flex flex-wrap gap-2">
            {INTEREST_IDEAS.map((idea) => (
              <button
                key={idea}
                type="button"
                onClick={() => form.addInterest(idea)}
                className="rounded-full border border-line-strong px-3 py-1 text-xs font-normal text-secondary transition hover:border-brand-accent hover:text-brand"
              >
                + {idea}
              </button>
            ))}
          </div>
        </div>

        <ModelSelect choices={form.modelChoices} value={form.model} onChange={form.setModel} />

        <div className="sm:col-span-2">
          <ErrorMessage message={form.error} tone={form.limitReached ? 'error' : 'warning'} />
        </div>

        <button className="btn sm:col-span-2" type="submit">
          Plan my trip
        </button>

        <div className="text-center sm:col-span-2">
          <AiUsageNote kind="plan" />
        </div>
      </form>
    </section>
  )
}
