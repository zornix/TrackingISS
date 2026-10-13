"""Phase 3 smoke test: the 4 MCP tools called as plain functions.

conftest.py puts backend/ and mcp_server/ on sys.path, so `import server`
imports the MCP module and its tool functions can be called directly without
an MCP client. Hits the real Nominatim/CelesTrak/skyfield stack (network OK).
"""
import pytest

import server

SACRAMENTO = (38.58, -121.49)


def test_geocode_sacramento():
    result = server.geocode("Sacramento, California")
    assert result["lat"] == pytest.approx(38.58, abs=0.01)
    assert result["lon"] == pytest.approx(-121.49, abs=0.01)
    assert isinstance(result["display_name"], str) and result["display_name"]


def test_visible_passes_shape():
    lat, lon = SACRAMENTO
    result = server.get_visible_passes(lat, lon, hours_ahead=24)

    assert result["observer"] == {"lat": lat, "lon": lon}
    assert isinstance(result["timezone"], str) and result["timezone"]

    passes = result["passes"]
    assert len(passes) >= 1, "24h of the visual group over Sacramento must yield passes"
    for p in passes[:5]:
        assert set(p) >= {"sat_name", "norad_id", "rise", "peak", "set",
                          "duration_s", "visible", "brightness_score"}
        assert set(p["rise"]) == {"time_iso", "az_deg", "compass"}
        assert set(p["peak"]) == {"time_iso", "az_deg", "el_deg"}
        assert set(p["set"]) == {"time_iso", "az_deg", "compass"}
        assert isinstance(p["norad_id"], int)
        assert isinstance(p["visible"], bool)
        assert isinstance(p["brightness_score"], float)


def test_pass_track_for_first_pass():
    lat, lon = SACRAMENTO
    passes = server.get_visible_passes(lat, lon, hours_ahead=24)["passes"]
    first = passes[0]

    track = server.get_pass_track(
        first["norad_id"], first["rise"]["time_iso"], first["set"]["time_iso"], lat, lon
    )
    points = track["points"]
    assert len(points) >= 3
    for pt in points[:5]:
        assert set(pt) == {"time_iso", "az_deg", "el_deg"}
        assert isinstance(pt["az_deg"], float)
        assert isinstance(pt["el_deg"], float)


def test_overhead_now_shape():
    lat, lon = SACRAMENTO
    result = server.get_overhead_now(lat, lon)
    sats = result["satellites"]
    assert isinstance(sats, list)  # may be empty
    for s in sats[:5]:
        assert set(s) >= {"sat_name", "norad_id", "lat", "lon",
                          "alt_km", "el_deg", "az_deg", "sunlit"}
        assert isinstance(s["sunlit"], bool)
        assert s["el_deg"] > 0


def test_validation_errors():
    with pytest.raises(ValueError):
        server.get_visible_passes(91, -121.49)  # lat out of range
    with pytest.raises(ValueError):
        server.get_visible_passes(38.58, -121.49, group="spy-sats")  # bad group
