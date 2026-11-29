import type { ProgressStep } from '../../hooks/agents/useAgentStream'

/**
 * The agent's live steps (Step A7): done steps get a ✓, warnings a ⚠,
 * and the newest step a small spinner because the agent is still working on it.
 */
export function ProgressSteps({ title, steps, note }: { title: string; steps: ProgressStep[]; note?: string }) {
  return (
    <div className="flex flex-col gap-4" role="status" aria-live="polite">
      <div className="flex items-center gap-3">
        <div className="h-6 w-6 shrink-0 animate-spin rounded-full border-4 border-teal-100 border-t-teal-700" />
        <p className="font-medium text-slate-800">{title}</p>
      </div>

      {steps.length > 0 && (
        <ol className="flex flex-col gap-2 text-sm">
          {steps.map((step, i) => {
            const current = i === steps.length - 1
            const warning = step.kind === 'warning'
            return (
              <li
                key={i}
                className={`flex items-start gap-2 ${warning ? 'text-amber-700' : current ? 'text-slate-900' : 'text-slate-500'}`}
              >
                <span aria-hidden className="mt-0.5 flex w-4 shrink-0 justify-center">
                  {warning ? (
                    '⚠'
                  ) : current ? (
                    <span className="mt-0.5 h-3.5 w-3.5 animate-spin rounded-full border-2 border-teal-100 border-t-teal-700" />
                  ) : (
                    <span className="text-teal-700">✓</span>
                  )}
                </span>
                <span>{step.text}</span>
              </li>
            )
          })}
        </ol>
      )}

      {note && <p className="text-sm text-slate-400">{note}</p>}
    </div>
  )
}
