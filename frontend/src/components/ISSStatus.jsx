/** Live ISS telemetry panel (top-left). */
export default function ISSStatus({ position, loading, error }) {
  if (loading) {
    return (
      <div className="glass p-4 w-64">
        <div className="flex items-center gap-2 mb-3">
          <span className="text-xs uppercase tracking-widest text-white/40">ISS Live</span>
        </div>
        <p className="text-white/40 text-sm animate-pulse">Connecting…</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="glass p-4 w-64">
        <p className="text-red-400 text-sm">⚠ {error}</p>
      </div>
    )
  }

  if (!position) return null

  const { latitude, longitude, altitude, velocity, visibility } = position

  const visColor =
    visibility === 'daylight'
      ? 'text-yellow-300'
      : visibility === 'eclipsed'
        ? 'text-blue-400'
        : 'text-purple-400'

  return (
    <div className="glass p-4 w-64">
      {/* Header */}
      <div className="flex items-center gap-2 mb-4">
        <span className="iss-dot" />
        <span className="text-xs uppercase tracking-widest text-white/50">ISS · Live</span>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-2 gap-y-3 gap-x-2">
        <StatItem label="Latitude" value={`${latitude.toFixed(3)}°`} />
        <StatItem label="Longitude" value={`${longitude.toFixed(3)}°`} />
        <StatItem
          label="Altitude"
          value={`${altitude.toFixed(0)} km`}
          accent
        />
        <StatItem
          label="Velocity"
          value={`${(velocity / 3600).toFixed(2)} km/s`}
        />
      </div>

      {/* Visibility badge */}
      <div className="mt-4 pt-3 border-t border-white/10">
        <span className="text-white/40 text-xs">ISS illumination · </span>
        <span className={`text-xs font-semibold capitalize ${visColor}`}>{visibility}</span>
      </div>
    </div>
  )
}

function StatItem({ label, value, accent = false }) {
  return (
    <div>
      <p className="text-white/35 text-[10px] uppercase tracking-wider leading-none mb-0.5">
        {label}
      </p>
      <p className={`text-sm font-mono font-semibold ${accent ? 'text-iss-cyan glow-cyan' : 'text-white'}`}>
        {value}
      </p>
    </div>
  )
}
