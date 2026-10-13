"""
Satellite Stalker — acceptance trace driver.

Sends the canonical vague query through the *same* runner path the /api/chat
route uses (``build_runner`` + ``run_async``) and prints a live TRACE of every
tool call, every tool response (truncated), the final reply, and whether a sky
dome track was captured. Use it to eyeball agent behavior from the terminal.

    python3 agent/driver.py

Requires GOOGLE_API_KEY to be exported (only the LLM call needs it).
"""
import asyncio
import json
import os
import sys
from pathlib import Path

# Allow `python3 agent/driver.py` from the repo root: put repo root on sys.path
# so the `agent` package (a sibling of backend/) imports.
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from agent.agent import APP_NAME, build_runner  # noqa: E402
from google.genai import types  # noqa: E402

QUERY = "anything cool tonight near Sacramento for my kids?"
USER_ID = "driver"
SESSION_ID = "driver-session"


def _truncate(obj, n: int = 200) -> str:
    try:
        s = json.dumps(obj, default=str)
    except (TypeError, ValueError):
        s = str(obj)
    return s if len(s) <= n else s[:n] + "…"


async def main() -> int:
    if not (os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")):
        print(
            "GOOGLE_API_KEY (or GEMINI_API_KEY) not set — export one to run the "
            "acceptance driver.\n"
            "  export GOOGLE_API_KEY=... && python3 agent/driver.py"
        )
        return 1

    runner, session_service = build_runner()
    await session_service.create_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID
    )

    print(f"QUERY: {QUERY}\n" + "-" * 72)
    reply_parts = []
    track_points = None
    new_message = types.Content(role="user", parts=[types.Part(text=QUERY)])

    async for event in runner.run_async(
        user_id=USER_ID, session_id=SESSION_ID, new_message=new_message
    ):
        for fc in event.get_function_calls():
            print(f"TRACE: call  {fc.name}({_truncate(fc.args, 200)})")
        for fr in event.get_function_responses():
            print(f"TRACE: reply {fr.name} -> {_truncate(fr.response, 200)}")
            if fr.name == "get_pass_track":
                resp = fr.response
                if isinstance(resp, str):
                    try:
                        resp = json.loads(resp)
                    except (ValueError, TypeError):
                        resp = {}
                if isinstance(resp, dict):
                    data = resp.get("structuredContent")
                    if not isinstance(data, dict):
                        data = resp
                    pts = data.get("points")
                    if isinstance(pts, list):
                        track_points = pts
        # Narration precedes the final event (which is often just a sign-off),
        # so collect every model-authored text part — same logic as /api/chat.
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

    print("-" * 72)
    print(f"FINAL REPLY:\n" + "\n\n".join(reply_parts))
    print("-" * 72)
    if track_points is not None:
        print(f"TRACK: captured {len(track_points)} points for the sky dome.")
    else:
        print("TRACK: no get_pass_track points captured this turn.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
