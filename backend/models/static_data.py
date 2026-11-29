"""Pydantic models for static data files."""

from pydantic import BaseModel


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
    breakpoints: dict[str, BreakpointRange]


class CpcbBreakpointsData(BaseModel):
    categories: list[CategoryBreakpoint]


class GuardrailTier(BaseModel):
    level: str
    outdoor_exercise_allowed: bool
    ventilation_allowed: bool
    mask_required: bool
    vulnerable_outdoor_allowed: bool
    mandatory_precautions: list[str]
    prohibited_actions: list[str]


class GuardrailsData(BaseModel):
    version: str
    disclaimer: str
    levels: dict[str, GuardrailTier]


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
    notes: str | None = None


class ImpactTableData(BaseModel):
    disclaimer: str
    actions: list[ImpactAction]


class AgeBandRule(BaseModel):
    id: str
    label: str
    allowed_conditions: list[str]


class MemberRulesData(BaseModel):
    age_bands: list[AgeBandRule]
    conditions: dict[str, str]
