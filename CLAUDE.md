# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

ISS tracking app with a React + Vite frontend (3D globe) and a Python FastAPI backend.
The notebooks (`14_selenium.ipynb`, `15_ISS.ipynb`) are source-of-truth references for the ISS data approach.

## Commands

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload        # dev server on :8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev                      # dev server on :5173 (proxies /api → :8000)
npm run build
npm run preview
```

## Key APIs

### wheretheiss.at (documented — do NOT exceed 1 req/sec, 350 req / 5 min)
- Real-time position: `GET https://api.wheretheiss.at/v1/satellites/25544`
  - Returns: `latitude`, `longitude`, `altitude` (km), `velocity` (km/h), `visibility` (`daylight`/`eclipsed`/`twilight`), `footprint` (km)

### Celestrak (TLE data — cache for ≥ 6 hours)
- `https://celestrak.org/NORAD/elements/gp.php?CATNR=25544&FORMAT=TLE` (primary)
- `https://celestrak.org/NORAD/elements/supplemental/sup-gp.php?CATNR=25544&FORMAT=TLE` (fallback)
- **Note**: All pre-2022 `satcat/tle.php` and `SATCAT/TLE.php` URLs are permanently removed.

### Nominatim (geocoding proxy in backend — must send User-Agent header)
- `https://nominatim.openstreetmap.org/search?q=<city>&format=json`

## ISS Visibility Logic (from notebooks)

The ISS is naked-eye visible when **all three** conditions hold simultaneously:
1. **ISS in daylight** (`visibility == "daylight"` from wheretheiss.at)
2. **Observer in darkness** (after dusk / before dawn, computed with `astral`)
3. **Observer within ISS footprint** (`geopy.distance.geodesic(iss_pos, obs_pos).km < footprint`)

## Architecture

```
backend/
├── main.py          # FastAPI routes; CORS env: ALLOWED_ORIGINS
└── iss_service.py   # All business logic
    ├── _fetch_tle()         – cached TLE fetch (TTL 6 h)
    ├── get_current_position() – proxies wheretheiss.at
    ├── get_orbital_track()  – skyfield position sampling (±45 min default)
    ├── get_passes()         – skyfield find_events → rise/peak/set per pass
    ├── get_visibility()     – combines footprint + astral twilight check
    └── geocode_query()      – Nominatim proxy

frontend/src/
├── App.jsx          – root; owns all state; orchestrates polling intervals
├── api.js           – fetch wrappers (uses VITE_API_BASE_URL env var)
├── hooks/useISSPosition.js  – polls /api/iss/position every 5 s
└── components/
    ├── Globe.jsx        – react-globe.gl; ISS point, footprint polygon, track paths
    ├── ISSStatus.jsx    – top-left telemetry panel
    ├── LocationInput.jsx – top-right; debounced geocode + browser geolocation
    └── PassInfo.jsx     – bottom-right; upcoming pass list with date-fns formatting
```

## Polling / Refresh Strategy

| Data | Source | Interval |
|------|--------|----------|
| ISS position | wheretheiss.at | 5 s |
| Orbital track | TLE (skyfield) | 60 s |
| Visibility check | wheretheiss.at + astral | 15 s |
| Pass predictions | TLE (skyfield) | On observer change |

## Frontend Styling

Liquid-glass panels via `.glass` / `.glass-sm` utility classes defined in `index.css`.
Key Tailwind values: `backdrop-blur-xl`, `bg-white/5`, `border border-white/10`.
Accent color: `#00e5ff` (cyan) — `text-iss-cyan`, `glow-cyan` (text-shadow).

## Deployment Readiness

- Backend: set `ALLOWED_ORIGINS` env var (comma-separated) for production CORS.
- Frontend: set `VITE_API_BASE_URL` env var to point at the production API host.
