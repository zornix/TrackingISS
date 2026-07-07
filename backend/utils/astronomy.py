"""
Astronomy utilities: observer darkness check via Astral + pytz.
"""
from datetime import datetime

import pytz
from astral import LocationInfo
from astral.sun import sun as astral_sun


def is_nighttime(lat: float, lon: float, tz_name: str, dt: datetime) -> bool:
    """True if the observer is in astronomical darkness (before dawn / after dusk)."""
    try:
        local_tz = pytz.timezone(tz_name)
        local_dt = dt.astimezone(local_tz)
        loc = LocationInfo(timezone=tz_name, latitude=lat, longitude=lon)
        s = astral_sun(loc.observer, date=local_dt.date(), tzinfo=loc.timezone)
        return local_dt < s["dawn"] or local_dt > s["dusk"]
    except Exception:
        return True  # conservative fallback
