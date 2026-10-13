# Satellite Stalker — Build Spec

> Kaggle 5-Day AI Agents Intensive capstone (Freestyle track). Hard budget: ~2.5 hours build + 5-min video.
> Core thesis: **deterministic tools own all math; the agent owns intent, judgment, and narration.**
> The agent NEVER generates coordinates, times, elevations, or brightness values.

## 0. Architecture (locked — do not reopen)

```
Chat UI (React) ──► FastAPI /chat ──► ADK Agent ──► MCP server (stdio)
                                                     ├── tle_cache (CelesTrak, file cache, 6h TTL)
                                                     └── orbital.py (skyfield: SGP4, passes, visibility)
Globe.jsx (context view, reused) ──► existing FastAPI endpoints
SkyDome.jsx (centerpiece)        ──► pass track from agent's recommended pass
```

- **Language:** Python MCP server with skyfield (reuses debugged pass logic from existing ISS Tracker backend). NOT satellite.js.
- **Agent:** Google ADK, single agent + `MCPToolset` over stdio. Exposed via one `POST /chat` route inside the existing FastAPI process (no new ports, no CORS).
- **Reuse:** existing FastAPI backend (telemetry, Nominatim proxy, skyfield pass prediction, 3-condition visibility test), React/Vite/Tailwind shell, react-globe.gl globe.

## 1. MCP Server — 4 Tools

All tools read-only. No API keys anywhere (CelesTrak + Nominatim are keyless). Server validates lat ∈ [−90, 90], lon ∈ [−180, 180]. Geocode results rounded to 2 decimals (~1 km) before anything persists.

```python
# 1. Workhorse — agent calls this for almost everything
get_visible_passes(
    lat: float, lon: float,
    hours_ahead: int = 24,           # agent maps "tonight" → ~12
    min_elevation_deg: float = 10.0,
    group: str = "visual"            # "visual" | "stations" | "starlink"
) -> {
    "passes": [{
        "sat_name": str, "norad_id": int,
        "rise": {"time_iso": str, "az_deg": float, "compass": str},   # "NW"
        "peak": {"time_iso": str, "az_deg": float, "el_deg": float},
        "set":  {"time_iso": str, "az_deg": float, "compass": str},
        "duration_s": int,
        "visible": bool,              # 3-condition test: sat sunlit + observer dark + el > threshold
        "brightness_score": float
    }],
    "search_window": {"start_iso": str, "end_iso": str},
    "observer": {"lat": float, "lon": float}
}

# 2. Feeds globe context view (CUT #3 if short on time — delete tool too)
get_overhead_now(lat: float, lon: float, group: str = "visual")
    -> {"satellites": [{"sat_name", "norad_id", "lat", "lon", "alt_km", "el_deg", "az_deg", "sunlit": bool}]}

# 3. Feeds the sky-dome arc for the ONE recommended pass
get_pass_track(norad_id: int, start_iso: str, end_iso: str,
               lat: float, lon: float, step_s: int = 15)
    -> {"points": [{"time_iso", "az_deg", "el_deg"}]}

# 4. Wraps existing Nominatim proxy verbatim
geocode(query: str) -> {"lat": float, "lon": float, "display_name": str}
```

### Shortcuts (mandatory — these are anti-rabbit-hole decisions)
- **Brightness:** `brightness_score = intrinsic_mag_lookup[name] + elevation_bonus`. Hardcoded dict of ~10 famous objects (ISS −1.8, Tiangong 0.5, Hubble 2.0, Starlink ~4.0, default 3.5). No phase-angle photometry.
- **TLE cache:** fetch each CelesTrak group once → local file, 6-hour TTL. Build this FIRST so a network hiccup can't kill the recording.
- **Starlink:** truncate to first 100 sats of the group. Full ~7,000 is too slow to propagate.

## 2. Agent System Prompt (paste as-is)

```
You are Satellite Stalker, an agent that tells people what's flying over
their location and when they can actually see it.

HARD RULES:
- You NEVER compute, estimate, or guess coordinates, times, elevations, or
  brightness. All numbers come from tool calls. If a tool didn't return it,
  you don't say it.
- If the user hasn't given a location, ask once (or use geocode on whatever
  they gave you — "near Sacramento" is enough). Never assume a location.
- Times from tools are ISO/UTC. Always convert to the observer's local time
  when narrating, and say the timezone once.

WORKFLOW:
1. Translate fuzzy intent into parameters: "tonight" → hours_ahead=12,
   "this weekend" → 48-72, "easy for kids" → min_elevation_deg=30 (high
   passes are easier to spot), default group="visual".
2. Call get_visible_passes. Judge the results:
   - If 0-1 visible passes or all are low/dim, WIDEN: try group="stations",
     then group="starlink", or extend hours_ahead. Tell the user you're
     widening and why.
3. Rank by: visible=true first, then brightness_score, then peak elevation,
   then earliest time. Recommend exactly ONE pass as the headline. Mention
   1-2 runners-up in a single sentence.
4. Narrate for humans: "Face northwest around 9:14 PM — it rises there,
   climbs to 62° (about two-thirds up the sky), and sets southeast at 9:21."
   Use compass words, not degrees, for directions; use degrees only for
   elevation with a plain-language gloss.
5. Call get_pass_track for the recommended pass so the sky dome can draw it.
6. On follow-ups ("too late for the kids", "what about Saturday"), adjust
   parameters and re-call tools. Keep prior context (location persists).

STYLE: Confident, warm, brief. Lead with the recommendation, not the
methodology. One short paragraph + the key facts. No bullet walls.
```

## 3. File Structure (REUSE vs NEW)

```
satellite-stalker/
├── docker-compose.yml            # REUSE; do NOT containerize new pieces (cut #1)
├── backend/
│   ├── main.py                   # REUSE: telemetry, geocode proxy; ADD: POST /chat → ADK runner
│   └── orbital.py                # REFACTOR: pure functions imported by BOTH FastAPI and MCP
├── mcp_server/                   # NEW (~120 lines)
│   ├── server.py                 # mcp SDK, stdio, 4 tools → thin wrappers over orbital.py
│   └── tle_cache.py              # NEW: CelesTrak fetch, file cache, 6h TTL
├── agent/                        # NEW (~80 lines)
│   ├── agent.py                  # google-adk single agent + MCPToolset(stdio → mcp_server)
│   └── skills/pass-ranking/SKILL.md   # NEW: ~20 lines of ranking heuristics (rubric box)
├── frontend/
│   ├── src/Globe.jsx             # REUSE ~90%; optionally add multi-sat points (cut #3)
│   ├── src/SkyDome.jsx           # NEW centerpiece (~100 lines, raw SVG)
│   └── src/Chat.jsx              # NEW minimal chat panel → POST /chat (cut #5: use ADK CLI)
└── README.md                     # NEW (skeleton in §7)
```

## 4. Sky Dome (SkyDome.jsx)

**Projection:** `r = R * (90 − el) / 90`, `θ = az`; point → `x = cx + r·sin(az_rad)`, `y = cy − r·cos(az_rad)`. Zenith at center, horizon at rim, N top / E right (standard sky-chart convention).

**No library. Raw SVG in React:**
- 1 circle (horizon) + 2 faint circles (30°/60° elevation rings)
- 4 labels: N/E/S/W on the rim
- 1 `<polyline>` per pass through projected `(az, el)` points
- Dots + local-time labels at rise/peak/set
- Color: cyan solid = `visible`, gray dashed = in shadow; arrowhead at set end
- Cheap wow: dot animated along the polyline, 3s CSS animation (cut #4)

**Demo-safety rule:** build the dome against hardcoded fake track points FIRST; wire real data after.

## 5. Cut List (drop in this order when time runs out)

1. Docker for new pieces — run agent+MCP with plain `python`
2. Starlink group — "visual" + "stations" still demos widening
3. Globe multi-sat overlay — deletes tool #2; call the existing globe the "context view"
4. Animated dot on the dome
5. Chat UI panel — demo via ADK CLI runner side-by-side with the browser

**Never cut:** sky dome, widening-search behavior, MCP server, README.

## 6. Demo Script (5:00)

| Time | Beat |
|---|---|
| 0:00–0:30 | Problem + thesis. Architecture diagram on screen 5s. |
| 0:30–1:15 | Vague query: *"anything cool flying over tonight? I'm near Sacramento, want to show my kids."* Agent geocodes, maps tonight→12h, kids→min_el 30. ADK verbose/trace output visible. |
| 1:15–2:15 | Judgment: weak results → agent announces widening → stations group → re-call → ranks → recommends ONE pass. (Dry-run beforehand; if ISS is great that night, first ask a deliberately bad window like "tomorrow 1–3 PM".) |
| 2:15–3:15 | **Money shot:** sky dome draws the arc; rise/set labels match the agent's words. Linger. |
| 3:15–4:15 | Follow-up: *"9:14 is past bedtime — anything before 8:30, even if dimmer?"* Agent re-calls, recommends a dimmer pass, states the tradeoff. |
| 4:15–5:00 | Rubric walk, 15s each: MCP code, security slide, SKILL.md, README. End on dome. |

Record terminal + browser side-by-side throughout.

## 7. README Skeleton

```markdown
# Satellite Stalker 🛰️
> "What's flying over my house tonight?" — answered by an agent that
> reasons, backed by orbital math that never hallucinates.

## The Problem
Satellite pass data is public but hostile: TLE sets, UTC timestamps,
azimuth tables. Existing trackers show you *data*; none answer a human
question like "what can my kids actually see tonight?"

## The Solution
A strict two-layer design:
- **Deterministic layer (MCP server):** TLE fetch (CelesTrak, cached),
  SGP4 propagation via skyfield, pass computation, 3-condition visibility
  (satellite sunlit + observer in darkness + elevation > 10°).
- **Agent layer (Google ADK):** translates intent → parameters, chains and
  widens searches on weak results, ranks, recommends one pass, narrates,
  adapts to follow-ups. The agent never generates a number.

## Architecture
[5-min excalidraw box-and-arrow screenshot — do not hand-craft]

## Course Concepts Used
1. **ADK agent** — single agent + MCPToolset (`agent/agent.py`)
2. **MCP server** — 4 tools over stdio (`mcp_server/server.py`)
3. **Security** — read-only public data, zero API keys, lat/lon rounded to
   2dp, precise location never persisted, agent cannot fabricate numbers
   (tools own all math)
4. **Agent Skill** — pass-ranking heuristics (`agent/skills/pass-ranking/SKILL.md`)

## Quickstart
    pip install -r requirements.txt && npm i --prefix frontend
    python -m backend.main          # API + agent endpoint
    npm run dev --prefix frontend   # UI on :5173

## Demo
[video link] — vague query → widened search → ranked pick → sky dome →
constraint change → new pick.

## What I'd Build Next
Magnitude-accurate brightness, push alerts, multi-observer planning.
```

## 8. Build Order (de-risked)

1. **Phase 1 — Foundation (30 min):** `tle_cache.py` + refactor `orbital.py` into pure functions. Everything hangs off this; kills network risk first.
2. **Phase 2 — Dome (25 min):** `SkyDome.jsx` with hardcoded fake track. Demo-safe even if agent wiring runs long.
3. **Phase 3 — MCP (25 min):** `server.py`, 4 thin wrappers.
4. **Phase 4 — Agent (30 min):** `agent.py` + system prompt + `/chat` route + SKILL.md.
5. **Phase 5 — Wire + polish (20 min):** Chat.jsx, dome fed by real recommended pass, README, excalidraw diagram.
6. **Buffer (20 min)** → then record.

Each phase ends in a runnable, demoable state. Cut list applies within phases.
