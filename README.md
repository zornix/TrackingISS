# Satellite Stalker 🛰️

> "What's flying over my house tonight?" — answered by an agent that
> reasons, backed by orbital math that never hallucinates.

## The Problem

Satellite pass data is public but hostile: TLE sets, UTC timestamps,
azimuth tables. Existing trackers show you *data*; none answer a human
question like "what can my kids actually see tonight?"

## The Solution

A strict two-layer design where **deterministic tools own all the math and
the agent owns intent, judgment, and narration** — the agent never generates
a coordinate, time, elevation, or brightness value.

- **Deterministic layer (MCP server):** TLE fetch from CelesTrak (file-cached,
  6-hour TTL, Starlink truncated to the first 100 sats so propagation stays
  fast), SGP4 propagation via skyfield, pass computation, and a **three-condition
  visibility test** — a pass counts as visible only when the satellite is
  *sunlit*, the observer is *in darkness*, and the peak *elevation clears the
  threshold* (default 10°). See `backend/orbital.py`, `mcp_server/server.py`,
  and `mcp_server/tle_cache.py`.
- **Agent layer (Google ADK):** translates fuzzy intent into parameters
  ("tonight" → ~12 h, "easy for kids" → higher minimum elevation), chains and
  widens searches on weak results (visual → stations → starlink), ranks the
  candidates, recommends exactly one pass, narrates it for humans, and adapts
  to follow-ups. See `agent/agent.py` and the ranking heuristics in
  `agent/skills/pass-ranking/SKILL.md`.

The React frontend renders the recommended pass as a sky-chart arc in
`frontend/src/SkyDome.jsx`, driven by the chat panel in
`frontend/src/Chat.jsx`.

## Architecture

[5-min excalidraw box-and-arrow screenshot — do not hand-craft]

```
Chat UI (React) ──► FastAPI /api/chat ──► ADK Agent ──► MCP server (stdio)
                                                         ├── tle_cache (CelesTrak, file cache, 6h TTL)
                                                         └── orbital.py (skyfield: SGP4, passes, visibility)
SkyDome.jsx (centerpiece) ◄── pass track from the agent's recommended pass
```

## Course Concepts Used

1. **ADK agent** — single agent + `MCPToolset` over stdio (`agent/agent.py`)
2. **MCP server** — 4 read-only tools over stdio (`mcp_server/server.py`,
   `mcp_server/tle_cache.py`)
3. **Security** — read-only public data; **zero API keys for data sources**
   (CelesTrak and Nominatim are both keyless); geocoded coordinates rounded to
   2 decimals (~1 km) and the precise location is never persisted; and the
   agent **cannot fabricate numbers** because the tools own all math
   (`backend/orbital.py`).
4. **Agent Skill** — pass-ranking heuristics
   (`agent/skills/pass-ranking/SKILL.md`)

## Quickstart

The one secret you need is a Gemini key for the agent; everything else — the
telemetry, geocode proxy, pass math, and sky dome — runs without any keys.

```bash
export GOOGLE_API_KEY=...   # required for the agent; everything else runs without it

# Backend: telemetry, geocode proxy, and the /api/chat agent endpoint
# (the agent launches the MCP server over stdio). Runs with cwd=backend.
pip install -r backend/requirements.txt
cd backend && python3 -m uvicorn main:app --reload --port 8000

# Frontend: UI on :5173, proxies /api → :8000
npm install --prefix frontend && npm run dev --prefix frontend
```

Then open <http://localhost:5173> and ask "What's flying over tonight?".

### Smoke tests

```bash
python3 -m pytest tests/ -v
```

## Demo

[video link] — vague query → widened search → ranked pick → sky dome →
constraint change → new pick.

## What I'd Build Next

Magnitude-accurate brightness (phase-angle photometry instead of a lookup),
push alerts before a good pass, and multi-observer planning.
