"""
Pure orbital math shared by the FastAPI routes and the MCP server.

Inputs in (TLE tuples, floats), dicts out — no FastAPI, no network calls
except skyfield's one-time de421 ephemeris download (file-cached).
Visibility is the three-condition test: satellite sunlit + observer in
darkness + peak elevation above threshold.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path

from skyfield.api import EarthSatellite, Loader, load, wgs84

from utils.astronomy import is_nighttime
from utils.geo import az_to_compass, get_tz_name

ts = load.timescale()

_SKYFIELD_DIR = Path(__file__).parent / "skyfield_data"
_eph = None


def _ephemeris():
    """Lazy-load the de421 ephemeris (downloaded once, then file-cached)."""
    global _eph
    if _eph is None:
        _eph = Loader(str(_SKYFIELD_DIR), verbose=False)("de421.bsp")
    return _eph


def _iso(t) -> str:
    return t.utc_datetime().replace(microsecond=0).isoformat()


def _parse_iso(iso: str) -> datetime:
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


# Intrinsic magnitudes for famous naked-eye objects; astronomical convention,
# so LOWER = brighter. Matched by substring against the CelesTrak name.
INTRINSIC_MAG = {
    "ISS": -1.8,
    "ZARYA": -1.8,
    "CSS": 0.5,
    "TIANHE": 0.5,
    "TIANGONG": 0.5,
    "HST": 2.0,
    "HUBBLE": 2.0,
    "STARLINK": 4.0,
    "ENVISAT": 2.8,
    "TERRA": 2.5,
    "LANDSAT": 3.0,
    "METEOR": 3.2,
    "SEASAT": 2.5,
    "COSMOS": 3.0,
}
DEFAULT_MAG = 3.5


def brightness_score(sat_name: str, peak_el_deg: float) -> float:
    """Magnitude-style brightness: LOWER = brighter. Intrinsic + elevation bonus."""
    upper = sat_name.upper()
    mag = next((v for k, v in INTRINSIC_MAG.items() if k in upper), DEFAULT_MAG)
    elevation_bonus = -(peak_el_deg / 60.0)  # up to -1.5 mag at zenith
    return round(mag + elevation_bonus, 2)


def compute_passes(
    tles: list[tuple[str, str, str]],
    lat: float,
    lon: float,
    hours_ahead: int = 24,
    min_elevation_deg: float = 10.0,
) -> dict:
    """All passes above min_elevation_deg for the observer, spec §1 shape."""
    observer = wgs84.latlon(lat, lon)
    tz_name = get_tz_name(lat, lon)
    t0 = ts.now()
    t1 = ts.tt_jd(t0.tt + hours_ahead / 24.0)
    eph = _ephemeris()

    passes: list[dict] = []
    for name, l1, l2 in tles:
        try:
            sat = EarthSatellite(l1, l2, name, ts)
            times, events = sat.find_events(
                observer, t0, t1, altitude_degrees=min_elevation_deg
            )
        except Exception:
            continue  # malformed TLE or propagation failure — skip this sat

        diff = sat - observer
        current: dict | None = None
        for t, event in zip(times, events):
            alt, az, _ = diff.at(t).altaz()
            az_deg = round(float(az.degrees), 1)

            if event == 0:  # rise above threshold
                current = {"rise_t": t, "rise_az": az_deg,
                           "peak_t": None, "peak_az": None, "peak_el": -90.0}
            elif current is None:
                continue  # pass already in progress at window start
            elif event == 1:  # culminate
                el = round(float(alt.degrees), 1)
                if el > current["peak_el"]:
                    current.update(peak_t=t, peak_az=az_deg, peak_el=el)
            elif event == 2:  # set below threshold
                if current["peak_t"] is not None:
                    peak_dt = current["peak_t"].utc_datetime()
                    sunlit = bool(sat.at(current["peak_t"]).is_sunlit(eph))
                    observer_dark = is_nighttime(lat, lon, tz_name, peak_dt)
                    visible = bool(
                        sunlit
                        and observer_dark
                        and current["peak_el"] >= min_elevation_deg
                    )
                    passes.append({
                        "sat_name": sat.name,
                        "norad_id": int(sat.model.satnum),
                        "rise": {"time_iso": _iso(current["rise_t"]),
                                 "az_deg": current["rise_az"],
                                 "compass": az_to_compass(current["rise_az"])},
                        "peak": {"time_iso": _iso(current["peak_t"]),
                                 "az_deg": current["peak_az"],
                                 "el_deg": current["peak_el"]},
                        "set": {"time_iso": _iso(t),
                                "az_deg": az_deg,
                                "compass": az_to_compass(az_deg)},
                        "duration_s": int(
                            (t.utc_datetime() - current["rise_t"].utc_datetime())
                            .total_seconds()
                        ),
                        "visible": visible,
                        "brightness_score": brightness_score(
                            sat.name, current["peak_el"]
                        ),
                    })
                current = None

    passes.sort(key=lambda p: p["rise"]["time_iso"])
    return {
        "passes": passes,
        "search_window": {"start_iso": _iso(t0), "end_iso": _iso(t1)},
        "observer": {"lat": lat, "lon": lon},
        "timezone": tz_name,
    }


def compute_pass_track(
    tle: tuple[str, str, str],
    lat: float,
    lon: float,
    start_iso: str,
    end_iso: str,
    step_s: int = 15,
) -> dict:
    """(az, el) samples for one pass, for the sky-dome arc."""
    name, l1, l2 = tle
    sat = EarthSatellite(l1, l2, name, ts)
    observer = wgs84.latlon(lat, lon)

    start, end = _parse_iso(start_iso), _parse_iso(end_iso)
    total_s = max(0, int((end - start).total_seconds()))
    dts = [start + timedelta(seconds=s) for s in range(0, total_s + 1, step_s)]
    t = ts.from_datetimes(dts)
    alt, az, _ = (sat - observer).at(t).altaz()

    points = [
        {"time_iso": dt.replace(microsecond=0).isoformat(),
         "az_deg": round(float(a), 1),
         "el_deg": round(float(e), 1)}
        for dt, a, e in zip(dts, az.degrees, alt.degrees)
    ]
    return {"points": points}


def compute_overhead(tles: list[tuple[str, str, str]], lat: float, lon: float) -> dict:
    """Satellites above the observer's horizon right now, with sunlit flag."""
    observer = wgs84.latlon(lat, lon)
    t = ts.now()
    eph = _ephemeris()

    sats = []
    for name, l1, l2 in tles:
        try:
            sat = EarthSatellite(l1, l2, name, ts)
            geocentric = sat.at(t)
            alt, az, _ = (sat - observer).at(t).altaz()
        except Exception:
            continue
        el = float(alt.degrees)
        if el <= 0:
            continue
        pos = wgs84.geographic_position_of(geocentric)
        sats.append({
            "sat_name": name,
            "norad_id": int(sat.model.satnum),
            "lat": round(float(pos.latitude.degrees), 3),
            "lon": round(float(pos.longitude.degrees), 3),
            "alt_km": round(float(pos.elevation.km), 1),
            "el_deg": round(el, 1),
            "az_deg": round(float(az.degrees), 1),
            "sunlit": bool(geocentric.is_sunlit(eph)),
        })
    return {"satellites": sats}
