import { useId } from 'react'

/**
 * SkyDome — raw-SVG sky chart for one satellite pass (spec §4).
 *
 * Projection (standard sky-chart convention, zenith at center):
 *   r = R * (90 - el) / 90
 *   x = cx + r * sin(az_rad)
 *   y = cy - r * cos(az_rad)
 * → N at top, E at right, S bottom, W left; horizon at the rim.
 *
 * Contract (other phases depend on this exactly):
 *   track: array of {time_iso, az_deg, el_deg} or null → falls back to FAKE_PASS.
 */

const CYAN = '#00e5ff'
const GRAY = '#94a3b8'

/**
 * Deterministic NW→SE demo arc peaking at exactly 62° elevation.
 * Azimuth sweeps 315° → 0° → 45° → 90° → 135°; elevation 10° → 62° → 10°.
 * 17 points, 20 s apart, starting 2026-07-06 21:14:00 (-07:00).
 */
function buildFakePass() {
  const N = 17
  const startSec = 21 * 3600 + 14 * 60 // 21:14:00 local
  const stepS = 20
  const pad = (n) => String(n).padStart(2, '0')
  const points = []
  for (let i = 0; i < N; i++) {
    const t = i / (N - 1)
    const az = (315 + 180 * t) % 360 // 315→360/0→45→90→135
    const el = 10 + 52 * Math.sin(Math.PI * t) // 10→62 (at t=0.5)→10
    const total = startSec + i * stepS
    const h = Math.floor(total / 3600)
    const m = Math.floor((total % 3600) / 60)
    const s = total % 60
    points.push({
      time_iso: `2026-07-06T${pad(h)}:${pad(m)}:${pad(s)}-07:00`,
      az_deg: Math.round(az * 10) / 10,
      el_deg: Math.round(el * 10) / 10,
    })
  }
  return points
}

export const FAKE_PASS = { visible: true, points: buildFakePass() }

function project(az, el, cx, cy, R) {
  const e = Math.max(0, Math.min(90, el))
  const r = (R * (90 - e)) / 90
  const a = (az * Math.PI) / 180
  return { x: cx + r * Math.sin(a), y: cy - r * Math.cos(a) }
}

function fmtTime(iso) {
  try {
    return new Date(iso).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })
  } catch {
    return ''
  }
}

export default function SkyDome({ track = null, visible = true, size = 320 }) {
  const uid = useId()

  const hasReal = Array.isArray(track) && track.length > 0
  const pts = hasReal ? track : FAKE_PASS.points
  const isVisible = hasReal ? visible : FAKE_PASS.visible

  const cx = size / 2
  const cy = size / 2
  const R = size / 2 - 34 // room for cardinal + time labels

  const color = isVisible ? CYAN : GRAY
  const dash = isVisible ? undefined : '6 5'

  // Project every track point into SVG coordinates.
  const P = pts.map((p) => project(p.az_deg, p.el_deg, cx, cy, R))
  const polyPoints = P.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ')
  const motionPath = P.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(' ')

  // Key points: rise (first), peak (max elevation), set (last).
  const rise = pts[0]
  const set = pts[pts.length - 1]
  const peak = pts.reduce((a, b) => (b.el_deg > a.el_deg ? b : a), pts[0])
  const keys = [
    { pt: rise, proj: P[0], role: 'Rise', above: false },
    { pt: peak, proj: project(peak.az_deg, peak.el_deg, cx, cy, R), role: 'Peak', above: true },
    { pt: set, proj: P[P.length - 1], role: 'Set', above: false },
  ]

  // Arrowhead at the set end, oriented along the final segment.
  const pN = P[P.length - 1]
  const pPrev = P[P.length - 2] || P[0]
  const ang = Math.atan2(pN.y - pPrev.y, pN.x - pPrev.x)
  const L = 11
  const spread = 0.42
  const arrow = [
    `${pN.x.toFixed(1)},${pN.y.toFixed(1)}`,
    `${(pN.x - L * Math.cos(ang - spread)).toFixed(1)},${(pN.y - L * Math.sin(ang - spread)).toFixed(1)}`,
    `${(pN.x - L * Math.cos(ang + spread)).toFixed(1)},${(pN.y - L * Math.sin(ang + spread)).toFixed(1)}`,
  ].join(' ')

  const ringStroke = 'rgba(255,255,255,0.12)'
  const horizonStroke = 'rgba(255,255,255,0.28)'
  const cardinalFill = 'rgba(255,255,255,0.5)'

  return (
    <div className="glass p-4 flex flex-col gap-2.5" style={{ width: size }}>
      {/* Header — consistent with PassInfo / Legend cards */}
      <div className="flex items-center justify-between">
        <span className="text-xs uppercase tracking-widest text-white/40">Sky View</span>
        <span
          className={`text-[9px] uppercase tracking-wider px-1.5 py-0.5 rounded-full border ${
            isVisible
              ? 'bg-iss-cyan/15 border-iss-cyan/30 text-iss-cyan'
              : 'bg-white/5 border-white/15 text-white/40'
          }`}
        >
          {isVisible ? 'Visible' : 'In shadow'}
        </span>
      </div>

      <svg
        viewBox={`0 0 ${size} ${size}`}
        width={size}
        height={size}
        style={{ width: '100%', height: 'auto', display: 'block' }}
        role="img"
        aria-label="Sky dome projection of the satellite pass"
      >
        {/* Elevation rings: 60°, 30°, and the horizon rim */}
        <circle cx={cx} cy={cy} r={(R * (90 - 60)) / 90} fill="none" stroke={ringStroke} strokeWidth="1" />
        <circle cx={cx} cy={cy} r={(R * (90 - 30)) / 90} fill="none" stroke={ringStroke} strokeWidth="1" />
        <circle cx={cx} cy={cy} r={R} fill="rgba(255,255,255,0.02)" stroke={horizonStroke} strokeWidth="1.25" />

        {/* Cardinal labels */}
        <text x={cx} y={cy - R - 6} textAnchor="middle" fontSize="11" fontWeight="600" fill={cardinalFill}>N</text>
        <text x={cx + R + 9} y={cy} textAnchor="start" dominantBaseline="middle" fontSize="11" fontWeight="600" fill={cardinalFill}>E</text>
        <text x={cx} y={cy + R + 15} textAnchor="middle" fontSize="11" fontWeight="600" fill={cardinalFill}>S</text>
        <text x={cx - R - 9} y={cy} textAnchor="end" dominantBaseline="middle" fontSize="11" fontWeight="600" fill={cardinalFill}>W</text>

        {/* The pass track */}
        <polyline
          points={polyPoints}
          fill="none"
          stroke={color}
          strokeWidth="2.25"
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeDasharray={dash}
          opacity="0.9"
        />

        {/* Direction arrowhead at the set end */}
        <polygon points={arrow} fill={color} opacity="0.95" />

        {/* Cheap wow: dot travelling the arc on a 3 s loop (SMIL) */}
        <circle r="3.5" fill={color} opacity="0.95">
          <animateMotion dur="3s" repeatCount="indefinite" path={motionPath} rotate="auto" />
          <animate attributeName="opacity" values="0.3;1;0.3" dur="3s" repeatCount="indefinite" />
        </circle>

        {/* Rise / Peak / Set markers + local-time labels */}
        {keys.map(({ pt, proj, role, above }, i) => {
          const { x, y } = proj
          const anchor = x < cx - 6 ? 'end' : x > cx + 6 ? 'start' : 'middle'
          const dx = anchor === 'end' ? -7 : anchor === 'start' ? 7 : 0
          const timeY = above ? y - 9 : y + 15
          const roleY = above ? timeY - 10 : timeY + 10
          return (
            <g key={`${uid}-${i}`}>
              <circle cx={x} cy={y} r="4" fill={color} stroke="#0a0c1c" strokeWidth="1.5" />
              <text x={x + dx} y={roleY} textAnchor={anchor} fontSize="8" fontWeight="600" fill="rgba(255,255,255,0.4)" style={{ letterSpacing: '0.08em' }}>
                {role.toUpperCase()}
              </text>
              <text x={x + dx} y={timeY} textAnchor={anchor} fontSize="10.5" fontWeight="600" fill={color}>
                {fmtTime(pt.time_iso)}
              </text>
            </g>
          )
        })}
      </svg>

      <p className="text-white/30 text-[10px] leading-tight">
        {peak.el_deg != null ? `Peaks ${Math.round(peak.el_deg)}° up` : 'Pass arc'} · rim = horizon, center = overhead
      </p>
    </div>
  )
}
