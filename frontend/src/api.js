const BASE = import.meta.env.VITE_API_BASE_URL ?? ''

async function get(path) {
  const r = await fetch(`${BASE}${path}`)
  if (!r.ok) {
    const msg = await r.text().catch(() => r.statusText)
    throw new Error(`${r.status}: ${msg}`)
  }
  return r.json()
}

async function post(path, body) {
  const r = await fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!r.ok) {
    const msg = await r.text().catch(() => r.statusText)
    throw new Error(`${r.status}: ${msg}`)
  }
  return r.json()
}

export const fetchPosition = () => get('/api/iss/position')

export const fetchTrack = (minutesBack = 45, minutesForward = 45) =>
  get(`/api/iss/track?minutes_back=${minutesBack}&minutes_forward=${minutesForward}`)

export const fetchPasses = (lat, lon, days = 3) =>
  get(`/api/iss/passes?lat=${lat}&lon=${lon}&days=${days}`)

export const fetchVisibility = (lat, lon) =>
  get(`/api/iss/visible?lat=${lat}&lon=${lon}`)

export const geocode = (query) =>
  get(`/api/geocode?q=${encodeURIComponent(query)}`)

export const postChat = (message, sessionId) =>
  post('/api/chat', { message, session_id: sessionId ?? null })
