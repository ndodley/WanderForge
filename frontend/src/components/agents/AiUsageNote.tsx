import { useAiUsage } from '../../hooks/agents/useAiUsage'
import { formatCents, plural } from '../../utils/format'

/**
 * One small line under "Plan my trip" and "Update trip" (Phase 3), e.g.
 * "AI allowance today: $0.04 of $1.00 · 8 of 10 plans left this hour".
 * Hidden for users without limits (staff, stub mode). Reloads each time it appears again.
 */
export function AiUsageNote({ kind }: { kind: 'plan' | 'edit' }) {
  const usage = useAiUsage()
  if (!usage?.limited) return null

  const parts: string[] = []
  const { daily_budget: budget } = usage.limits
  if (budget > 0) parts.push(`AI allowance today: ${formatCents(usage.today.cost)} of ${formatCents(budget)}`)

  const limit = kind === 'plan' ? usage.limits.plans_per_hour : usage.limits.edits_per_hour
  if (limit > 0) {
    const left = Math.max(0, limit - (kind === 'plan' ? usage.hour.plans : usage.hour.edits))
    parts.push(`${left} of ${plural(limit, kind)} left this hour`)
  }
  if (parts.length === 0) return null

  return <p className="text-xs text-muted">{parts.join(' · ')}</p>
}
