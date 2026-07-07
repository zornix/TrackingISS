"""
Geocoding route: proxies Nominatim searches.
"""
from fastapi import APIRouter, HTTPException, Query

from services.geocode_service import geocode_query

router = APIRouter()


@router.get("/api/geocode")
async def geocode(q: str = Query(..., min_length=2)):
    """Geocode a city/place name to lat/lon via Nominatim."""
    try:
        return await geocode_query(q)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))
