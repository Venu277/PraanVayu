"""Service for retrieving, calculating CPCB AQI, and caching air quality & weather data."""

import asyncio
import json
import logging
from datetime import datetime
from typing import Any

import httpx

from backend.models.aqi import (
    AqiResponse,
    CleanWindow,
    HourlyForecastPoint,
    PollutantBreakdown,
    WeatherCondition,
)
from main.config import settings
from storage.aqi_cache_repo import AqiCacheRepository

logger = logging.getLogger("praanvayu.aqi")


class AqiService:
    """Service for retrieving atmospheric data, computing official CPCB AQI, and caching."""

    def __init__(self, db_path: str | None = None) -> None:
        """Initialize AqiService with SQLite cache and CPCB breakpoint lookup tables."""
        self.cache_repo = AqiCacheRepository(db_path)
        self.breakpoints_data = self._load_breakpoints()

    def _load_breakpoints(self) -> list[dict[str, Any]]:
        """Load official CPCB pollutant breakpoints and category ranges."""
        path = settings.DATA_DIR / "cpcb_breakpoints.json"
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data["categories"]

    def compute_subindex(self, pollutant: str, concentration: float) -> tuple[int, str]:
        """Compute the CPCB sub-index for a specific pollutant using linear interpolation.

        Formula: I = I_low + ((I_high - I_low) / (C_high - C_low)) * (C - C_low)

        Args:
            pollutant: Pollutant identifier (e.g. 'pm2_5', 'pm10', 'so2', 'no2', 'o3', 'co').
            concentration: Measured atmospheric concentration in µg/m³ (or mg/m³ for CO).

        Returns:
            tuple[int, str]: (Calculated sub-index rounded to integer, Category name).
        """
        if concentration < 0:
            concentration = 0.0

        for cat in self.breakpoints_data:
            bp_map = cat.get("breakpoints", {})
            if pollutant not in bp_map:
                continue
            bp = bp_map[pollutant]
            c_low = float(bp["c_low"])
            c_high = float(bp["c_high"])
            i_low = float(cat["aqi_min"])
            i_high = float(cat["aqi_max"])

            if c_low <= concentration <= c_high:
                if c_high == c_low:
                    subindex = i_low
                else:
                    subindex = i_low + ((i_high - i_low) / (c_high - c_low)) * (
                        concentration - c_low
                    )
                return round(subindex), cat["name"]

        # If concentration exceeds the highest breakpoint:
        # It falls into the Severe category
        severe_cat = self.breakpoints_data[-1]
        bp = severe_cat["breakpoints"].get(pollutant, {"c_low": 251.0, "c_high": 500.0})
        c_low = float(bp["c_low"])
        c_high = float(bp["c_high"])
        i_low = float(severe_cat["aqi_min"])
        i_high = float(severe_cat["aqi_max"])

        if concentration > c_high:
            # Linear extrapolation beyond 500
            extra = concentration - c_high
            rate = (i_high - i_low) / max((c_high - c_low), 1.0)
            subindex = i_high + (rate * extra)
            return round(min(subindex, 999)), "Severe"

        return 500, "Severe"

    def compute_overall_aqi(
        self, pollutants: dict[str, float]
    ) -> tuple[int, str, str, dict[str, int]]:
        """Compute composite CPCB AQI from pollutant concentrations.

        Per CPCB standard, overall AQI is governed by the maximum sub-index (dominant pollutant),
        requiring at least one particulate indicator (PM2.5 or PM10).

        Args:
            pollutants: Mapping of pollutant keys to concentrations in µg/m³.

        Returns:
            tuple[int, str, str, dict[str, int]]: (Overall AQI value, Category, Dominant pollutant, Subindices dict).
        """
        subindices = {}
        for p, val in pollutants.items():
            if val is not None and val >= 0:
                sub_val, _ = self.compute_subindex(p, float(val))
                subindices[p] = sub_val

        if not subindices:
            return 0, "Good", "pm25", {}

        # Dominant pollutant is the one with the maximum subindex
        dominant_pollutant = max(subindices, key=subindices.get)
        overall_aqi = subindices[dominant_pollutant]

        # Determine category based on CPCB AQI thresholds
        if overall_aqi <= 50:
            category = "Good"
        elif overall_aqi <= 100:
            category = "Satisfactory"
        elif overall_aqi <= 200:
            category = "Moderate"
        elif overall_aqi <= 300:
            category = "Poor"
        elif overall_aqi <= 400:
            category = "Very Poor"
        else:
            category = "Severe"

        pollutant_display = "PM2.5" if dominant_pollutant == "pm25" else dominant_pollutant.upper()
        return overall_aqi, category, pollutant_display, subindices

    def analyze_inversion(self, blh: float | None, wind_speed: float, temp: float) -> str:
        """Evaluate whether atmospheric thermal inversion is trapping ground-level pollution."""
        if blh is not None and blh < 250:
            return "Strong surface thermal inversion detected (< 250m mixing depth). Stagnant air is trapping pollutants near ground level."
        elif blh is not None and blh < 500 and wind_speed < 8.0:
            return "Moderate inversion conditions. Low planetary boundary layer and calm winds restrict atmospheric dispersion."
        elif wind_speed < 4.0:
            return "Calm winds are hindering vertical and horizontal pollutant dispersion."
        else:
            return "Active atmospheric mixing. Elevated boundary layer facilitates moderate dispersion of ground emissions."

    def detect_cleanest_windows(
        self, hourly_points: list[HourlyForecastPoint]
    ) -> list[CleanWindow]:
        """
        Identify the 1-2 cleanest 3-hour windows over the next 24-48 hours.
        """
        if len(hourly_points) < 3:
            return []

        # We evaluate rolling 3-hour blocks
        window_size = 3
        best_windows: list[tuple[float, int, HourlyForecastPoint, HourlyForecastPoint]] = []

        for i in range(len(hourly_points) - window_size + 1):
            subset = hourly_points[i : i + window_size]
            avg_pm25 = sum(p.pm25 for p in subset) / window_size
            avg_aqi = round(sum(p.aqi for p in subset) / window_size)
            best_windows.append((avg_pm25, avg_aqi, subset[0], subset[-1]))

        # Sort by lowest average PM2.5
        best_windows.sort(key=lambda x: x[0])

        results = []
        seen_dates = set()

        for avg_pm25, avg_aqi, start_p, end_p in best_windows:
            date_key = start_p.time[:10]
            # Select at most one window per day
            if date_key in seen_dates:
                continue
            seen_dates.add(date_key)

            if avg_aqi <= 100:
                cat = "Satisfactory"
                advice = "Ideal daylight window for essential outdoor errands and opening cross-ventilation."
            elif avg_aqi <= 200:
                cat = "Moderate"
                advice = "Diurnal dispersion peak. Safest window for necessary outdoor travel or brief errands."
            elif avg_aqi <= 300:
                cat = "Poor"
                advice = (
                    "Lowest pollution period today. Step out only if necessary; wear an N95 mask."
                )
            else:
                cat = "Very Poor"
                advice = "Relatively lowest exposure window, but ambient air remains hazardous. Wear N95 outdoors."

            results.append(
                CleanWindow(
                    start_time=start_p.time,
                    end_time=end_p.time,
                    duration_hours=window_size,
                    avg_pm25=round(avg_pm25, 1),
                    avg_aqi=avg_aqi,
                    category=cat,
                    advice=advice,
                )
            )

            if len(results) >= 2:
                break

        return results

    async def fetch_live_data(self, lat: float, lon: float) -> dict[str, Any]:
        """Fetch raw air quality and weather forecasts from Open-Meteo."""
        aq_url = (
            f"https://air-quality-api.open-meteo.com/v1/air-quality"
            f"?latitude={lat}&longitude={lon}"
            f"&current=pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone"
            f"&hourly=pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone"
            f"&forecast_days=2"
        )
        weather_url = (
            f"https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}"
            f"&current=temperature_2m,relative_humidity_2m,wind_speed_10m"
            f"&hourly=temperature_2m,relative_humidity_2m,wind_speed_10m,boundary_layer_height"
            f"&forecast_days=2"
        )

        async with httpx.AsyncClient(timeout=12.0) as client:
            resp_aq, resp_w = await asyncio.gather(client.get(aq_url), client.get(weather_url))
            resp_aq.raise_for_status()
            resp_w.raise_for_status()
            return {"air_quality": resp_aq.json(), "weather": resp_w.json()}

    async def get_aqi_data(
        self, lat: float, lon: float, city: str | None = None, force_refresh: bool = False
    ) -> AqiResponse:
        """Retrieve current AQI, 48h forecast, cleanest windows, and inversion hints.

        Checks SQLite cache (valid for 30 minutes). Automatically falls back to stale cache
        if external meteorological APIs become unreachable.

        Args:
            lat: Latitude (-90 to 90).
            lon: Longitude (-180 to 180).
            city: Optional human-readable city name.
            force_refresh: When True, bypasses cache and forces live retrieval.

        Returns:
            AqiResponse: Complete structured air quality assessment and forecast data.

        Raises:
            RuntimeError: If external API call fails and no cached data is available.
        """
        lat_r = round(float(lat), 2)
        lon_r = round(float(lon), 2)
        cache_key = f"{lat_r:.2f}_{lon_r:.2f}"

        # 1. Check fresh cache
        if not force_refresh:
            cached_entry = self.cache_repo.get(cache_key, max_age_seconds=1800)
            if cached_entry:
                payload, age_minutes = cached_entry
                payload["is_stale"] = False
                payload["cache_age_minutes"] = age_minutes
                return AqiResponse(**payload)

        # 2. Live fetch
        try:
            raw_data = await self.fetch_live_data(lat_r, lon_r)
            aq_cur = raw_data["air_quality"].get("current", {})
            w_cur = raw_data["weather"].get("current", {})
            aq_hourly = raw_data["air_quality"].get("hourly", {})
            w_hourly = raw_data["weather"].get("hourly", {})

            # Current pollutants (Open-Meteo returns CO in µg/m³; convert to mg/m³ for CPCB NAQI standard)
            raw_co = float(aq_cur.get("carbon_monoxide", 0.0) or 0.0)
            co_mg_m3 = round(raw_co / 1000.0, 2)

            pollutants_map = {
                "pm25": float(aq_cur.get("pm2_5", 0.0) or 0.0),
                "pm10": float(aq_cur.get("pm10", 0.0) or 0.0),
                "no2": float(aq_cur.get("nitrogen_dioxide", 0.0) or 0.0),
                "so2": float(aq_cur.get("sulphur_dioxide", 0.0) or 0.0),
                "co": co_mg_m3,
                "o3": float(aq_cur.get("ozone", 0.0) or 0.0),
            }

            overall_aqi, category, dominant, _ = self.compute_overall_aqi(pollutants_map)

            # Weather
            temp = float(w_cur.get("temperature_2m", 25.0) or 25.0)
            humidity = float(w_cur.get("relative_humidity_2m", 50.0) or 50.0)
            wind_speed = float(w_cur.get("wind_speed_10m", 5.0) or 5.0)

            # Current boundary layer height from hourly list if available
            blh_list = w_hourly.get("boundary_layer_height", [])
            current_blh = blh_list[0] if blh_list else None

            inversion_hint = self.analyze_inversion(current_blh, wind_speed, temp)

            # Parse hourly forecast points
            times = aq_hourly.get("time", [])
            pm25_series = aq_hourly.get("pm2_5", [])
            pm10_series = aq_hourly.get("pm10", [])
            temp_series = w_hourly.get("temperature_2m", [])
            wind_series = w_hourly.get("wind_speed_10m", [])

            hourly_points: list[HourlyForecastPoint] = []
            for idx, t in enumerate(times[:48]):
                p25 = float(pm25_series[idx] or 0.0) if idx < len(pm25_series) else 0.0
                p10 = float(pm10_series[idx] or 0.0) if idx < len(pm10_series) else 0.0
                t_val = float(temp_series[idx] or 0.0) if idx < len(temp_series) else None
                w_val = float(wind_series[idx] or 0.0) if idx < len(wind_series) else None
                b_val = float(blh_list[idx] or 0.0) if idx < len(blh_list) else None

                h_aqi, h_cat, _, _ = self.compute_overall_aqi({"pm25": p25, "pm10": p10})
                hourly_points.append(
                    HourlyForecastPoint(
                        time=t,
                        pm25=p25,
                        pm10=p10,
                        aqi=h_aqi,
                        category=h_cat,
                        temperature=t_val,
                        wind_speed=w_val,
                        boundary_layer_height=b_val,
                    )
                )

            clean_windows = self.detect_cleanest_windows(hourly_points)

            response_obj = AqiResponse(
                city=city,
                lat=lat_r,
                lon=lon_r,
                aqi=overall_aqi,
                category=category,
                dominant_pollutant=dominant,
                pollutants=PollutantBreakdown(**pollutants_map),
                weather=WeatherCondition(
                    temperature=temp,
                    humidity=humidity,
                    wind_speed=wind_speed,
                    boundary_layer_height=current_blh,
                    inversion_hint=inversion_hint,
                ),
                clean_windows=clean_windows,
                hourly_forecast=hourly_points,
                is_stale=False,
                cache_age_minutes=0.0,
                fetched_at=datetime.utcnow().isoformat(),
            )

            # Store in cache
            self.cache_repo.set(cache_key, response_obj.model_dump())
            return response_obj

        except Exception as e:
            logger.warning("Live AQI fetch failed: %s. Attempting stale cache fallback.", e)
            stale = self.cache_repo.get_stale(cache_key)
            if stale:
                stale_payload, age_minutes = stale
                stale_payload["is_stale"] = True
                stale_payload["cache_age_minutes"] = age_minutes
                return AqiResponse(**stale_payload)
            raise RuntimeError(
                f"Failed to fetch air quality data and no cached data is available: {e}"
            ) from e
