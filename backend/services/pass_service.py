"""
Pass predictions — Skyfield find_events for a given observer and time window.
"""
from datetime import datetime, timezone

import pytz
from skyfield.api import wgs84

from tle.cache import get_satellite, ts
from utils.astronomy import is_nighttime
from utils.geo import az_to_compass, get_tz_name


async def get_passes(lat: float, lon: float, days: int = 3) -> list[dict]:
    """Return upcoming ISS passes above 10° elevation for the observer."""
    satellite = await get_satellite()
    tz_name = get_tz_name(lat, lon)
    local_tz = pytz.timezone(tz_name)

    t0 = ts.now()
    t1 = ts.tt_jd(t0.tt + days)
    observer = wgs84.latlon(lat, lon)

    try:
        times, events = satellite.find_events(observer, t0, t1, altitude_degrees=10.0)
    except Exception as e:
        raise RuntimeError(f"find_events failed: {e}")

    passes: list[dict] = []
    current: dict = {}

    for t, event in zip(times, events):
        utc_dt = t.utc_datetime()
        local_dt = utc_dt.astimezone(local_tz)

        if event == 0:  # rise
            current = {
                "rise_utc": utc_dt.isoformat(),
                "rise_local": local_dt.isoformat(),
                "tz": tz_name,
            }

        elif event == 1:  # culminate
            diff = satellite - observer
            topo = diff.at(t)
            alt, az, _ = topo.altaz()
            current["peak_utc"] = utc_dt.isoformat()
            current["peak_local"] = local_dt.isoformat()
            current["max_elevation_deg"] = round(float(alt.degrees), 1)
            current["peak_azimuth_deg"] = round(float(az.degrees), 1)
            current["peak_azimuth_dir"] = az_to_compass(float(az.degrees))

        elif event == 2:  # set
            if "rise_utc" not in current:
                current = {}
                continue

            current["set_utc"] = utc_dt.isoformat()
            current["set_local"] = local_dt.isoformat()

            rise = datetime.fromisoformat(current["rise_utc"]).replace(tzinfo=timezone.utc)
            sett = utc_dt.replace(tzinfo=timezone.utc)
            current["duration_sec"] = int((sett - rise).total_seconds())

            peak_dt_str = current.get("peak_utc", current["rise_utc"])
            peak_dt = datetime.fromisoformat(peak_dt_str).replace(tzinfo=timezone.utc)
            current["nighttime_pass"] = is_nighttime(lat, lon, tz_name, peak_dt)

            passes.append(current)
            current = {}

    return passes
