import type { Activity, Category } from '../../api/trips'
import { formatMoney } from '../../utils/format'

const categoryIcon: Record<Category, string> = {
  sightseeing: '🏛️',
  food: '🍝',
  culture: '🎭',
  shopping: '🛍️',
  nature: '🌳',
  nightlife: '🌙',
  other: '📌',
}

/** One activity inside a day: icon, name, time of day, category, location and cost. */
export function ActivityItem({ activity }: { activity: Activity }) {
  return (
    <li className="flex gap-3 rounded-lg bg-subtle p-3">
      <span className="text-2xl" aria-hidden>
        {categoryIcon[activity.category]}
      </span>
      <div className="flex-1">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <p className="font-medium text-ink">{activity.name}</p>
          <span className="text-sm font-medium text-label">
            {activity.estimated_cost === 0 ? 'Free' : formatMoney(activity.estimated_cost)}
          </span>
        </div>
        <p className="text-xs tracking-wide text-faint uppercase">
          {activity.time_of_day} · {activity.category}
          {activity.location && ` · ${activity.location}`}
        </p>
        {activity.description && <p className="mt-1 text-sm text-secondary">{activity.description}</p>}
      </div>
    </li>
  )
}
