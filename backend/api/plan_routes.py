"""Personalized Plan, Chat, and Community Advisory API routes."""
from fastapi import APIRouter, HTTPException
from backend.models.plan import (
    PlanRequest,
    PersonalizedPlan,
    ChatRequest,
    ChatResponse,
    CommunityAdvisoryRequest,
    CommunityAdvisoryResponse
)
from backend.services.llm_service import LlmService
from storage.profile_repo import ProfileRepository

router = APIRouter(prefix="/api", tags=["Plan & Chat"])
llm_service = LlmService()
profile_repo = ProfileRepository()

@router.post("/plan", response_model=PersonalizedPlan)
async def generate_plan(request: PlanRequest):
    """
    Generate a full personalized daily air quality plan grounded strictly in
    deterministic air quality, weather inversion, personal risk, guardrails, and impact tables.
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

    try:
        plan = await llm_service.generate_personalized_plan(
            profile=profile,
            lat=request.lat,
            lon=request.lon,
            city=request.city
        )
        return plan
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate plan: {str(e)}")

@router.post("/chat", response_model=ChatResponse)
async def chat_interaction(request: ChatRequest):
    """
    Follow-up chat assistant grounded in profile context, current AQI, and previous turns.
    """
    try:
        response = await llm_service.answer_chat(
            profile_id=request.profile_id,
            message=request.message
        )
        return response
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat processing failed: {str(e)}")

@router.post("/community-advisory", response_model=CommunityAdvisoryResponse)
async def generate_community_advisory_endpoint(request: CommunityAdvisoryRequest):
    """
    Generate an actionable one-page advisory for apartment societies, schools, or RWAs.
    """
    try:
        advisory = await llm_service.generate_community_advisory(
            lat=request.lat,
            lon=request.lon,
            city=request.city,
            audience=request.audience or "Apartment Society & School RWA"
        )
        return advisory
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate advisory: {str(e)}")
