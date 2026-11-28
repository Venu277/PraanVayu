"""City API routes."""
import json
from typing import List
from fastapi import APIRouter
from backend.models.static_data import CityItem
from main.config import settings

router = APIRouter(prefix="/api/cities", tags=["Cities"])

@router.get("", response_model=List[CityItem])
async def get_cities():
    """Retrieve list of pre-configured Indian cities with latitude and longitude."""
    path = settings.DATA_DIR / "cities.json"
    with open(path, "r", encoding="utf-8") as f:
        cities = json.load(f)
    return cities
