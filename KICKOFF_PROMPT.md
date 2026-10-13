# Claude Code Kickoff Prompt — Satellite Stalker

Paste everything below the line into Claude Code, started in the root of your existing ISS Tracker repo, with `spec.md` copied into the repo root first.

---

Read `spec.md` in the repo root — it is the complete, locked spec for this project. Do not reopen architecture decisions. This is a ~2.5-hour hackathon build; speed and demo-safety beat elegance, but every phase must end in a state I can run and show.

## Context

This repo is an existing, working ISS Tracker: FastAPI backend (`skyfield` pass prediction, three-condition visibility test, Nominatim geocode proxy, telemetry endpoint) + React/Vite/Tailwind frontend with a react-globe.gl 3D globe. We are extending it into "Satellite Stalker": a Google ADK agent over a local MCP server (stdio) that answers "what's flying over my house tonight?", plus a new SVG sky-dome view. Explore the existing backend and frontend briefly before writing anything, so you reuse rather than duplicate — the pass-prediction and visibility logic already exists and must become the shared core.

## Ground rules

- The agent NEVER computes numbers. All coordinates, times, elevations, brightness come from MCP tools. This invariant shapes every design choice.
- Follow spec.md §1 tool signatures and §2 system prompt exactly — they are paste-ready, not suggestions.
- Take spec.md's shortcuts as mandatory: hardcoded brightness lookup, file-cached TLEs with 6h TTL, Starlink truncated to 100 sats, raw SVG dome (no chart library).
- Testing: this is a hackathon, so no full TDD ceremony — but each phase below has acceptance checks. Write ONE small pytest smoke test per phase for the deterministic layer only (cache, orbital functions, MCP tool wrappers), run it, and show me it passing before moving on. No tests for UI or the agent's prose.
- Ask me before adding any dependency not already implied by spec.md (`mcp`, `google-adk`, existing requirements).
- If anything in the existing code contradicts the spec, tell me and propose the 5-minute resolution — don't silently rewrite working code.

## Build phases — complete in order, STOP after each acceptance check and wait for my go

### Phase 1 — Foundation (~30 min)
1. Create `mcp_server/tle_cache.py`: fetch CelesTrak group TLEs (`visual`, `stations`, `starlink`), write to local files, 6-hour TTL, serve from cache when fresh. Starlink truncated to first 100 sats.
2. Refactor the existing pass/visibility logic into `backend/orbital.py` as pure functions (inputs in, dicts out, no FastAPI imports) that BOTH the existing FastAPI routes and the future MCP server import. Existing endpoints must keep working unchanged.
3. Add the `brightness_score` function: hardcoded intrinsic magnitude dict (~10 famous objects, default 3.5) + elevation bonus.

**Acceptance:** smoke test proves (a) cache returns TLEs and respects TTL, (b) `get_visible_passes`-shaped call for a known lat/lon returns ≥1 pass with all fields from spec §1. Existing app still runs.

### Phase 2 — Sky Dome (~25 min)
1. Create `frontend/src/SkyDome.jsx` per spec §4: raw SVG, horizon + 30°/60° rings, N/E/S/W labels, polyline per pass, rise/peak/set dots with local-time labels, cyan-solid/gray-dashed visibility coloring, arrowhead at set end, 3s animated dot along the path.
2. Drive it with a HARDCODED fake pass track (a plausible NW→SE arc peaking at 62°). Mount it in the app next to the globe.

**Acceptance:** I can open the browser and see a correct-looking dome with the fake arc. N at top, E at right, rise/set on the rim.

### Phase 3 — MCP Server (~25 min)
1. Create `mcp_server/server.py` using the `mcp` Python SDK over stdio, exposing exactly the 4 tools from spec §1 as thin wrappers over `orbital.py` + `tle_cache.py` + the existing Nominatim proxy logic.
2. Input validation: lat/lon ranges, group whitelist. Geocode results rounded to 2 decimals.

**Acceptance:** smoke test (or MCP inspector / a short driver script) shows each tool returning spec-shaped JSON. `get_visible_passes` for Sacramento over 24h returns real passes.

### Phase 4 — ADK Agent (~30 min)
1. Create `agent/agent.py`: single google-adk agent, system prompt copied verbatim from spec §2, tools via `MCPToolset` launching `mcp_server/server.py` over stdio.
2. Add `POST /chat` to the existing FastAPI app that runs the agent (ADK runner) and returns its reply plus, when present, the recommended pass's track points (from its `get_pass_track` call) so the frontend can draw the dome. Session/context persists across turns per conversation.
3. Create `agent/skills/pass-ranking/SKILL.md` (~20 lines): ranking heuristics — visible first, brightness, peak elevation, earliest; kid-friendly = high elevation + before ~21:00 local; widen groups on thin results.

**Acceptance:** from the ADK CLI or a curl to `/chat`, the query "anything cool tonight near Sacramento for my kids?" produces: geocode call → get_visible_passes call → (widening if thin) → one recommended pass narrated with local times and compass words → get_pass_track called for it. Show me the trace.

### Phase 5 — Wire & Polish (~20 min)
1. Create `frontend/src/Chat.jsx`: minimal chat panel posting to `/chat`; when a response includes track points, replace the dome's fake data with them.
2. Only if trivially cheap: multi-sat points on the globe from `get_overhead_now`. Skip without asking if it takes more than 10 minutes.
3. Write `README.md` from the skeleton in spec §7, filled with real file paths and the actual quickstart commands for this repo.

**Acceptance:** full loop in the browser — type the vague query, watch the answer arrive, dome redraws with the real recommended pass.

## Time pressure protocol

If a phase overruns its budget by >50%, stop, tell me where you are, and apply spec §5's cut list in order (Docker for new pieces → Starlink → globe overlay → animated dot → chat UI). Never cut: sky dome, widening behavior, MCP server, README. A smaller finished project beats a bigger broken one.
