"""
Pass predictions — thin adapter over orbital.compute_passes that keeps the
legacy response shape the frontend already consumes.
"""
from datetime import datetime

import pytz

from orbital import compute_passes
from tle.cache import fetch_tle
from utils.astronomy import is_nighttime
from utils.geo import az_to_compass


async def get_passes(lat: float, lon: float, days: int = 3) -> list[dict]:
    """Return upcoming ISS passes above 10° elevation for the observer."""
    tle = await fetch_tle()
    result = compute_passes(
        [tle], lat, lon, hours_ahead=days * 24, min_elevation_deg=10.0
    )
    tz_name = result["timezone"]
    local_tz = pytz.timezone(tz_name)

    def to_local(iso: str) -> str:
        return datetime.fromisoformat(iso).astimezone(local_tz).isoformat()

    passes: list[dict] = []
    for p in result["passes"]:
        peak_dt = datetime.fromisoformat(p["peak"]["time_iso"])
        passes.append({
            "rise_utc": p["rise"]["time_iso"],
            "rise_local": to_local(p["rise"]["time_iso"]),
            "tz": tz_name,
            "peak_utc": p["peak"]["time_iso"],
            "peak_local": to_local(p["peak"]["time_iso"]),
            "max_elevation_deg": p["peak"]["el_deg"],
            "peak_azimuth_deg": p["peak"]["az_deg"],
            "peak_azimuth_dir": az_to_compass(p["peak"]["az_deg"]),
            "set_utc": p["set"]["time_iso"],
            "set_local": to_local(p["set"]["time_iso"]),
            "duration_sec": p["duration_s"],
            "nighttime_pass": is_nighttime(lat, lon, tz_name, peak_dt),
        })
    return passes
