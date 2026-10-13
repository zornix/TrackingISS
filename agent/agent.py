"""
Satellite Stalker — Google ADK agent (Phase 4).

A single ADK ``LlmAgent`` whose only tools are the four MCP tools exposed by
``mcp_server/server.py`` over stdio. The agent owns intent, judgment, and
narration; the MCP tools own every number. See spec.md §2 (system prompt),
§1 (tool signatures), §0 (architecture).

Importing this module is side-effect free apart from constructing the agent
object: the MCP subprocess is only launched lazily on the first tool call, so
this imports (and the FastAPI app starts) cleanly even without GOOGLE_API_KEY.
"""
import os
import sys
from pathlib import Path

from google.adk.agents import LlmAgent
from google.adk.models.google_llm import Gemini
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools.mcp_tool import McpToolset, StdioConnectionParams
from google.genai import types as genai_types
from mcp import StdioServerParameters

# --- paths -------------------------------------------------------------------
_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent  # repo root; mcp_server/ and backend/ are siblings of agent/
_MCP_SERVER = _ROOT / "mcp_server" / "server.py"
_SKILL = _HERE / "skills" / "pass-ranking" / "SKILL.md"

APP_NAME = "satellite-stalker"

# --- system prompt: spec §2, VERBATIM ---------------------------------------
# Copied byte-for-byte from spec.md §2. Do not paraphrase.
SYSTEM_PROMPT = """You are Satellite Stalker, an agent that tells people what's flying over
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
methodology. One short paragraph + the key facts. No bullet walls."""

# --- appended guidance -------------------------------------------------------
# (a) the pass-ranking skill, read at import time
try:
    _SKILL_TEXT = _SKILL.read_text(encoding="utf-8").strip()
except FileNotFoundError:  # pragma: no cover - skill ships alongside this file
    _SKILL_TEXT = ""

# (b) one line clarifying brightness_score direction + the timezone field
_TOOL_NOTES = (
    "TOOL NOTES:\n"
    "- brightness_score is magnitude-style, so LOWER = BRIGHTER (rank it "
    "ascending: ISS ~ -1.8 beats a dim satellite ~ 4).\n"
    "- get_visible_passes returns a top-level `timezone` field (an IANA name "
    "like \"America/Los_Angeles\"); use it to convert the UTC times to the "
    "observer's local time when you narrate.\n"
    "- Whenever you recommend a pass, you MUST call get_pass_track for it "
    "(norad_id + its rise/set time_iso) in the same turn — the sky-dome UI "
    "draws your recommendation from that call and stays blank without it."
)

INSTRUCTION = "\n\n".join(
    part for part in (SYSTEM_PROMPT, _SKILL_TEXT, _TOOL_NOTES) if part
)

# --- MCP toolset (stdio) -----------------------------------------------------
# Launch the MCP server as: [sys.executable, "<abs>/mcp_server/server.py"].
_mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[str(_MCP_SERVER)],
        ),
        timeout=30.0,
    ),
)

# --- the agent (ADK convention: module-level `root_agent`) -------------------
# Default model: one agent turn is ~6 LLM requests (one per tool round) and the
# free tier allows only 5/min for gemini-2.5-flash, which can't finish a turn.
# gemini-2.0-flash has 15/min AND chains tools reliably (2.5-flash-lite kept
# returning empty responses mid-turn). Override with GOOGLE_GENAI_MODEL if you
# have a paid key. retry_options absorbs transient 429s instead of failing.
_model = Gemini(
    model=os.environ.get("GOOGLE_GENAI_MODEL", "gemini-3.1-flash-lite"),
    retry_options=genai_types.HttpRetryOptions(
        attempts=6, initial_delay=5, max_delay=60
    ),
)

root_agent = LlmAgent(
    name="satellite_stalker",
    model=_model,
    description=(
        "Tells people what satellites are flying over their location and when "
        "they can actually see them."
    ),
    instruction=INSTRUCTION,
    tools=[_mcp_toolset],
)


def build_runner() -> tuple[Runner, InMemorySessionService]:
    """Build a Runner (+ its session service) around ``root_agent``.

    The /chat route holds ONE of these at module scope so conversation context
    persists across turns per session_id. Returns the runner and the session
    service explicitly so callers can create sessions without reaching into
    runner internals.
    """
    session_service = InMemorySessionService()
    runner = Runner(
        app_name=APP_NAME,
        agent=root_agent,
        session_service=session_service,
    )
    return runner, session_service
