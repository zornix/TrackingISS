"""
Orbital track — TLE-based position sampling over a time window.
"""
from datetime import datetime, timedelta, timezone

from skyfield.api import wgs84

from tle.cache import get_satellite, ts


async def get_orbital_track(
    minutes_back: int = 45,
    minutes_forward: int = 45,
    step_sec: int = 60,
) -> list[dict]:
    satellite = await get_satellite()
    now_dt = datetime.now(tz=timezone.utc)
    track = []

    for delta_sec in range(-minutes_back * 60, minutes_forward * 60 + 1, step_sec):
        t = ts.from_datetime(now_dt + timedelta(seconds=delta_sec))
        geocentric = satellite.at(t)
        sub = wgs84.subpoint_of(geocentric)
        track.append({
            "lat": float(sub.latitude.degrees),
            "lon": float(sub.longitude.degrees),
            "past": delta_sec < 0,
        })

    return track
