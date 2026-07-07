"""
Current ISS visibility — combines footprint check with observer darkness.
"""
from datetime import datetime, timezone

from geopy.distance import geodesic

from services.position_service import get_current_position
from utils.astronomy import is_nighttime
from utils.geo import get_tz_name


async def get_visibility(lat: float, lon: float) -> dict:
    data = await get_current_position()
    tz_name = get_tz_name(lat, lon)

    iss_pos = (data["latitude"], data["longitude"])
    obs_pos = (lat, lon)
    distance_km = geodesic(iss_pos, obs_pos).km
    footprint_km = data["footprint"]
    within_footprint = distance_km < footprint_km

    iss_in_daylight = data["visibility"] == "daylight"

    now_utc = datetime.now(timezone.utc)
    obs_in_darkness = is_nighttime(lat, lon, tz_name, now_utc)

    visible = iss_in_daylight and within_footprint and obs_in_darkness

    return {
        "visible": visible,
        "distance_km": round(distance_km, 1),
        "footprint_km": round(footprint_km, 1),
        "iss_in_daylight": iss_in_daylight,
        "observer_in_darkness": obs_in_darkness,
        "within_footprint": within_footprint,
        "iss_position": {
            "lat": data["latitude"],
            "lon": data["longitude"],
        },
    }
