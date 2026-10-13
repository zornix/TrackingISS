"""
Satellite Stalker — MCP server (stdio).

Four read-only tools wrapping the deterministic orbital layer:
  get_visible_passes, get_overhead_now, get_pass_track, geocode.

The tools are thin: TLE fetch lives in tle_cache.py, all math lives in
orbital.py. This module only validates inputs, resolves TLEs, and shapes
output to spec §1. No API keys anywhere (CelesTrak + Nominatim are keyless).

Each tool is a plain module-level function that is *also* registered with
FastMCP, so a smoke test can import and call it directly without an MCP
client. Run over stdio with:  python mcp_server/server.py
"""
import sys
from pathlib import Path

import httpx
from mcp.server.fastmcp import FastMCP

# backend/ modules use flat imports (from utils.geo import ...) and tle_cache
# sits next to this file. Put both on sys.path *before* importing them, so the
# server works no matter what the current working directory is.
_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent
for _p in (str(_ROOT / "backend"), str(_HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import orbital  # noqa: E402  (needs backend/ on sys.path)
import tle_cache  # noqa: E402

mcp = FastMCP("satellite-stalker")

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
NOMINATIM_UA = "ISS-Tracker/0.1 (educational project)"

# A wide search can find hundreds of passes (visual group, 24 h ≈ 600+), which
# is far too much JSON to feed an LLM on every turn. Keep only the best few,
# ranked the same way the agent ranks: visible first, brightest (lowest
# magnitude), highest peak, earliest.
MAX_PASSES_RETURNED = 20


def _pass_rank_key(p: dict):
    return (
        not p["visible"],
        p["brightness_score"],
        -p["peak"]["el_deg"],
        p["rise"]["time_iso"],
    )


# --- validation helpers ------------------------------------------------------
def _validate_observer(lat: float, lon: float) -> None:
    if not -90 <= lat <= 90:
        raise ValueError(f"lat must be in [-90, 90]; got {lat}")
    if not -180 <= lon <= 180:
        raise ValueError(f"lon must be in [-180, 180]; got {lon}")


def _validate_group(group: str) -> None:
    if group not in tle_cache.GROUPS:
        raise ValueError(
            f"group must be one of {tle_cache.GROUPS}; got {group!r}"
        )


def _find_tle_by_norad(norad_id: int) -> tuple[str, str, str] | None:
    """Scan cached groups (visual -> stations -> starlink) for a NORAD id.

    The catalog number is columns 3-7 of TLE line 1 (int(l1[2:7])).
    """
    for group in tle_cache.GROUPS:
        for name, l1, l2 in tle_cache.get_group_tles(group):
            try:
                if int(l1[2:7]) == norad_id:
                    return (name, l1, l2)
            except ValueError:
                continue  # malformed line 1 — skip
    return None


# --- tools (plain functions; registered with FastMCP below) ------------------
def get_visible_passes(
    lat: float,
    lon: float,
    hours_ahead: int = 24,
    min_elevation_deg: float = 10.0,
    group: str = "visual",
) -> dict:
    """Predict satellite passes over an observer's location.

    The workhorse tool: use it for almost every "what can I see" question.
    Searches the next `hours_ahead` hours (map "tonight" -> ~12, "this
    weekend" -> 48-72) for passes of the chosen `group` that climb above
    `min_elevation_deg` (raise it to ~30 for easy, high, kid-friendly passes).

    group is "visual" (bright naked-eye objects, the default), "stations"
    (ISS + Tiangong), or "starlink" (first 100 of the group).

    Returns {"passes": [...], "search_window": {...}, "observer": {...},
    "timezone": "<IANA name>", "total_pass_count": int}. Every pass has:
    sat_name, norad_id, rise/set {time_iso, az_deg, compass} and peak
    {time_iso, az_deg, el_deg}, duration_s, visible, brightness_score.

    At most the 20 best passes are returned (ranked visible-first, then
    brightest, highest, earliest; listed chronologically). If
    total_pass_count exceeds the list length, the rest were dimmer/lower —
    there is no need to re-query for them.

    - All times are ISO-8601 in UTC. The top-level `timezone` field is the
      observer's IANA timezone (e.g. "America/Los_Angeles") — convert UTC to
      local with it rather than guessing.
    - `visible` is true only when the 3-condition test passes: the satellite
      is sunlit AND the observer is in darkness AND the peak elevation clears
      the threshold. A pass with visible=false is above the horizon but not
      actually watchable.
    - `brightness_score` uses the astronomical magnitude convention, so LOWER
      is BRIGHTER (ISS ~ -1.8; a dim satellite ~ 4).
    - `az_deg` is the compass bearing (0=N, 90=E); `compass` is that as words
      (e.g. "NW"). `el_deg` is degrees above the horizon (90 = straight up).
    """
    _validate_observer(lat, lon)
    _validate_group(group)
    if not 1 <= hours_ahead <= 72:
        raise ValueError(f"hours_ahead must be in [1, 72]; got {hours_ahead}")
    if not 0 <= min_elevation_deg <= 90:
        raise ValueError(
            f"min_elevation_deg must be in [0, 90]; got {min_elevation_deg}"
        )

    tles = tle_cache.get_group_tles(group)
    result = orbital.compute_passes(tles, lat, lon, hours_ahead, min_elevation_deg)

    result["total_pass_count"] = len(result["passes"])
    if len(result["passes"]) > MAX_PASSES_RETURNED:
        best = sorted(result["passes"], key=_pass_rank_key)[:MAX_PASSES_RETURNED]
        result["passes"] = sorted(best, key=lambda p: p["rise"]["time_iso"])
    return result


def get_overhead_now(lat: float, lon: float, group: str = "visual") -> dict:
    """List satellites above the observer's horizon *right now*.

    A live snapshot for a context/globe view. `group` is "visual" (default),
    "stations", or "starlink".

    Returns {"satellites": [{sat_name, norad_id, lat, lon, alt_km, el_deg,
    az_deg, sunlit}]} — one entry per satellite currently above the horizon
    (the list may be empty). `lat`/`lon`/`alt_km` are the satellite's ground
    track and altitude; `el_deg`/`az_deg` are its position in the observer's
    sky (el_deg > 0 = above the horizon); `sunlit` is whether it is lit by the
    Sun. This is *not* a visibility prediction — for "can I see it" use
    get_visible_passes.
    """
    _validate_observer(lat, lon)
    _validate_group(group)

    tles = tle_cache.get_group_tles(group)
    return orbital.compute_overhead(tles, lat, lon)


def get_pass_track(
    norad_id: int,
    start_iso: str,
    end_iso: str,
    lat: float,
    lon: float,
    step_s: int = 15,
) -> dict:
    """Sample one satellite's sky path (az/el) over a time window.

    Feeds the sky-dome arc for a single recommended pass. Pass the `norad_id`
    plus the rise `time_iso` (start_iso) and set `time_iso` (end_iso) from a
    get_visible_passes result. `start_iso`/`end_iso` are ISO-8601 UTC; `step_s`
    is the sample spacing in seconds (5-60).

    Returns {"points": [{time_iso, az_deg, el_deg}]} at ~step_s intervals.
    time_iso is ISO-8601 UTC; az_deg is the compass bearing (0=N, 90=E);
    el_deg is degrees above the horizon.

    The norad_id must belong to a satellite already seen in a cached group
    (visual/stations/starlink) — call get_visible_passes first to obtain it.
    """
    _validate_observer(lat, lon)
    if not 5 <= step_s <= 60:
        raise ValueError(f"step_s must be in [5, 60]; got {step_s}")

    tle = _find_tle_by_norad(norad_id)
    if tle is None:
        raise ValueError(
            f"unknown norad_id {norad_id} — call get_visible_passes first"
        )
    return orbital.compute_pass_track(tle, lat, lon, start_iso, end_iso, step_s)


def geocode(query: str) -> dict:
    """Resolve a place name to coordinates (Nominatim / OpenStreetMap).

    Turn a fuzzy location ("Sacramento, California", "near the Eiffel Tower")
    into coordinates before calling the other tools. Uses the keyless
    Nominatim geocoder and takes the top match.

    Returns {"lat": float, "lon": float, "display_name": str}. lat/lon are
    rounded to 2 decimal places (~1 km) so a precise location is never
    persisted. Raises ValueError if the query matches no location.
    """
    r = httpx.get(
        NOMINATIM_URL,
        params={"q": query, "format": "json", "limit": 1},
        headers={"User-Agent": NOMINATIM_UA},
        timeout=10,
    )
    r.raise_for_status()
    results = r.json()
    if not results:
        raise ValueError(f"no geocoding results for {query!r}")

    top = results[0]
    return {
        "lat": round(float(top["lat"]), 2),
        "lon": round(float(top["lon"]), 2),
        "display_name": top["display_name"],
    }


# Register the plain functions as MCP tools. The decorator returns the function
# unchanged, so the module-level names above stay directly callable by tests.
mcp.tool()(get_visible_passes)
mcp.tool()(get_overhead_now)
mcp.tool()(get_pass_track)
mcp.tool()(geocode)


if __name__ == "__main__":
    mcp.run()  # stdio transport
