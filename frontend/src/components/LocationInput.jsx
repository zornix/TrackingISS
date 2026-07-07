import { useState, useRef } from 'react'
import { geocode } from '../api'

/**
 * Location input panel.
 * Lets users type a city name or use browser geolocation.
 * Calls onLocationSet({ lat, lon, name }) when a location is chosen.
 */
export default function LocationInput({ observer, onLocationSet, visibility }) {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [searching, setSearching] = useState(false)
  const [geoLoading, setGeoLoading] = useState(false)
  const [error, setError] = useState(null)
  const debounceRef = useRef(null)

  // ── Geocode search with 400ms debounce ─────────────────────────────────
  const handleInput = (e) => {
    const val = e.target.value
    setQuery(val)
    setError(null)

    clearTimeout(debounceRef.current)
    if (val.trim().length < 2) {
      setResults([])
      return
    }

    debounceRef.current = setTimeout(async () => {
      setSearching(true)
      try {
        const data = await geocode(val)
        setResults(data)
      } catch {
        setResults([])
      } finally {
        setSearching(false)
      }
    }, 400)
  }

  const handleSelect = (result) => {
    onLocationSet({ lat: result.lat, lon: result.lon, name: result.name.split(',')[0] })
    setQuery(result.name.split(',')[0])
    setResults([])
  }

  // ── Browser geolocation ────────────────────────────────────────────────
  const handleGeolocate = () => {
    if (!navigator.geolocation) {
      setError('Geolocation not supported by your browser.')
      return
    }
    setGeoLoading(true)
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        onLocationSet({ lat: coords.latitude, lon: coords.longitude, name: 'My Location' })
        setQuery('My Location')
        setResults([])
        setGeoLoading(false)
      },
      () => {
        setError('Location access denied.')
        setGeoLoading(false)
      },
    )
  }

  return (
    <div className="glass p-4 w-72 flex flex-col gap-3">
      {/* Header */}
      <span className="text-xs uppercase tracking-widest text-white/40">Observer location</span>

      {/* Search row */}
      <div className="flex gap-2">
        <input
          type="text"
          value={query}
          onChange={handleInput}
          placeholder="City, place…"
          className="
            flex-1 bg-white/5 border border-white/10 rounded-lg
            px-3 py-2 text-sm text-white placeholder-white/25
            outline-none focus:border-iss-cyan/50 focus:bg-white/8
            transition-colors
          "
        />
        <button
          onClick={handleGeolocate}
          title="Use my location"
          className="
            p-2 rounded-lg bg-white/5 border border-white/10
            hover:bg-iss-cyan/10 hover:border-iss-cyan/30
            transition-colors text-white/60 hover:text-iss-cyan
          "
        >
          {geoLoading ? (
            <LoadingSpinner size={16} />
          ) : (
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="12" r="3" />
              <path d="M12 2v3M12 19v3M2 12h3M19 12h3" />
            </svg>
          )}
        </button>
      </div>

      {/* Autocomplete dropdown */}
      {results.length > 0 && (
        <ul className="glass-sm divide-y divide-white/5 max-h-44 overflow-y-auto">
          {results.map((r, i) => (
            <li key={i}>
              <button
                onClick={() => handleSelect(r)}
                className="w-full text-left px-3 py-2 text-sm text-white/80 hover:text-white hover:bg-white/5 transition-colors"
              >
                {r.name}
              </button>
            </li>
          ))}
        </ul>
      )}
      {searching && (
        <p className="text-white/30 text-xs flex items-center gap-1.5">
          <LoadingSpinner size={12} />
          Searching…
        </p>
      )}
      {error && <p className="text-red-400 text-xs">{error}</p>}

      {/* Current observer info */}
      {observer && (
        <div className="border-t border-white/10 pt-3 flex flex-col gap-1">
          <p className="text-white/40 text-xs">{observer.name}</p>
          <p className="text-white/60 text-xs font-mono">
            {observer.lat.toFixed(4)}°, {observer.lon.toFixed(4)}°
          </p>

          {/* Visibility badge */}
          {visibility && (
            <div className="mt-2">
              <VisibilityBadge v={visibility} />
            </div>
          )}
        </div>
      )}

      {!observer && (
        <p className="text-white/25 text-xs text-center">
          Search a city or click the globe to set your location
        </p>
      )}
    </div>
  )
}

function VisibilityBadge({ v }) {
  if (!v) return null
  const { visible, distance_km, within_footprint, iss_in_daylight, observer_in_darkness } = v

  return (
    <div className={`rounded-lg px-3 py-2 text-xs ${visible ? 'bg-green-500/15 border border-green-400/25' : 'bg-white/5 border border-white/10'}`}>
      <p className={`font-bold mb-1 ${visible ? 'text-green-300' : 'text-white/50'}`}>
        {visible ? '✦ Visible now' : 'Not visible now'}
      </p>
      <ul className="space-y-0.5 text-white/40">
        <li>ISS illuminated: <span className={iss_in_daylight ? 'text-yellow-300' : 'text-white/30'}>
          {iss_in_daylight ? 'Yes' : 'No'}
        </span></li>
        <li>You in darkness: <span className={observer_in_darkness ? 'text-blue-300' : 'text-white/30'}>
          {observer_in_darkness ? 'Yes' : 'No'}
        </span></li>
        <li>In footprint: <span className={within_footprint ? 'text-iss-cyan' : 'text-white/30'}>
          {within_footprint ? 'Yes' : `No (${distance_km.toLocaleString()} km)`}
        </span></li>
      </ul>
    </div>
  )
}

function LoadingSpinner({ size = 16 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      className="animate-spin"
    >
      <path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83" />
    </svg>
  )
}
