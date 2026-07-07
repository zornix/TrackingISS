"""
Geographic utilities: timezone lookup and azimuth → compass conversion.
"""
from timezonefinder import TimezoneFinder

_tf = TimezoneFinder()


def get_tz_name(lat: float, lon: float) -> str:
    return _tf.timezone_at(lat=lat, lng=lon) or "UTC"


def az_to_compass(degrees: float) -> str:
    dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
            "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
    return dirs[round(degrees / 22.5) % 16]
