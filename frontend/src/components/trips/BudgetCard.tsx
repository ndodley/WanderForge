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
      <h2 className="font-semibold text-slate-900">Budget</h2>
      <p className="mt-2 text-2xl font-bold text-slate-900">{formatMoney(totalCost)}</p>
      <p className="text-sm text-slate-500">estimated of {formatMoney(budget)}</p>
      <p className={`mt-2 text-sm font-medium ${remaining >= 0 ? 'text-teal-700' : 'text-red-600'}`}>
        {remaining >= 0 ? `${formatMoney(remaining)} left` : `${formatMoney(-remaining)} over budget`}
      </p>
      <p className="mt-3 text-sm text-slate-500">
        {isPublic ? '🌍 Public: anyone can see it' : '🔒 Private: only you can see it'}
      </p>
    </div>
  )
}
