"""Pydantic schemas for Air Quality and Weather data."""

from pydantic import BaseModel, Field


class PollutantBreakdown(BaseModel):
    pm25: float = Field(..., description="PM2.5 in µg/m³")
    pm10: float = Field(..., description="PM10 in µg/m³")
    no2: float | None = Field(None, description="NO2 in µg/m³")
    so2: float | None = Field(None, description="SO2 in µg/m³")
    co: float | None = Field(None, description="CO in mg/m³ or µg/m³")
    o3: float | None = Field(None, description="O3 in µg/m³")


class WeatherCondition(BaseModel):
    temperature: float = Field(..., description="Temperature in °C")
    humidity: float = Field(..., description="Relative humidity in %")
    wind_speed: float = Field(..., description="Wind speed in km/h")
    boundary_layer_height: float | None = Field(None, description="Boundary layer height in meters")
    inversion_hint: str = Field(
        ..., description="Indication of thermal inversion trapping pollutants"
    )


class CleanWindow(BaseModel):
    start_time: str
    end_time: str
    duration_hours: int
    avg_pm25: float
    avg_aqi: int
    category: str
    advice: str


class HourlyForecastPoint(BaseModel):
    time: str
    pm25: float
    pm10: float
    aqi: int
    category: str
    temperature: float | None = None
    wind_speed: float | None = None
    boundary_layer_height: float | None = None


class AqiResponse(BaseModel):
    city: str | None = None
    lat: float
    lon: float
    aqi: int
    category: str
    dominant_pollutant: str
    pollutants: PollutantBreakdown
    weather: WeatherCondition
    clean_windows: list[CleanWindow] = Field(default_factory=list)
    hourly_forecast: list[HourlyForecastPoint] = Field(default_factory=list)
    is_stale: bool = False
    cache_age_minutes: float = 0.0
    fetched_at: str
