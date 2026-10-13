"""Phase 1 smoke test: TLE file cache TTL + spec §1-shaped pass computation."""
import os
import time

import httpx

import tle_cache

SACRAMENTO = (38.58, -121.49)


def test_cache_returns_tles_and_respects_ttl(monkeypatch):
    tle_cache._cache_path("visual").unlink(missing_ok=True)
    sats = tle_cache.get_group_tles("visual")
    assert len(sats) > 10
    _, l1, l2 = sats[0]
    assert l1.startswith("1 ") and l2.startswith("2 ")

    # Fresh cache: any network call is a bug.
    def refuse(*a, **k):
        raise AssertionError("network hit while cache is fresh")

    monkeypatch.setattr(tle_cache.httpx, "get", refuse)
    assert tle_cache.get_group_tles("visual") == sats

    # Expired cache: a refetch is attempted; on failure the stale file serves.
    calls = []

    def offline(*a, **k):
        calls.append(1)
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(tle_cache.httpx, "get", offline)
    stale = time.time() - tle_cache.TTL_SECONDS - 60
    os.utime(tle_cache._cache_path("visual"), (stale, stale))
    assert tle_cache.get_group_tles("visual") == sats
    assert calls, "expired cache should attempt a refetch"

    # Leave the cache fresh for the next test.
    now = time.time()
    os.utime(tle_cache._cache_path("visual"), (now, now))


def test_visible_passes_shape_for_known_location():
    import orbital

    sats = tle_cache.get_group_tles("visual")
    lat, lon = SACRAMENTO
    result = orbital.compute_passes(
        sats, lat, lon, hours_ahead=24, min_elevation_deg=10.0
    )

    assert result["observer"] == {"lat": lat, "lon": lon}
    assert result["search_window"]["start_iso"] < result["search_window"]["end_iso"]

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
        assert p["duration_s"] > 0
        assert isinstance(p["brightness_score"], float)
