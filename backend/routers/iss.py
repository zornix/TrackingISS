"""
ISS routes: position, orbital track, pass predictions, current visibility.
"""
from fastapi import APIRouter, HTTPException, Query

from services.pass_service import get_passes
from services.position_service import get_current_position
from services.track_service import get_orbital_track
from services.visibility_service import get_visibility

router = APIRouter(prefix="/api/iss")


@router.get("/position")
async def position():
    """Current ISS position from wheretheiss.at."""
    try:
        return await get_current_position()
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/track")
async def track(
    minutes_back: int = Query(45, ge=1, le=180),
    minutes_forward: int = Query(45, ge=1, le=180),
    step_sec: int = Query(60, ge=10, le=300),
):
    """Predicted ISS ground track computed from TLE data."""
    try:
        return await get_orbital_track(minutes_back, minutes_forward, step_sec)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/passes")
async def passes(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    days: int = Query(3, ge=1, le=7),
):
    """Upcoming ISS passes (altitude > 10°) for the given observer location."""
    try:
        return await get_passes(lat, lon, days)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/visible")
async def visible(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
):
    """Whether the ISS is currently visible from the observer's location."""
    try:
        return await get_visibility(lat, lon)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))
