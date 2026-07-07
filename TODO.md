# ISS Tracker — Feature Roadmap

## Feature A: "Follow ISS" Toggle

**Goal:** A toggle button that, when active, smoothly pans the globe to keep the ISS
centred on every position poll cycle.

### What to build
- `App.jsx` — add `followISS` boolean state (default `false`). Pass it and a setter down
  to the relevant components.
- `Globe.jsx` — add a `followISS` prop. Add a `useEffect` that fires whenever
  `issPosition` changes **and** `followISS` is `true`. Inside it, call:
  ```js
  globeRef.current.pointOfView(
    { lat: issPosition.latitude, lng: issPosition.longitude, altitude: 2.5 },
    1200, // tween duration — slightly shorter than the 5 s poll interval
  )
  ```
  This is separate from (and replaces on subsequent polls) the existing one-shot
  `useEffect` at line 59 that only fires on first load.
- UI control — add a small toggle pill to `Legend.jsx` (or a standalone
  `FollowToggle.jsx`). Style with the existing `.glass-sm` class and `text-iss-cyan`
  accent. Label: "Follow ISS".

### Notes
- The tween duration (1 200 ms) leaves ~3.8 s for the user to manually drag before
  the next poll snaps back — feels natural.
- When the user manually drags the globe, set `followISS` to `false` automatically by
  listening to the GlobeGL `onZoom`/`onRotate` callback (or simply let the toggle be
  manual-only for v1).

---

## Feature B: Night-mode Globe Texture

**Goal:** Swap the globe image between the "city lights" night texture and the
Blue Marble day texture depending on whether it is currently daytime at the
observer's location.

### Texture URLs (both from `unpkg.com/three-globe`)
| Mode | File |
|------|------|
| Night (current) | `earth-night.jpg` |
| Day | `earth-blue-marble.jpg` |

### What to build
- `App.jsx` — derive `isObserverDay` from the observer's local time.
  Use the observer's `lon` to compute UTC offset (`lon / 15`), then check if
  local hour is between 06:00–20:00. This is a pure JS calculation — no backend
  call needed.
  ```js
  function isLocalDay(lon) {
    const utcHour = new Date().getUTCHours() + new Date().getUTCMinutes() / 60
    const localHour = (utcHour + lon / 15 + 24) % 24
    return localHour >= 6 && localHour < 20
  }
  ```
  If `observer` is null, default to `false` (keep night texture).
- `Globe.jsx` — accept a `dayMode` boolean prop. Derive `globeImageUrl` inside the
  component:
  ```js
  const globeImageUrl = dayMode
    ? '//unpkg.com/three-globe/example/img/earth-blue-marble.jpg'
    : '//unpkg.com/three-globe/example/img/earth-night.jpg'
  ```
  Pass it to `<GlobeGL globeImageUrl={globeImageUrl} …>`.
- The texture re-evaluates whenever `observer` or the poll tick changes. No extra
  polling is needed — recompute `isLocalDay` on every ISS position tick (every 5 s).

### Notes
- The longitude-based UTC offset is an approximation (ignores DST and political TZ
  boundaries) but is accurate enough for a visual day/night cue.
- If you want precision, pipe the `is_nighttime` value already computed in
  `backend/utils/astronomy.py` through the `/api/iss/visible` response — add a
  `observer_night: bool` field and read it in `useISSVisibility`.

---

## Feature C: TypeScript Migration

**Goal:** Migrate the frontend from `.js`/`.jsx` to `.ts`/`.tsx` for better type
safety, autocomplete, and refactoring support.

### Phase 1 — Tooling (no code changes yet)
1. Install deps:
   ```bash
   npm install -D typescript @types/react @types/react-dom
   ```
2. Generate `tsconfig.json`:
   ```bash
   npx tsc --init
   ```
   Key settings to set / confirm:
   ```json
   {
     "compilerOptions": {
       "target": "ES2020",
       "lib": ["ES2020", "DOM", "DOM.Iterable"],
       "module": "ESNext",
       "moduleResolution": "bundler",
       "jsx": "react-jsx",
       "strict": true,
       "noEmit": true,
       "skipLibCheck": true
     },
     "include": ["src"]
   }
   ```
3. Add `"typecheck": "tsc --noEmit"` to `package.json` scripts.
4. Vite already handles `.ts`/`.tsx` natively — no vite.config change needed.

### Phase 2 — Type definitions
Create `src/types.ts` with shapes for all API responses:
```ts
export interface ISSPosition {
  latitude: number
  longitude: number
  altitude: number
  velocity: number
  visibility: 'daylight' | 'eclipsed' | 'twilight'
  footprint: number
}

export interface TrackPoint {
  lat: number
  lon: number
  past: boolean
}

export interface Pass {
  rise: string     // ISO datetime
  peak: string
  set: string
  max_elevation: number
  duration_s: number
}

export interface Observer {
  lat: number
  lon: number
  name?: string
}
```

### Phase 3 — File-by-file rename (do in this order to minimise cascading errors)
| Old | New |
|-----|-----|
| `src/types.ts` | (already `.ts`) |
| `src/constants.js` | `constants.ts` |
| `src/api.js` | `api.ts` |
| `src/hooks/useWindowSize.js` | `useWindowSize.ts` |
| `src/hooks/useISSPosition.js` | `useISSPosition.ts` |
| `src/hooks/useISSTrack.js` | `useISSTrack.ts` |
| `src/hooks/useISSVisibility.js` | `useISSVisibility.ts` |
| `src/hooks/useISSPasses.js` | `useISSPasses.ts` |
| `src/components/Legend.jsx` | `Legend.tsx` |
| `src/components/PassInfo.jsx` | `PassInfo.tsx` |
| `src/components/ISSStatus.jsx` | `ISSStatus.tsx` |
| `src/components/LocationInput.jsx` | `LocationInput.tsx` |
| `src/components/Globe.jsx` | `Globe.tsx` |
| `src/App.jsx` | `App.tsx` |
| `src/main.jsx` | `main.tsx` |

Update `index.html` script src from `main.jsx` → `main.tsx`.

### Phase 4 — Fix type errors
Run `npm run typecheck` and fix each error:
- Add return types to hook functions.
- Type `useRef` as `useRef<GlobeInstance | undefined>(undefined)` (check
  `react-globe.gl` for its exported instance type).
- Replace any `any` introduced by `three.js` objects with proper Three.js types.

### Phase 5 — CI gate
Add to GitHub Actions (or local pre-commit hook):
```bash
npm run typecheck
```
so future regressions are caught before merge.
