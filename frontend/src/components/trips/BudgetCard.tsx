import { formatMoney } from '../../utils/format'

type BudgetCardProps = {
  totalCost: number
  budget: number
  isPublic: boolean
}

/** Estimated cost vs budget, money left (or over), and public/private status. */
export function BudgetCard({ totalCost, budget, isPublic }: BudgetCardProps) {
  const remaining = budget - totalCost

  return (
    <div className="card">
      <h2 className="font-semibold text-ink">Budget</h2>
      <p className="mt-2 text-2xl font-bold text-ink">{formatMoney(totalCost)}</p>
      <p className="text-sm text-muted">estimated of {formatMoney(budget)}</p>
      <p className={`mt-2 text-sm font-medium ${remaining >= 0 ? 'text-brand' : 'text-red-600 dark:text-red-400'}`}>
        {remaining >= 0 ? `${formatMoney(remaining)} left` : `${formatMoney(-remaining)} over budget`}
      </p>
      <p className="mt-3 text-sm text-muted">
        {isPublic ? '🌍 Public: anyone can see it' : '🔒 Private: only you can see it'}
      </p>
    </div>
  )
}
