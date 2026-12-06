const TONES = {
  // Can't continue: e.g. an hourly limit or the daily AI allowance was reached
  error: 'border-red-200 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950/50 dark:text-red-300',
  // Something to fix, but you can try again: e.g. a blocked edit or an invalid field
  warning: 'border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-900 dark:bg-amber-950/50 dark:text-amber-300',
}

export function ErrorMessage({ message, tone = 'error' }: { message: string; tone?: keyof typeof TONES }) {
  if (!message) return null
  return <p className={`rounded-lg border px-4 py-3 text-sm ${TONES[tone]}`}>{message}</p>
}
