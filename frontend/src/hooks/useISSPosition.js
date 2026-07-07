import { useState, useEffect, useRef } from 'react'
import { fetchPosition } from '../api'

/**
 * Polls the ISS position every `intervalMs` milliseconds.
 * Returns { position, loading, error }.
 */
export function useISSPosition(intervalMs = 5000) {
  const [position, setPosition] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const mountedRef = useRef(true)

  useEffect(() => {
    mountedRef.current = true

    const poll = async () => {
      try {
        const data = await fetchPosition()
        if (mountedRef.current) {
          setPosition(data)
          setLoading(false)
          setError(null)
        }
      } catch (err) {
        if (mountedRef.current) {
          setError(err.message)
          setLoading(false)
        }
      }
    }

    poll()
    const id = setInterval(poll, intervalMs)
    return () => {
      mountedRef.current = false
      clearInterval(id)
    }
  }, [intervalMs])

  return { position, loading, error }
}
