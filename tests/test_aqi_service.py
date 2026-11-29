"""Unit and integration tests for CPCB AQI calculation, caching, and AQI endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from backend.models.aqi import HourlyForecastPoint
from backend.services.aqi_service import AqiService
from main.main import app

client = TestClient(app)


@pytest.fixture
def aqi_service(tmp_path):
    db_file = str(tmp_path / "test_aqi.db")
    return AqiService(db_path=db_file)


def test_cpcb_subindex_calculation(aqi_service):
    # Good: PM2.5 = 15 µg/m³ (Range 0-30 -> AQI 0-50) => 25
    idx, cat = aqi_service.compute_subindex("pm25", 15.0)
    assert idx == 25
    assert cat == "Good"

    # Moderate: PM2.5 = 75 µg/m³ (Range 61-90 -> AQI 101-200) => 101 + (99/29)*14 ≈ 149
    idx, cat = aqi_service.compute_subindex("pm25", 75.0)
    assert 145 <= idx <= 155
    assert cat == "Moderate"

    # Severe: PM2.5 = 300 µg/m³ (Range 251-500 -> AQI 401-500)
    idx, cat = aqi_service.compute_subindex("pm25", 300.0)
    assert 400 <= idx <= 500
    assert cat == "Severe"

    # Beyond 500
    idx, cat = aqi_service.compute_subindex("pm25", 600.0)
    assert idx >= 500
    assert cat == "Severe"


def test_overall_aqi_dominant_pollutant(aqi_service):
    # PM2.5 is high (300 µg/m³ -> Severe), PM10 is moderate (80 µg/m³ -> Satisfactory)
    pollutants = {"pm25": 300.0, "pm10": 80.0}
    overall, cat, dominant, subindices = aqi_service.compute_overall_aqi(pollutants)
    assert cat == "Severe"
    assert dominant == "PM2.5"
    assert overall >= 400
    assert "pm25" in subindices
    assert "pm10" in subindices


def test_cleanest_windows_detection(aqi_service):
    hourly = []
    # Create 24 hours of data with a midday dip
    for hour in range(24):
        pm = 180.0 if (hour < 12 or hour > 17) else 45.0
        hourly.append(
            HourlyForecastPoint(
                time=f"2026-11-28T{hour:02d}:00",
                pm25=pm,
                pm10=pm * 1.5,
                aqi=75 if pm == 45.0 else 340,
                category="Satisfactory" if pm == 45.0 else "Very Poor",
            )
        )

    windows = aqi_service.detect_cleanest_windows(hourly)
    assert len(windows) >= 1
    best = windows[0]
    assert best.avg_pm25 == 45.0
    assert best.category == "Satisfactory"


def test_get_cities_endpoint():
    resp = client.get("/api/cities")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 10
    names = [c["name"] for c in data]
    assert "Delhi" in names
    assert "Mumbai" in names


@pytest.mark.asyncio
async def test_aqi_cache_and_stale_fallback(tmp_path):
    db_file = str(tmp_path / "test_fallback.db")
    service = AqiService(db_path=db_file)

    mock_raw = {
        "air_quality": {
            "current": {
                "pm2_5": 85.0,
                "pm10": 140.0,
                "nitrogen_dioxide": 30.0,
                "sulphur_dioxide": 10.0,
                "carbon_monoxide": 1.2,
                "ozone": 40.0,
            },
            "hourly": {"time": ["2026-11-28T12:00"], "pm2_5": [85.0], "pm10": [140.0]},
        },
        "weather": {
            "current": {
                "temperature_2m": 24.0,
                "relative_humidity_2m": 55.0,
                "wind_speed_10m": 8.0,
            },
            "hourly": {
                "time": ["2026-11-28T12:00"],
                "temperature_2m": [24.0],
                "wind_speed_10m": [8.0],
                "boundary_layer_height": [600.0],
            },
        },
    }

    # 1. Fresh fetch via mock
    with patch.object(service, "fetch_live_data", new=AsyncMock(return_value=mock_raw)):
        res1 = await service.get_aqi_data(28.61, 77.21, city="Delhi")
        assert res1.is_stale is False
        assert res1.aqi > 0
        assert res1.category == "Moderate"

    # 2. Second fetch should hit cache without calling fetch_live_data
    with patch.object(
        service, "fetch_live_data", new=AsyncMock(side_effect=Exception("Should not be called"))
    ):
        res2 = await service.get_aqi_data(28.61, 77.21)
        assert res2.is_stale is False
        assert res2.aqi == res1.aqi

    # 3. Third fetch with force_refresh and API failure should fall back to stale cache
    with patch.object(
        service, "fetch_live_data", new=AsyncMock(side_effect=Exception("Open-Meteo 503 error"))
    ):
        res3 = await service.get_aqi_data(28.61, 77.21, force_refresh=True)
        assert res3.is_stale is True
        assert res3.aqi == res1.aqi
        assert res3.cache_age_minutes >= 0.0
