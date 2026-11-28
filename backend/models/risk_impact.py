"""Pydantic schemas for Risk Engine and Inhaled Dose / Impact Estimator."""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from backend.models.profile import ProfileCreate, Profile
from backend.models.static_data import GuardrailTier

class MemberRisk(BaseModel):
    label: str
    age_band: str
    risk_level: str
    vulnerability_tags: List[str]
    guardrail_summary: List[str]

class RiskRequest(BaseModel):
    profile: Optional[ProfileCreate] = None
    profile_id: Optional[str] = None
    aqi_category: Optional[str] = Field(None, description="Good, Satisfactory, Moderate, Poor, Very Poor, or Severe")
    lat: Optional[float] = None
    lon: Optional[float] = None

class RiskResponse(BaseModel):
    base_aqi_category: str
    overall_household_risk: str
    member_risks: List[MemberRisk]
    guardrails: GuardrailTier
    disclaimer: str

class ActivityScenario(BaseModel):
    name: str = Field(..., description="Scenario description (e.g. 5 PM Outdoor Run)")
    pm25: float = Field(..., ge=0.0, description="Ambient PM2.5 in µg/m³")
    activity: str = Field(..., description="'rest', 'light_walk', or 'exercise'")
    age_group: str = Field(..., description="'child', 'teen', 'adult', or 'elder'")
    hours: float = Field(..., gt=0.0, description="Duration in hours")
    mask_type: str = Field(default="none", description="'none', 'surgical', or 'n95'")

class WhatIfRequest(BaseModel):
    scenario_a: ActivityScenario
    scenario_b: ActivityScenario

class WhatIfResponse(BaseModel):
    scenario_a_name: str
    scenario_b_name: str
    dose_a_ug: float
    dose_b_ug: float
    ratio: float
    reduction_pct: float
    interpretation: str
    disclaimer: str
