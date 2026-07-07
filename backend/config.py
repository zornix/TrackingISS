"""
All constants and environment-derived settings for the ISS Tracker backend.
"""

ISS_NORAD_ID = 25544

WHERETHEISS_URL = f"https://api.wheretheiss.at/v1/satellites/{ISS_NORAD_ID}"

# Celestrak GP API endpoints (tried in order)
TLE_URLS = [
    f"https://celestrak.org/NORAD/elements/gp.php?CATNR={ISS_NORAD_ID}&FORMAT=TLE",
    f"https://celestrak.org/NORAD/elements/supplemental/sup-gp.php?CATNR={ISS_NORAD_ID}&FORMAT=TLE",
]

TLE_TTL_SECONDS = 6 * 3600
EARTH_RADIUS_KM = 6371.0
