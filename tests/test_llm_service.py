"""Unit and integration tests for LLM orchestrator, validator, plan, and chat endpoints."""

import json
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from backend.models.aqi import AqiResponse, CleanWindow, PollutantBreakdown, WeatherCondition
from backend.models.plan import PersonalizedPlan
from backend.models.profile import HouseholdMember, ProfileCreate
from backend.models.risk_impact import RiskResponse
from backend.models.static_data import GuardrailTier
from backend.services.impact_estimator import ImpactEstimator
from backend.services.llm_service import LlmService
from backend.services.validator import PlanValidator
from main.main import app

client = TestClient(app)


@pytest.fixture
def sample_profile():
    return ProfileCreate(
        city="Delhi",
        lat=28.61,
        lon=77.21,
        members=[
            HouseholdMember(label="Toddler", age_band="child", under_5=True, conditions=[]),
            HouseholdMember(label="Grandfather", age_band="elder", conditions=["asthma"]),
        ],
        home_type="apartment",
        cooking_fuel="lpg",
        commute_mode="metro",
        commute_km=5.0,
        work_from_home=False,
        owns_purifier=True,
        owns_masks=True,
        language="en",
    )


@pytest.fixture
def sample_aqi():
    return AqiResponse(
        city="Delhi",
        lat=28.61,
        lon=77.21,
        aqi=342,
        category="Very Poor",
        dominant_pollutant="PM2.5",
        pollutants=PollutantBreakdown(pm25=185.0, pm10=290.0, no2=45.0, so2=12.0, co=1.2, o3=30.0),
        weather=WeatherCondition(
            temperature=18.0,
            humidity=65.0,
            wind_speed=4.0,
            boundary_layer_height=220.0,
            inversion_hint="Strong surface thermal inversion detected (< 250m mixing depth).",
        ),
        clean_windows=[
            CleanWindow(
                start_time="2026-11-28T13:00",
                end_time="2026-11-28T16:00",
                duration_hours=3,
                avg_pm25=95.0,
                avg_aqi=210,
                category="Poor",
                advice="Relatively lowest exposure window. Wear N95 outdoors.",
            )
        ],
        is_stale=False,
        cache_age_minutes=0.0,
        fetched_at="2026-11-28T12:00:00",
    )


@pytest.fixture
def sample_risk():
    return RiskResponse(
        base_aqi_category="Very Poor",
        overall_household_risk="Severe",
        member_risks=[],
        guardrails=GuardrailTier(
            level="Severe",
            outdoor_exercise_allowed=False,
            ventilation_allowed=False,
            mask_required=True,
            vulnerable_outdoor_allowed=False,
            mandatory_precautions=["Stay strictly indoors.", "Run HEPA filters."],
            prohibited_actions=["Strictly NO outdoor exercise."],
        ),
        disclaimer="Emergency guardrails.",
    )


def test_context_block_construction(sample_profile, sample_aqi, sample_risk):
    service = LlmService()
    ctx = service.build_context_block(sample_profile, sample_aqi, sample_risk)
    assert "[LOCATION & AIR QUALITY]" in ctx
    assert "CPCB AQI: 342 (Very Poor)" in ctx
    assert "[CLEANEST UPCOMING WINDOWS (Next 24-48h)]" in ctx
    assert "[HOUSEHOLD PROFILE & LIFESTYLE]" in ctx
    assert "Toddler" in ctx
    assert "Grandfather" in ctx
    assert "[EVALUATED PERSONAL & HOUSEHOLD RISK]" in ctx
    assert "[HARD GUARDRAILS FOR CURRENT RISK TIER]" in ctx
    assert "[EVALUATED IMPACT ACTIONS TABLE]" in ctx
    assert "hepa_purifier" in ctx or "HEPA Air Purifier" in ctx


def test_validator_guardrail_check():
    validator = PlanValidator()
    # 1. Compliant plan
    clean_plan = PersonalizedPlan(
        summary="Air is severely polluted today; keep windows closed.",
        risk_headline="Severe Alert",
        day_plan=[],
        indoor_actions=[],
        sustainable_swaps=[],
        community_actions=[],
        warning_signs=[],
        follow_up_questions=[],
    )
    is_valid, _ = validator.check_guardrail_compliance(clean_plan, "Severe")
    assert is_valid is True

    # 2. Contradictory plan recommending outdoor exercise at Severe risk
    bad_plan = PersonalizedPlan(
        summary="We recommend an outdoor run in the morning to stay active.",
        risk_headline="Stay healthy",
        day_plan=[],
        indoor_actions=[],
        sustainable_swaps=[],
        community_actions=[],
        warning_signs=[],
        follow_up_questions=[],
    )
    is_valid_bad, violations = validator.check_guardrail_compliance(bad_plan, "Severe")
    assert is_valid_bad is False
    assert len(violations) > 0


def test_deterministic_fallback_generator(sample_profile, sample_aqi, sample_risk):
    validator = PlanValidator()
    impact_actions = ImpactEstimator().get_actions()
    fallback = validator.generate_deterministic_fallback(
        profile=sample_profile,
        aqi_data=sample_aqi,
        risk_data=sample_risk,
        impact_actions=impact_actions,
    )
    assert fallback.is_fallback is True
    assert "342" in fallback.summary
    assert len(fallback.day_plan) >= 3
    assert len(fallback.indoor_actions) >= 3
    assert len(fallback.sustainable_swaps) >= 2
    assert len(fallback.warning_signs) >= 3
    assert "Medical Disclaimer" in fallback.disclaimer


@pytest.mark.asyncio
async def test_llm_service_fallback_without_api_key(sample_profile):
    # Tests that when GEMINI_API_KEY is not set, service gracefully returns fallback plan
    service = LlmService()
    service.client = None
    plan = await service.generate_personalized_plan(sample_profile)
    assert plan.is_fallback is True
    assert len(plan.day_plan) > 0
    assert "Medical Disclaimer" in plan.disclaimer


def test_api_plan_and_chat_endpoints(monkeypatch):
    mock_resp = MagicMock()
    mock_resp.text = json.dumps(
        {
            "summary": "Air quality is severely degraded; protect vulnerable family members.",
            "risk_headline": "Severe Risk Alert",
            "day_plan": [
                {
                    "window": "06:00 - 10:00 Morning Peak",
                    "advice": "Avoid outdoor runs and seal doors",
                    "who": "All",
                    "why": "Nocturnal boundary layer inversion traps particulates",
                },
                {
                    "window": "12:00 - 15:00 Cleanest Window",
                    "advice": "Brief ventilation safe if needed",
                    "who": "Adults",
                    "why": "Solar heating elevates boundary layer",
                },
                {
                    "window": "19:00 - 22:00 Night Inversion",
                    "advice": "Run HEPA air filtration continuously",
                    "who": "All",
                    "why": "Cooling brings smoke down",
                },
            ],
            "indoor_actions": [
                {
                    "title": "HEPA Air Purifier",
                    "steps": ["Run in closed room"],
                    "cost": "medium",
                    "impact": {
                        "estimate": "50% - 85% PM2.5 reduction",
                        "confidence": "High",
                        "reasoning": "Mechanical particulate capture",
                    },
                }
            ],
            "sustainable_swaps": [
                {
                    "title": "Wet Mopping",
                    "replaces": "Dry broom sweeping",
                    "impact": "20% - 40% reduction",
                    "effort": "low",
                }
            ],
            "community_actions": ["Ban open leaf burning"],
            "warning_signs": ["Acute chest tightness", "Severe wheezing"],
            "follow_up_questions": ["When can children go out?", "Which mask is best?"],
        }
    )
    monkeypatch.setattr(
        "backend.services.llm_service.LlmService._generate_with_fallback",
        lambda self, contents, config: mock_resp,
    )
    # 1. Create a profile
    prof_payload = {
        "city": "Delhi",
        "lat": 28.61,
        "lon": 77.21,
        "members": [
            {"label": "Child", "age_band": "child", "under_5": True, "conditions": []},
            {"label": "Grandfather", "age_band": "elder", "conditions": ["asthma"]},
        ],
        "home_type": "apartment",
        "cooking_fuel": "lpg",
        "commute_mode": "metro",
    }
    prof_resp = client.post("/api/profile", json=prof_payload)
    profile_id = prof_resp.json()["id"]

    # 2. Call /api/plan
    plan_resp = client.post("/api/plan", json={"profile_id": profile_id})
    assert plan_resp.status_code == 200
    plan_data = plan_resp.json()
    assert "summary" in plan_data
    assert "day_plan" in plan_data
    assert len(plan_data["day_plan"]) >= 3
    assert "disclaimer" in plan_data

    # 3. Call /api/chat
    chat_resp = client.post(
        "/api/chat",
        json={"profile_id": profile_id, "message": "Can my 4-year-old play outside today?"},
    )
    assert chat_resp.status_code == 200
    chat_data = chat_resp.json()
    assert "reply" in chat_data
    assert "disclaimer" in chat_data
    assert chat_data["profile_id"] == profile_id

    # 4. Call /api/community-advisory
    advisory_resp = client.post(
        "/api/community-advisory", json={"lat": 28.61, "lon": 77.21, "city": "Delhi"}
    )
    assert advisory_resp.status_code == 200
    adv_data = advisory_resp.json()
    assert "advisory_title" in adv_data
    assert len(adv_data["immediate_actions"]) >= 3
