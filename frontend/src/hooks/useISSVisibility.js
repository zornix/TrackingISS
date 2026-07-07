import { useState, useEffect, useRef } from 'react'
import { fetchVisibility } from '../api'
import { VISIBILITY_REFRESH_MS } from '../constants'

/**
 * Polls ISS visibility for the given observer every VISIBILITY_REFRESH_MS.
 * observer must have { lat, lon } or be null (polling is paused when null).
 * Returns { visibility, error }.
 */
export function useISSVisibility(observer) {
  const [visibility, setVisibility] = useState(null)
  const [error, setError] = useState(null)
  const mountedRef = useRef(true)

  // Depend on primitive values to avoid spurious re-fetches when the observer
  // object reference changes but lat/lon haven't.
  const lat = observer?.lat
  const lon = observer?.lon

  useEffect(() => {
    if (lat == null || lon == null) {
      setVisibility(null)
      return
    }

    mountedRef.current = true

    const check = async () => {
      try {
        const data = await fetchVisibility(lat, lon)
        if (mountedRef.current) {
          setVisibility(data)
          setError(null)
        }
      } catch (err) {
        if (mountedRef.current) setError(err.message)
      }
    }

    check()
    const id = setInterval(check, VISIBILITY_REFRESH_MS)
    return () => {
      mountedRef.current = false
      clearInterval(id)
    }
  }, [lat, lon])

  return { visibility, error }
}
