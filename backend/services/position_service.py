"""
Real-time ISS position — proxied from wheretheiss.at.

wheretheiss.at rate-limits and fails intermittently, while the frontend polls
every 5 s (and /api/iss/visible hits it too). A tiny module-level cache keeps
the marker rock-solid: fresh responses are served for CACHE_TTL_S, and on
upstream failure the last-known position is returned instead of a 502.
"""
import time

import httpx

from config import WHERETHEISS_URL

CACHE_TTL_S = 4.0

_cache: dict | None = None
_cache_at: float = 0.0


async def get_current_position() -> dict:
    global _cache, _cache_at

    if _cache is not None and (time.monotonic() - _cache_at) < CACHE_TTL_S:
        return _cache

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(WHERETHEISS_URL)
            r.raise_for_status()
            data = r.json()
    except Exception:
        if _cache is not None:  # serve stale rather than 502
            return _cache
        raise

    _cache, _cache_at = data, time.monotonic()
    return data
