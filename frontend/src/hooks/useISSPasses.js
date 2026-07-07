import { useState, useEffect, useRef } from 'react'
import { fetchPasses } from '../api'
import { PASS_DAYS_DEFAULT } from '../constants'

/**
 * Fetches ISS pass predictions whenever observer or days changes.
 * Depends on primitive lat/lon values to avoid spurious re-fetches.
 * Returns { passes, loading, error }.
 */
export function useISSPasses(observer, days = PASS_DAYS_DEFAULT) {
  const [passes, setPasses] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const mountedRef = useRef(true)

  const lat = observer?.lat
  const lon = observer?.lon

  useEffect(() => {
    if (lat == null || lon == null) {
      setPasses(null)
      return
    }

    mountedRef.current = true
    setLoading(true)
    setError(null)
    setPasses(null)

    fetchPasses(lat, lon, days)
      .then((data) => {
        if (mountedRef.current) {
          setPasses(data)
          setLoading(false)
        }
      })
      .catch((err) => {
        if (mountedRef.current) {
          setError(err.message)
          setLoading(false)
        }
      })

    return () => {
      mountedRef.current = false
    }
  }, [lat, lon, days])

  return { passes, loading, error }
}
