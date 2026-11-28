"""Risk evaluation and what-if scenario comparison API routes."""
from fastapi import APIRouter, HTTPException
from backend.models.risk_impact import RiskRequest, RiskResponse, WhatIfRequest, WhatIfResponse
from backend.services.risk_engine import RiskEngine
from backend.services.impact_estimator import ImpactEstimator
from backend.services.aqi_service import AqiService
from storage.profile_repo import ProfileRepository

router = APIRouter(prefix="/api", tags=["Risk & Impact"])

risk_engine = RiskEngine()
impact_estimator = ImpactEstimator()
aqi_service = AqiService()
profile_repo = ProfileRepository()

@router.post("/risk", response_model=RiskResponse)
async def evaluate_risk(request: RiskRequest):
    """
    Deterministic rule-based risk evaluation for household members and overall household.
    Maps risk levels to strict, non-negotiable safety guardrails.
    """
    profile = request.profile
    if not profile and request.profile_id:
        profile = profile_repo.get(request.profile_id)
        if not profile:
            raise HTTPException(status_code=404, detail="Household profile not found")

    if not profile:
        raise HTTPException(
            status_code=400,
            detail="Either profile data or a valid profile_id must be provided"
        )

    # Determine base AQI category
    category = request.aqi_category
    if not category:
        lat = request.lat if request.lat is not None else profile.lat
        lon = request.lon if request.lon is not None else profile.lon
        try:
            aq_data = await aqi_service.get_aqi_data(lat=lat, lon=lon, city=profile.city)
            category = aq_data.category
        except Exception:
            category = "Moderate"

    response = risk_engine.evaluate_household_risk(base_category=category, profile=profile)
    return response

@router.post("/whatif", response_model=WhatIfResponse)
async def compare_whatif_scenarios(request: WhatIfRequest):
    """
    Empirical inhaled-dose calculator comparing two behavioral scenarios
    (e.g. 5 PM outdoor jog without mask vs 1 PM walk with N95 mask).
    Fully deterministic; returns dose in µg and relative exposure reduction ratio.
    """
    return impact_estimator.compare_scenarios(
        scenario_a=request.scenario_a,
        scenario_b=request.scenario_b
    )
