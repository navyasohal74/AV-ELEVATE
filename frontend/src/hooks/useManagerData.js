import { useCallback, useEffect, useState } from 'react'
import { useRole } from '../context/RoleContext'

export function useManagerData(fetcher) {
  const { activeManagerId, refreshTick } = useRole()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [localTick, setLocalTick] = useState(0)

  const refetch = useCallback(() => setLocalTick((t) => t + 1), [])

  useEffect(() => {
    if (!activeManagerId) return
    let cancelled = false
    setLoading(true)
    setError(null)

    fetcher(activeManagerId)
      .then((res) => {
        if (!cancelled) {
          setData(res)
          setLoading(false)
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err?.message || 'Unable to load manager data.')
          setLoading(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [activeManagerId, refreshTick, localTick, fetcher])

  return { data, loading, error, refetch, activeManagerId }
}
