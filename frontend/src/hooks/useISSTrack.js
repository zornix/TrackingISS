import { useState, useEffect, useRef } from 'react'
import { fetchTrack } from '../api'
import { TRACK_REFRESH_MS } from '../constants'

/**
 * Polls the ISS orbital track every TRACK_REFRESH_MS milliseconds.
 * Returns { track, error }.
 */
export function useISSTrack(minutesBack = 45, minutesForward = 45) {
  const [track, setTrack] = useState([])
  const [error, setError] = useState(null)
  const mountedRef = useRef(true)

  useEffect(() => {
    mountedRef.current = true

    const load = async () => {
      try {
        const data = await fetchTrack(minutesBack, minutesForward)
        if (mountedRef.current) {
          setTrack(data)
          setError(null)
        }
      } catch (err) {
        if (mountedRef.current) setError(err.message)
      }
    }

    load()
    const id = setInterval(load, TRACK_REFRESH_MS)
    return () => {
      mountedRef.current = false
      clearInterval(id)
    }
  }, [minutesBack, minutesForward])

  return { track, error }
}
