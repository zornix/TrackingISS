"""
Geocoding — Nominatim proxy to avoid CORS and add required User-Agent header.
"""
import httpx


async def geocode_query(query: str) -> list[dict]:
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": query, "format": "json", "limit": 5},
            headers={"User-Agent": "ISS-Tracker/0.1 (educational project)"},
        )
        r.raise_for_status()
        results = r.json()

    return [
        {
            "name": x["display_name"],
            "lat": float(x["lat"]),
            "lon": float(x["lon"]),
        }
        for x in results
    ]
