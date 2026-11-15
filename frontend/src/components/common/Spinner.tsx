/** Spinning circle with an optional message underneath. */
export function Spinner({ label }: { label?: string }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-12 text-slate-500" role="status">
      <div className="h-10 w-10 animate-spin rounded-full border-4 border-teal-100 border-t-teal-700" />
      {label && <p>{label}</p>}
    </div>
  )
}
