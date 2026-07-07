# ISS Tracker

Real-time International Space Station tracker with a 3D interactive globe, live telemetry, orbital track, pass predictions, and visibility calculations.

---

## Features

- **Live 3D globe** — procedural ISS mesh (truss + solar arrays) positioned at true altitude
- **Real-time telemetry** — latitude, longitude, altitude, velocity, illumination; refreshed every 5 s
- **Orbital track** — past 45 min (orange) and future 45 min (cyan) computed from TLE data
- **ISS footprint** — cyan circle showing the ground coverage area
- **Upcoming passes** — rise/peak/set times, max elevation, azimuth, duration, dark-sky flag
- **Configurable pass window** — 1 / 3 / 5 / 7 day selector
- **Visibility check** — three-condition test (ISS lit + observer dark + within footprint)
- **Location input** — city search via Nominatim or browser geolocation; globe click also works

---

## Tech stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Vite, Tailwind CSS |
| 3D globe | react-globe.gl, Three.js |
| Backend | Python 3.11+, FastAPI, uvicorn |
| Satellite math | Skyfield |
| Astronomy | Astral + pytz |
| Geocoding | Nominatim (proxied) |
| HTTP client | httpx (async) |

---

## Quick start

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload          # http://localhost:8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev                        # http://localhost:5173  (proxies /api → :8000)
```

---

## File tree

```
backend/
├── main.py                        # App factory: CORS + router registration
├── config.py                      # Constants: NORAD ID, URLs, TTLs, earth radius
├── routers/
│   ├── iss.py                     # GET /api/iss/{position,track,passes,visible}
│   └── geo.py                     # GET /api/geocode
├── services/
│   ├── position_service.py        # Proxies wheretheiss.at
│   ├── track_service.py           # TLE-based orbital track sampling
│   ├── pass_service.py            # Skyfield find_events → pass list
│   ├── visibility_service.py      # Footprint + astral darkness check
│   └── geocode_service.py         # Nominatim proxy
├── tle/
│   └── cache.py                   # fetch_tle(), get_satellite(), 6-hour cache, shared ts
└── utils/
    ├── astronomy.py               # is_nighttime() via Astral
    └── geo.py                     # get_tz_name(), az_to_compass()

frontend/src/
├── constants.js                   # Polling intervals, pass day options, track defaults
├── api.js                         # fetch wrappers (uses VITE_API_BASE_URL)
├── main.jsx                       # React entry point
├── index.css                      # Tailwind + glass utility classes
├── App.jsx                        # ~60-line orchestrator: state wiring + layout
├── hooks/
│   ├── useISSPosition.js          # Polls /api/iss/position every 5 s
│   ├── useISSTrack.js             # Polls /api/iss/track every 60 s
│   ├── useISSVisibility.js        # Polls /api/iss/visible every 15 s
│   ├── useISSPasses.js            # Fetches /api/iss/passes on observer/days change
│   └── useWindowSize.js           # Window resize listener
└── components/
    ├── Globe.jsx                  # react-globe.gl; ISS 3D model, footprint, track paths
    ├── ISSStatus.jsx              # Top-left live telemetry panel
    ├── LocationInput.jsx          # Top-right city search + geolocation + visibility badge
    ├── PassInfo.jsx               # Bottom-right pass list + day selector
    └── Legend.jsx                 # Bottom-left colour key
```

---

## Architecture

### Data flow

```
wheretheiss.at ──→ position_service ──→ /api/iss/position ──→ useISSPosition    ──→ ISSStatus + Globe
Celestrak TLE  ──→ tle/cache        ──→ track_service     ──→ /api/iss/track    ──→ useISSTrack      ──→ Globe
                                    ──→ pass_service      ──→ /api/iss/passes   ──→ useISSPasses     ──→ PassInfo
                                    ──→ visibility_service──→ /api/iss/visible  ──→ useISSVisibility ──→ LocationInput
Nominatim      ──→ geocode_service  ──→ /api/geocode       ──→ LocationInput
```

### Polling intervals

| Data | Endpoint | Interval |
|------|----------|----------|
| ISS position | `/api/iss/position` | 5 s |
| Orbital track | `/api/iss/track` | 60 s |
| Visibility check | `/api/iss/visible` | 15 s |
| Pass predictions | `/api/iss/passes` | On observer or days change |

---

## API reference

| Method | Path | Params | Description |
|--------|------|--------|-------------|
| GET | `/api/health` | — | Liveness check |
| GET | `/api/iss/position` | — | Live ISS position from wheretheiss.at |
| GET | `/api/iss/track` | `minutes_back`, `minutes_forward`, `step_sec` | TLE-based ground track |
| GET | `/api/iss/passes` | `lat`, `lon`, `days` (1–7) | Upcoming passes above 10° elevation |
| GET | `/api/iss/visible` | `lat`, `lon` | Current visibility for observer |
| GET | `/api/geocode` | `q` | Nominatim city search proxy |

---

## External APIs

| Service | URL | Notes |
|---------|-----|-------|
| wheretheiss.at | `https://api.wheretheiss.at/v1/satellites/25544` | Max 1 req/s, 350 req/5 min |
| Celestrak | `https://celestrak.org/NORAD/elements/gp.php?CATNR=25544&FORMAT=TLE` | Cache ≥ 6 hours |
| Nominatim | `https://nominatim.openstreetmap.org/search` | Must send `User-Agent` header |

---

## ISS visibility logic

The ISS is naked-eye visible when **all three** conditions hold simultaneously:

1. **ISS in daylight** — `visibility == "daylight"` from wheretheiss.at
2. **Observer in darkness** — after dusk / before dawn, computed with Astral
3. **Observer within footprint** — `geodesic(iss_pos, obs_pos).km < footprint_km`

---

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `ALLOWED_ORIGINS` | `http://localhost:5173,...` | Comma-separated CORS origins for backend |
| `VITE_API_BASE_URL` | `""` (same origin) | API host for frontend; set in production |

---

## Deployment

**Backend:** set `ALLOWED_ORIGINS` to your production frontend URL(s).

**Frontend:** set `VITE_API_BASE_URL` to your production API host, then `npm run build` and serve `dist/`.
