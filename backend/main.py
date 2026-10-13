"""
FastAPI app factory: CORS middleware + router registration.

Also hosts the Satellite Stalker agent endpoint (POST /api/chat, Phase 4),
which drives the Google ADK agent in ``agent/agent.py`` over an MCP stdio
connection. Everything imports and the app starts even without GOOGLE_API_KEY;
only the actual /api/chat agent call requires it.
"""
import json
import os
import sys
import uuid
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from google.genai import types
from pydantic import BaseModel

from routers.geo import router as geo_router
from routers.iss import router as iss_router

# agent/ is a sibling of backend/. Put the repo root on sys.path so the agent
# package imports whether uvicorn runs from backend/ or from the repo root.
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from agent.agent import APP_NAME, build_runner  # noqa: E402
from mcp_server import server as stalker_tools  # noqa: E402

load_dotenv()

app = FastAPI(title="ISS Tracker API", version="0.1.0")

_raw_origins = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://localhost:4173,http://localhost:5175",
)
ALLOWED_ORIGINS = [o.strip() for o in _raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


# --- Satellite Stalker agent (Phase 4) --------------------------------------
_CHAT_USER_ID = "web"

# ONE Runner + session service at module scope, so conversation context
# persists across turns per session_id. Building these is side-effect free and
# does NOT require GOOGLE_API_KEY (the MCP subprocess launches lazily, and the
# LLM is only contacted when a request is actually served).
_runner, _session_service = build_runner()


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


class TrackPoint(BaseModel):
    time_iso: str
    az_deg: float
    el_deg: float


class ChatResponse(BaseModel):
    reply: str
    session_id: str
    track: Optional[list[TrackPoint]] = None
    visible: Optional[bool] = None


def _coerce_tool_result(resp) -> dict:
    """Normalize an ADK/MCP function response into the tool's own dict.

    ADK returns ``CallToolResult.model_dump()`` for MCP tools, so the payload
    may arrive as a JSON string, as ``{"structuredContent": {...}}``, as
    ``{"content": [{"text": "<json>"}]}``, or already as the plain dict. Handle
    all shapes and return ``{}`` if nothing parses.
    """
    if resp is None:
        return {}
    if isinstance(resp, str):
        try:
            resp = json.loads(resp)
        except (ValueError, TypeError):
            return {}
    if not isinstance(resp, dict):
        return {}

    if isinstance(resp.get("structuredContent"), dict):
        data = resp["structuredContent"]
    elif isinstance(resp.get("content"), list):
        data = {}
        for item in resp["content"]:
            text = item.get("text") if isinstance(item, dict) else None
            if not text:
                continue
            try:
                parsed = json.loads(text)
            except (ValueError, TypeError):
                continue
            if isinstance(parsed, dict):
                data = parsed
                break
    else:
        data = resp

    # FastMCP wraps non-object returns under {"result": ...}; unwrap if needed.
    if isinstance(data, dict) and set(data) == {"result"} and isinstance(
        data["result"], dict
    ):
        data = data["result"]
    return data if isinstance(data, dict) else {}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    if not (os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")):
        raise HTTPException(
            status_code=503,
            detail="GOOGLE_API_KEY (or GEMINI_API_KEY) not set — export it to enable the agent",
        )

    session_id = req.session_id or str(uuid.uuid4())
    try:
        session = await _session_service.get_session(
            app_name=APP_NAME, user_id=_CHAT_USER_ID, session_id=session_id
        )
        if session is None:
            await _session_service.create_session(
                app_name=APP_NAME, user_id=_CHAT_USER_ID, session_id=session_id
            )

        reply_parts: list[str] = []
        track_points: Optional[list[dict]] = None
        track_norad = None
        last_passes = None
        last_observer = None

        new_message = types.Content(
            role="user", parts=[types.Part(text=req.message)]
        )
        async for event in _runner.run_async(
            user_id=_CHAT_USER_ID,
            session_id=session_id,
            new_message=new_message,
        ):
            for fc in event.get_function_calls():
                if fc.name == "get_pass_track" and fc.args:
                    track_norad = fc.args.get("norad_id", track_norad)
            for fr in event.get_function_responses():
                data = _coerce_tool_result(fr.response)
                if fr.name == "get_pass_track" and isinstance(
                    data.get("points"), list
                ):
                    track_points = [
                        {
                            "time_iso": p["time_iso"],
                            "az_deg": p["az_deg"],
                            "el_deg": p["el_deg"],
                        }
                        for p in data["points"]
                        if isinstance(p, dict)
                        and {"time_iso", "az_deg", "el_deg"} <= p.keys()
                    ]
                elif fr.name == "get_visible_passes" and isinstance(
                    data.get("passes"), list
                ):
                    last_passes = data["passes"]
                    last_observer = data.get("observer")
            # The model narrates in ordinary events BEFORE its last one (e.g.
            # the recommendation text precedes the get_pass_track call), so
            # collect every model-authored text part rather than keeping only
            # the final event — that final event is often just a sign-off.
            if (
                event.content
                and event.content.parts
                and getattr(event, "author", None) != "user"
                and not getattr(event, "partial", False)
            ):
                text = "".join(
                    p.text
                    for p in event.content.parts
                    if p.text and not getattr(p, "thought", False)
                )
                if text.strip():
                    reply_parts.append(text.strip())

        visible = None
        if track_norad is not None and last_passes:
            for p in last_passes:
                if isinstance(p, dict) and p.get("norad_id") == track_norad:
                    visible = p.get("visible")
                    break

        # Demo-safety fallback: the model sometimes narrates a recommendation
        # but skips get_pass_track, leaving the sky dome blank. When a pass
        # search happened this turn, draw the top-ranked pass (same ranking the
        # MCP tool uses) via the deterministic layer directly — no LLM involved.
        if track_points is None and last_passes and isinstance(last_observer, dict):
            try:
                if len(last_passes) > 0:
                    best = min(last_passes, key=stalker_tools._pass_rank_key)
                    data = stalker_tools.get_pass_track(
                        best["norad_id"],
                        best["rise"]["time_iso"],
                        best["set"]["time_iso"],
                        last_observer["lat"],
                        last_observer["lon"],
                    )
                    if data.get("points"):
                        track_points = data["points"]
                        visible = best.get("visible")
            except Exception:
                pass  # fallback only — never fail the reply over it

        return ChatResponse(
            reply="\n\n".join(reply_parts),
            session_id=session_id,
            track=track_points,
            visible=visible,
        )
    except HTTPException:
        raise
    except Exception as e:  # agent / tool failure
        raise HTTPException(status_code=502, detail=str(e))


app.include_router(iss_router)
app.include_router(geo_router)
