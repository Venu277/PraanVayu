"""Pydantic models for static data files."""
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

class CityItem(BaseModel):
    id: str
    name: str
    state: str
    lat: float
    lon: float

class BreakpointRange(BaseModel):
    c_low: float
    c_high: float

class CategoryBreakpoint(BaseModel):
    name: str
    aqi_min: int
    aqi_max: int
    color: str
    description: str
    breakpoints: Dict[str, BreakpointRange]

class CpcbBreakpointsData(BaseModel):
    categories: List[CategoryBreakpoint]

class GuardrailTier(BaseModel):
    level: str
    outdoor_exercise_allowed: bool
    ventilation_allowed: bool
    mask_required: bool
    vulnerable_outdoor_allowed: bool
    mandatory_precautions: List[str]
    prohibited_actions: List[str]

class GuardrailsData(BaseModel):
    version: str
    disclaimer: str
    levels: Dict[str, GuardrailTier]

class ImpactAction(BaseModel):
    id: str
    title: str
    mechanism: str
    indicative_effect_range: str
    reduction_min_pct: float
    reduction_max_pct: float
    confidence: str
    cost: str
    effort: str
    category: str
    notes: Optional[str] = None

class ImpactTableData(BaseModel):
    disclaimer: str
    actions: List[ImpactAction]

class AgeBandRule(BaseModel):
    id: str
    label: str
    allowed_conditions: List[str]

class MemberRulesData(BaseModel):
    age_bands: List[AgeBandRule]
    conditions: Dict[str, str]
