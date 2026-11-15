import type { ReactNode } from 'react'

/** Friendly message for empty lists, with an optional button. */
export function EmptyState({ title, text, action }: { title: string; text: string; action?: ReactNode }) {
  return (
    <div className="card flex flex-col items-center gap-3 py-12 text-center">
      <h2 className="text-lg font-semibold text-slate-900">{title}</h2>
      <p className="max-w-md text-slate-500">{text}</p>
      {action}
    </div>
  )
}
