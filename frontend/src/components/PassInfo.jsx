import { format, formatDistanceToNow, parseISO } from 'date-fns'
import { PASS_DAY_OPTIONS } from '../constants'

/**
 * Upcoming ISS pass list panel (bottom-right).
 * Controlled via `days` + `onDaysChange` props — no internal days state.
 */
export default function PassInfo({ passes, loading, error, days, onDaysChange }) {
  if (!loading && !passes) return null

  return (
    <div className="glass p-4 w-72 flex flex-col gap-3 max-h-[460px]">
      {/* Header */}
      <div className="flex items-center justify-between">
        <span className="text-xs uppercase tracking-widest text-white/40">Upcoming passes</span>
        {loading && (
          <span className="text-white/30 text-xs animate-pulse">Computing…</span>
        )}
      </div>

      {/* Day selector pills */}
      <div className="flex gap-1.5">
        {PASS_DAY_OPTIONS.map((d) => (
          <button
            key={d}
            onClick={() => onDaysChange?.(d)}
            className={`
              flex-1 text-[11px] font-semibold py-1 rounded-full border transition-colors
              ${d === days
                ? 'bg-iss-cyan/15 border-iss-cyan/40 text-iss-cyan'
                : 'bg-white/5 border-white/10 text-white/40 hover:text-white/60 hover:border-white/20'
              }
            `}
          >
            {d}d
          </button>
        ))}
      </div>

      {error && (
        <p className="text-red-400 text-sm">⚠ {error}</p>
      )}

      {!loading && !error && passes?.length === 0 && (
        <p className="text-white/35 text-sm text-center py-4">
          No passes above 10° in the next {days} day{days !== 1 ? 's' : ''}.
        </p>
      )}

      {passes && passes.length > 0 && (
        <ul className="passes-scroll flex flex-col gap-2 overflow-y-auto pr-1">
          {passes.map((pass, i) => (
            <PassCard key={i} pass={pass} index={i} />
          ))}
        </ul>
      )}
    </div>
  )
}

function PassCard({ pass, index }) {
  const isNight = pass.nighttime_pass

  let timeStr = '—'
  let relStr = ''
  try {
    const dt = parseISO(pass.peak_local ?? pass.rise_local)
    timeStr = format(dt, 'EEE dd MMM · HH:mm')
    relStr = formatDistanceToNow(dt, { addSuffix: true })
  } catch {}

  return (
    <li
      className={`
        glass-sm px-3 py-2.5 flex flex-col gap-1.5
        ${index === 0 ? 'border-iss-cyan/30 bg-iss-cyan/5' : ''}
      `}
    >
      <div className="flex items-center justify-between gap-2">
        <span className={`text-sm font-semibold ${index === 0 ? 'text-iss-cyan' : 'text-white/80'}`}>
          {timeStr}
        </span>
        {index === 0 && (
          <span className="text-[9px] uppercase tracking-widest bg-iss-cyan/15 text-iss-cyan border border-iss-cyan/25 rounded-full px-1.5 py-0.5">
            Next
          </span>
        )}
      </div>

      {relStr && (
        <p className="text-white/35 text-xs">{relStr}</p>
      )}

      <div className="flex gap-3 flex-wrap">
        {pass.max_elevation_deg != null && (
          <PassStat label="Max elev." value={`${pass.max_elevation_deg}°`} />
        )}
        {pass.peak_azimuth_dir && (
          <PassStat label="Direction" value={pass.peak_azimuth_dir} />
        )}
        {pass.duration_sec != null && (
          <PassStat label="Duration" value={fmtDuration(pass.duration_sec)} />
        )}
      </div>

      <div className="flex items-center gap-1.5">
        <span
          className={`text-[9px] uppercase tracking-wider px-1.5 py-0.5 rounded-full border ${
            isNight
              ? 'bg-blue-500/10 border-blue-400/20 text-blue-300'
              : 'bg-yellow-400/10 border-yellow-400/20 text-yellow-300'
          }`}
        >
          {isNight ? '🌙 Dark sky' : '☀ Twilight / day'}
        </span>
      </div>
    </li>
  )
}

function PassStat({ label, value }) {
  return (
    <div>
      <p className="text-white/30 text-[9px] uppercase tracking-wider leading-none">{label}</p>
      <p className="text-white/75 text-xs font-mono mt-0.5">{value}</p>
    </div>
  )
}

function fmtDuration(sec) {
  const m = Math.floor(sec / 60)
  const s = sec % 60
  return m > 0 ? `${m}m ${s}s` : `${s}s`
}
