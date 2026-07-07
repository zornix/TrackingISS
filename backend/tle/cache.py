"""
TLE fetching and in-process 6-hour cache.
Also holds the shared Skyfield timescale instance.
"""
import time

import httpx
from skyfield.api import EarthSatellite, load

from config import TLE_URLS, TLE_TTL_SECONDS

# Shared timescale — expensive to create, reused everywhere
ts = load.timescale()

_tle_cache: dict = {"tle": None, "fetched_at": 0.0}


async def fetch_tle() -> tuple[str, str, str]:
    """Return (name, line1, line2), refreshing from Celestrak when stale."""
    now = time.monotonic()
    if _tle_cache["tle"] and now - _tle_cache["fetched_at"] < TLE_TTL_SECONDS:
        return _tle_cache["tle"]

    last_err: Exception | None = None
    async with httpx.AsyncClient(timeout=15) as client:
        for url in TLE_URLS:
            try:
                r = await client.get(url)
                r.raise_for_status()
                lines = [l.strip() for l in r.text.strip().splitlines() if l.strip()]
                if len(lines) >= 3:
                    tle = (lines[0], lines[1], lines[2])
                    _tle_cache["tle"] = tle
                    _tle_cache["fetched_at"] = now
                    return tle
            except Exception as e:
                last_err = e

    raise RuntimeError(f"Failed to fetch TLE from all sources: {last_err}")


async def get_satellite() -> EarthSatellite:
    name, l1, l2 = await fetch_tle()
    return EarthSatellite(l1, l2, name, ts)
