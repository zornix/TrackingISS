"""
CelesTrak group TLE fetch with a local file cache (6-hour TTL).

Groups: visual, stations, starlink (parsed output truncated to 100 sats).
On fetch failure a stale cache file is served rather than erroring —
demo-safety beats freshness.
"""
import time
from pathlib import Path

import httpx

CELESTRAK_URL = "https://celestrak.org/NORAD/elements/gp.php?GROUP={group}&FORMAT=tle"
GROUPS = ("visual", "stations", "starlink")
TTL_SECONDS = 6 * 3600
MAX_STARLINK_SATS = 100

CACHE_DIR = Path(__file__).parent / "tle_data"


def _cache_path(group: str) -> Path:
    return CACHE_DIR / f"{group}.tle"


def _is_fresh(path: Path) -> bool:
    return path.exists() and (time.time() - path.stat().st_mtime) < TTL_SECONDS


def _parse(text: str) -> list[tuple[str, str, str]]:
    lines = [line.rstrip() for line in text.strip().splitlines() if line.strip()]
    sats = []
    for i in range(0, len(lines) - 2, 3):
        name, l1, l2 = lines[i].strip(), lines[i + 1], lines[i + 2]
        if l1.startswith("1 ") and l2.startswith("2 "):
            sats.append((name, l1, l2))
    return sats


def get_group_tles(group: str) -> list[tuple[str, str, str]]:
    """Return [(name, line1, line2), ...] for a CelesTrak group, cached on disk."""
    if group not in GROUPS:
        raise ValueError(f"unknown group {group!r}; expected one of {GROUPS}")

    path = _cache_path(group)
    if not _is_fresh(path):
        try:
            r = httpx.get(
                CELESTRAK_URL.format(group=group), timeout=20, follow_redirects=True
            )
            r.raise_for_status()
            CACHE_DIR.mkdir(exist_ok=True)
            path.write_text(r.text)
        except Exception:
            if not path.exists():
                raise

    sats = _parse(path.read_text())
    if group == "starlink":
        sats = sats[:MAX_STARLINK_SATS]
    return sats
