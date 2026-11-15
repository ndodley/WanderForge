import { useCallback, useEffect, useState } from 'react'
import { errorMessage } from '../api/errors'

/**
 * Loads data from an API call and tracks loading/error state.
 * Example: const { data, loading, error, reload } = useApi(getMyTrips)
 * Pass a stable function (defined outside the component or wrapped in useCallback).
 */
export function useApi<T>(load: () => Promise<T>) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [version, setVersion] = useState(0)

  useEffect(() => {
    let active = true
    load()
      .then((result) => {
        if (!active) return
        setData(result)
        setError('')
      })
      .catch((err) => {
        if (active) setError(errorMessage(err))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [load, version])

  const reload = useCallback(() => setVersion((v) => v + 1), [])

  return { data, setData, error, loading, reload }
}
