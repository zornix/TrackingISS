"""
Real-time ISS position — proxied from wheretheiss.at.
"""
import httpx

from config import WHERETHEISS_URL


async def get_current_position() -> dict:
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(WHERETHEISS_URL)
        r.raise_for_status()
        return r.json()
