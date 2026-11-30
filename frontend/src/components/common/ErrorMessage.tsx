export function ErrorMessage({ message }: { message: string }) {
  if (!message) return null
  return <p className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/50 dark:text-red-300">{message}</p>
}
