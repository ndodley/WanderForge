import type { Day } from '../../api/trips'
import { formatMoney } from '../../utils/format'
import { weatherIcon } from '../../utils/weather'
import { ActivityItem } from './ActivityItem'

/** One day of the itinerary with its date, total cost, weather and activities. */
export function DayCard({ day, date, updated = false }: { day: Day; date: string | null; updated?: boolean }) {
  const dayTotal = day.activities.reduce((sum, activity) => sum + activity.estimated_cost, 0)

  return (
    <div className={`card ${updated ? 'ring-2 ring-teal-600' : ''}`}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-lg font-semibold text-slate-900">
          Day {day.day_number}
          {day.title && `: ${day.title}`}
          {updated && (
            <span className="ml-2 rounded-full bg-teal-700 px-2 py-0.5 align-middle text-xs font-medium text-white">
              Updated
            </span>
          )}
        </h3>
        <span className="text-sm text-slate-500">
          {date && `${date} · `}
          {formatMoney(dayTotal)}
        </span>
      </div>
      {day.weather && (
        <p className="mt-2 inline-flex items-center gap-1.5 rounded-full bg-sky-50 px-3 py-1 text-sm text-sky-800">
          <span aria-hidden>{weatherIcon(day.weather)}</span>
          {day.weather}
        </p>
      )}
      {day.notes && <p className="mt-1 text-sm text-slate-500">{day.notes}</p>}

      <ol className="mt-4 flex flex-col gap-3">
        {day.activities.map((activity) => (
          <ActivityItem key={activity.id} activity={activity} />
        ))}
      </ol>
    </div>
  )
}
