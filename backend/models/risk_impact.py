"""Pydantic schemas for Risk Engine and Inhaled Dose / Impact Estimator."""

from pydantic import BaseModel, Field

from backend.models.profile import ProfileCreate
from backend.models.static_data import GuardrailTier


class MemberRisk(BaseModel):
    label: str
    age_band: str
    risk_level: str
    vulnerability_tags: list[str]
    guardrail_summary: list[str]


class RiskRequest(BaseModel):
    profile: ProfileCreate | None = None
    profile_id: str | None = None
    aqi_category: str | None = Field(
        None, description="Good, Satisfactory, Moderate, Poor, Very Poor, or Severe"
    )
    lat: float | None = None
    lon: float | None = None


class RiskResponse(BaseModel):
    base_aqi_category: str
    overall_household_risk: str
    member_risks: list[MemberRisk]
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
