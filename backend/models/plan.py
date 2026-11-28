"""Pydantic schemas for personalized daily air quality plan, chat, and community advisory."""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from backend.models.profile import ProfileCreate

class DayPlanItem(BaseModel):
    window: str = Field(..., description="Time window (e.g. 06:00 - 10:00 Morning Smog Peak)")
    advice: str = Field(..., description="Actionable behavioral instruction")
    who: str = Field(..., description="Target family members (e.g. All, Asthmatic Elder, Child)")
    why: str = Field(..., description="Scientific rationale grounded in diurnal inversion or pollutants")

class IndoorActionImpact(BaseModel):
    estimate: str = Field(..., description="Indicative effect range from IMPACT_TABLE")
    confidence: str = Field(..., description="'High', 'Medium', or 'Low'")
    reasoning: str = Field(..., description="Mechanism explaining why it works indoors")

class IndoorActionItem(BaseModel):
    title: str = Field(..., description="Action title from or aligned with IMPACT_TABLE")
    steps: List[str] = Field(..., description="Concrete, actionable steps")
    cost: str = Field(..., description="'free', 'low', or 'medium'")
    impact: IndoorActionImpact

class SustainableSwapItem(BaseModel):
    title: str = Field(..., description="Swap action title")
    replaces: str = Field(..., description="Habit being replaced")
    impact: str = Field(..., description="Emission or exposure reduction range from IMPACT_TABLE")
    effort: str = Field(..., description="'low', 'medium', or 'high'")

class PersonalizedPlanGenaiSchema(BaseModel):
    """Schema for Gemini response_schema (does not use default values, which Gemini API disallows)."""
    summary: str = Field(..., description="2-3 sentence overview of air quality and family stance")
    risk_headline: str = Field(..., description="Direct headline stating overall household risk")
    day_plan: List[DayPlanItem]
    indoor_actions: List[IndoorActionItem]
    sustainable_swaps: List[SustainableSwapItem]
    community_actions: List[str]
    warning_signs: List[str]
    follow_up_questions: List[str]

class PersonalizedPlan(BaseModel):
    summary: str = Field(..., description="2-3 sentence overview of air quality and family stance")
    risk_headline: str = Field(..., description="Direct headline stating overall household risk")
    day_plan: List[DayPlanItem] = Field(default_factory=list)
    indoor_actions: List[IndoorActionItem] = Field(default_factory=list)
    sustainable_swaps: List[SustainableSwapItem] = Field(default_factory=list)
    community_actions: List[str] = Field(default_factory=list)
    warning_signs: List[str] = Field(default_factory=list)
    follow_up_questions: List[str] = Field(default_factory=list)
    disclaimer: str = Field(
        default="Medical Disclaimer: PraanVayu provides environmental exposure guidance, not medical diagnosis or treatment. In case of acute breathing distress, wheezing, or chest pain, seek immediate emergency medical care.",
        description="Standard medical disclaimer"
    )
    is_fallback: bool = Field(default=False)
    generated_at: Optional[str] = None

class PlanRequest(BaseModel):
    profile: Optional[ProfileCreate] = None
    profile_id: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    city: Optional[str] = None

class ChatRequest(BaseModel):
    profile_id: str
    message: str

class ChatResponse(BaseModel):
    profile_id: str
    reply: str
    disclaimer: str

class CommunityAdvisoryRequest(BaseModel):
    lat: float
    lon: float
    city: Optional[str] = None
    audience: Optional[str] = "Apartment Society & School RWA"

class CommunityAdvisoryResponse(BaseModel):
    city: str
    aqi: int
    category: str
    advisory_title: str
    advisory_content: str
    immediate_actions: List[str]
    disclaimer: str
