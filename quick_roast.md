# Quick Roast

Based on what's actually in the code.

1. **It has two separate brains.** Phase 1 left `backend/tle/cache.py` and `visibility_service.py`. Then the agent work added `mcp_server/tle_cache.py` and `backend/orbital.py`, which do the same jobs again: TLE caching and the visibility test. They use different rules (the old one checks the ISS "footprint", the new one checks elevation). So the globe and the chatbot can disagree about whether you can see the ISS, and both are confident.

2. **Docker is broken.** `docker-compose.yml` builds only `./backend`, but `main.py` now imports `agent.agent` and `mcp_server`, which live outside that folder. `docker compose up` should crash on import. The README still says to use it.

3. **A comment contradicts the code.** A long note in `agent/agent.py` explains why gemini-2.0-flash is the right model. The next line defaults to `gemini-3.1-flash-lite`.

4. **One chat message can hang for minutes.** Retries are set to 6 attempts with up to 60s between them. On the free tier, the user stares at a spinner and assumes it's dead.

5. **The "hard rule" gets backup.** The system prompt says, in effect, "you MUST call get_pass_track." Then `/api/chat` has a fallback that calls it anyway because the model ignores that. The fallback reaches into the MCP server's private `_pass_rank_key` and ends in `except Exception: pass`. Having it isn't wrong, but it shows the prompt alone doesn't work.

6. **`_coerce_tool_result` is 40 lines of guessing.** It tries to work out what shape ADK returns tool results in, five different ways. That's a sign nobody checked what ADK actually sends back.

7. **Errors and sessions are sloppy.** Any failure returns `str(e)` straight to the browser. Chat history lives in `InMemorySessionService`, so it's lost on every restart. The backend also runs `--reload` in Docker, so it restarts whenever a file changes.

8. **The repo is cluttered.** It has two dev specs, `KICKOFF_PROMPT.md` and `spec.md`, plus a writeup, a `STACK_AND_FEATURES.md`, and `.serena` config. `CLAUDE.md` is deleted but still describes an `iss_service.py` that no longer exists.

## What's actually good

The core design is right. The LLM only handles wording and judgment, while deterministic Skyfield code produces every number. The rule that the agent may not state numbers it didn't get from a tool is the smart part. The sky dome arc is a nice touch.

## Fix first

- #2: Docker crashes on import.
- #1: two brains that can disagree.
