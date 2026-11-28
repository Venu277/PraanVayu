"""Air Quality API routes."""
from typing import Optional
from fastapi import APIRouter, Query, HTTPException
from backend.models.aqi import AqiResponse
from backend.services.aqi_service import AqiService

router = APIRouter(prefix="/api/aqi", tags=["Air Quality"])
aqi_service = AqiService()

@router.get("", response_model=AqiResponse)
async def get_aqi(
    lat: float = Query(..., ge=-90.0, le=90.0, description="Latitude"),
    lon: float = Query(..., ge=-180.0, le=180.0, description="Longitude"),
    city: Optional[str] = Query(None, description="Optional city name"),
    refresh: bool = Query(False, description="Force fresh fetch bypassing cache")
):
    """
    Retrieve current CPCB AQI, pollutant breakdown, weather, inversion hints,
    and 48h cleanest windows for given coordinates.
    Cached for 30 minutes; returns stale cached data if external API fails.
    """
    try:
        data = await aqi_service.get_aqi_data(lat=lat, lon=lon, city=city, force_refresh=refresh)
        return data
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Unable to retrieve air quality data: {str(e)}"
        )
