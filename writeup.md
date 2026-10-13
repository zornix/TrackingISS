# Satellite Stalker Writeup

> "What's flying over my house tonight?" answered by an agent that reasons in plain English, backed by orbital tools that never hallucinate.

## Core Concept and Value

Satellite Stalker turns raw satellite pass prediction into a human conversation. Instead of asking users to interpret TLE data, UTC timestamps, azimuth bearings, elevation tables, and sunlight conditions, it lets them ask natural questions like:

> Anything cool flying over tonight near Sacramento that I can show my kids?

The project is built around one core idea: **deterministic tools own every numerical fact, and the agent owns intent, judgment, and narration.** The agent never invents coordinates, times, brightness, elevation, or pass tracks. It calls read-only tools for those facts, then decides which pass is most useful for the user and explains it in a way a person can act on.

This makes the agent central to the solution rather than decorative. A normal satellite tracker can show a table of passes. Satellite Stalker decides what the user meant by "tonight," "easy for kids," "not too late," or "anything cool," searches across candidate satellite groups, widens the search when results are weak, ranks the passes, recommends exactly one best option, and keeps context across follow-up questions.

## Problem Statement

Satellite visibility is public, but it is not friendly.

The raw ingredients are available: TLE catalogs from CelesTrak, orbital propagation libraries, observer coordinates, sunlit/shadow state, and pass windows. The problem is that these ingredients are usually presented as data products rather than answers. A user might see a row that says a satellite rises at 04:17 UTC at 312 degrees azimuth, peaks at 26 degrees elevation, and sets at 91 degrees. That is technically useful, but it does not answer the real question:

> Is this actually worth standing outside for?

For families, students, teachers, and casual skywatchers, the hard part is not just computing a pass. It is deciding whether the pass is visible, whether it is bright enough, whether it is high enough above trees and rooftops, whether the time is reasonable, and how to look for it in the sky.

Satellite Stalker solves that gap by combining reliable orbital math with an agent that can interpret fuzzy human constraints.

## Why Agents?

Agents are useful here because the task is not a single API lookup. It is an intent-driven planning loop.

A user might ask for "something visible tonight," then clarify "before bedtime," then ask "what about Saturday?" The right behavior requires memory, parameter translation, tool use, ranking, and adaptation. Satellite Stalker uses an agent to:

- Translate fuzzy phrases into search parameters, such as "tonight" to a 12-hour window or "easy for kids" to a higher minimum elevation.
- Call deterministic MCP tools for geocoding, pass prediction, and pass track sampling.
- Judge weak results and widen the search from bright visual satellites to space stations or Starlink candidates.
- Rank passes by true visibility, brightness score, peak elevation, and time.
- Recommend one headline pass instead of dumping a table.
- Explain directions in human terms like "face northwest" and "about two-thirds up the sky."
- Handle follow-ups while preserving the user's location and constraints.

The agent is not trusted with physics. It is trusted with orchestration and communication. That split is the main design decision of the project.

## Architecture

```mermaid
flowchart LR
    User[User asks a natural-language skywatching question]
    UI[React Chat UI]
    API[FastAPI /api/chat]
    Agent[Google ADK Agent]
    MCP[MCP Server over stdio]
    Geo[geocode]
    Passes[get_visible_passes]
    Overhead[get_overhead_now]
    Track[get_pass_track]
    Orbital[Deterministic orbital layer]
    Cache[CelesTrak TLE cache]
    Skyfield[Skyfield SGP4 propagation]
    Visibility[3-condition visibility test]
    Dome[SkyDome.jsx pass arc]

    User --> UI --> API --> Agent --> MCP
    MCP --> Geo
    MCP --> Passes
    MCP --> Overhead
    MCP --> Track
    Passes --> Orbital
    Overhead --> Orbital
    Track --> Orbital
    Orbital --> Cache
    Orbital --> Skyfield
    Orbital --> Visibility
    API --> Dome
```

_For the final submission, this diagram can be exported as an image or replaced with an Excalidraw screenshot._

The system has three major layers:

1. **Frontend:** A React/Vite interface with a chat panel, existing ISS globe context, and a raw-SVG sky dome. The sky dome projects azimuth/elevation points into a circular sky chart, with the horizon on the rim and zenith in the center.

2. **Agent API:** A FastAPI `POST /api/chat` endpoint runs the Google ADK agent, keeps a session ID for multi-turn context, and extracts the selected pass track from MCP tool responses so the frontend can visualize it.

3. **MCP and orbital tools:** A read-only MCP server exposes four tools. The tools validate inputs, fetch cached TLEs, call pure orbital functions, and return structured results. The actual math lives in `backend/orbital.py`, using Skyfield for SGP4 propagation and a three-condition visibility test.

The visibility test is intentionally strict. A pass is only marked visible if:

- The satellite is sunlit.
- The observer is in darkness.
- The pass clears the requested elevation threshold.

That prevents the agent from recommending technically overhead but unwatchable passes.

## Demo

_Add the final screenshot, GIF, or video link here._

Recommended demo flow:

1. Ask: "Anything cool flying over tonight near Sacramento? I want to show my kids."
2. The agent geocodes the location, maps "tonight" to a shorter search window, raises the elevation threshold for a kid-friendly pass, and calls `get_visible_passes`.
3. If the initial results are weak, the agent widens the search and explains why.
4. The agent recommends one pass, describes where to face, when to look, how high it climbs, and what tradeoffs matter.
5. The frontend draws the selected pass in the sky dome from the `get_pass_track` tool output.
6. Ask a follow-up like: "That is too late. Anything before 8:30?"
7. The agent keeps the location, adjusts constraints, re-calls the tools, and recommends a new best pass.

Video link: _add final demo URL here_

## The Build

Satellite Stalker was built as an extension of an ISS tracking app, with a new agentic layer added around deterministic orbital utilities.

Technologies used:

- **Google ADK:** Runs the main `satellite_stalker` LLM agent.
- **MCP over stdio:** Gives the agent a small read-only tool surface for geocoding, satellite pass prediction, overhead snapshots, and pass track sampling.
- **FastAPI:** Hosts existing ISS endpoints and the new `/api/chat` agent endpoint.
- **Skyfield:** Performs SGP4 orbital propagation from TLE data.
- **CelesTrak:** Provides public satellite TLE catalogs.
- **Nominatim/OpenStreetMap:** Resolves human place names to approximate coordinates.
- **React, Vite, and Tailwind:** Power the browser UI.
- **Raw SVG:** Draws the sky dome without adding a charting dependency.
- **Pytest:** Covers the deterministic orbital and agent-supporting behavior.

The build was organized around risk. First, the deterministic orbital layer and TLE cache were made reusable so the project did not depend on live network calls during every demo. Then the MCP server exposed a narrow tool interface. After that, the ADK agent was connected to those tools with a strict system prompt and a pass-ranking skill. Finally, the frontend chat and sky dome were wired to the agent response so the recommendation becomes visual.

## Agent Design

The agent prompt enforces a hard boundary:

> The agent never computes, estimates, or guesses coordinates, times, elevations, or brightness. If a tool did not return it, the agent does not say it.

That rule keeps the project trustworthy. The agent can still be intelligent, but its intelligence is applied to:

- Understanding the user's request.
- Choosing tool parameters.
- Re-querying when results are thin.
- Ranking and summarizing results.
- Explaining the result in human language.

The pass-ranking skill gives the agent an explicit decision policy:

1. Visible passes beat invisible passes.
2. Lower brightness score is better because the score follows astronomical magnitude.
3. Higher peak elevation is better because it clears trees, buildings, and haze.
4. Earlier passes win ties.
5. Kid-friendly passes prefer high elevation and earlier local start times.

This keeps the agent from behaving like a generic chatbot. It behaves like a skywatching assistant with a consistent recommendation strategy.

## Innovation and Track Relevance

The innovation is not just predicting satellite passes. The interesting part is the hybrid agent architecture:

- The agent interprets ambiguous human intent.
- The tools provide verifiable orbital facts.
- The MCP boundary makes the tool contract explicit and inspectable.
- The UI turns the selected tool result into an immediate visual guide.

This fits an agents-focused track because the core user value comes from agentic behavior: multi-step tool use, contextual follow-up handling, search widening, ranking, and explanation. Without the agent, the app is a satellite tracker. With the agent, it becomes a personal observing assistant.

## Security, Privacy, and Reliability

The tool layer is read-only. It does not write to production databases or mutate external systems. Data sources are public and keyless except for the LLM provider key needed to run the agent.

For privacy, geocoded coordinates are rounded to two decimal places, roughly city/neighborhood precision, before being returned by the MCP tool. The app does not need to store a precise home address to answer the user's question.

For reliability, TLE data is cached locally with a six-hour TTL, and the agent is not allowed to fabricate numbers when a tool fails or omits a value. This makes failures visible instead of quietly producing plausible but wrong astronomy.

## Project Journey

The project started from a simple ISS tracker and became a broader satellite-observing assistant. The main challenge was deciding where the agent should and should not be trusted.

Early designs could have let the model explain satellite data freely, but that would risk hallucinated times, directions, or visibility claims. The final architecture uses the agent where language models are strongest: interpreting messy human requests and communicating tradeoffs. It uses deterministic code where precision matters: orbital propagation, sunlight state, local darkness, and sky-path geometry.

That division made the project easier to test, easier to demo, and easier to trust.

## What I Would Build Next

Future improvements would include magnitude-accurate brightness modeling using phase angle and observer geometry, push alerts before strong passes, weather and cloud-cover filtering, and multi-observer planning for classrooms or group events.

