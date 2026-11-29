"""Unit tests for Risk Engine, Impact Estimator, Inhaled Dose calculator, and endpoints."""

import pytest
from fastapi.testclient import TestClient

from backend.models.profile import HouseholdMember, ProfileCreate
from backend.models.risk_impact import ActivityScenario
from backend.services.impact_estimator import ImpactEstimator
from backend.services.risk_engine import RiskEngine
from main.main import app

client = TestClient(app)


@pytest.fixture
def risk_engine():
    return RiskEngine()


@pytest.fixture
def impact_estimator():
    return ImpactEstimator()


# Parametrized tests for deterministic risk evaluation
@pytest.mark.parametrize(
    "base_aqi,member,expected_risk",
    [
        ("Good", HouseholdMember(label="Adult 1", age_band="adult", conditions=[]), "Good"),
        (
            "Moderate",
            HouseholdMember(label="Child 1", age_band="child", under_5=True, conditions=[]),
            "Poor",  # Moderate (idx 2) + 1 = Poor (idx 3)
        ),
        (
            "Moderate",
            HouseholdMember(
                label="Elder 1", age_band="elder", conditions=["asthma", "heart_condition"]
            ),
            "Very Poor",  # Moderate (idx 2) + 2 (capped) = Very Poor (idx 4)
        ),
        (
            "Poor",
            HouseholdMember(
                label="Elder 1", age_band="elder", conditions=["asthma", "outdoor_worker"]
            ),
            "Severe",  # Poor (idx 3) + 1 (asthma) + 1 (elder) + 1 (outdoor worker) = 6 -> clamped to Severe (idx 5)
        ),
        (
            "Severe",
            HouseholdMember(label="Adult 1", age_band="adult", conditions=[]),
            "Severe",  # Clamped at Severe
        ),
    ],
)
def test_risk_engine_parametrized(risk_engine, base_aqi, member, expected_risk):
    risk = risk_engine.evaluate_member_risk(member, base_aqi)
    assert risk.risk_level == expected_risk
    assert risk.label == member.label


def test_household_risk_guardrails_mapping(risk_engine):
    profile = ProfileCreate(
        city="Delhi",
        lat=28.61,
        lon=77.21,
        members=[
            HouseholdMember(label="Adult 1", age_band="adult", conditions=[]),
            HouseholdMember(label="Elder 1", age_band="elder", conditions=["copd"]),
        ],
    )
    res = risk_engine.evaluate_household_risk(base_category="Poor", profile=profile)
    # Adult is Poor (idx 3); Elder with COPD is Poor + 2 = Severe (idx 5)
    assert res.overall_household_risk == "Severe"
    assert res.guardrails.outdoor_exercise_allowed is False
    assert res.guardrails.mask_required is True
    assert len(res.member_risks) == 2


def test_inhaled_dose_calculator(impact_estimator):
    # Adult exercising for 1 hr in PM2.5 = 100 µg/m³ without mask:
    # 100 * 2.2 * 1.0 * 1.0 = 220 µg
    sc_unmasked = ActivityScenario(
        name="Jogging unmasked",
        pm25=100.0,
        activity="exercise",
        age_group="adult",
        hours=1.0,
        mask_type="none",
    )
    dose_unmasked = impact_estimator.calculate_inhaled_dose(sc_unmasked)
    assert dose_unmasked == 220.0

    # With N95 mask (95% reduction, penetration = 0.05):
    # 100 * 2.2 * 1.0 * 0.05 = 11 µg
    sc_masked = ActivityScenario(
        name="Jogging with N95",
        pm25=100.0,
        activity="exercise",
        age_group="adult",
        hours=1.0,
        mask_type="n95",
    )
    dose_masked = impact_estimator.calculate_inhaled_dose(sc_masked)
    assert dose_masked == 11.0


def test_whatif_scenario_comparison(impact_estimator):
    # Compare 5 PM outdoor jog (PM2.5 = 200, 1 hr, exercise, no mask)
    # vs 1 PM walk (PM2.5 = 80, 0.5 hr, light walk, N95 mask)
    sc_a = ActivityScenario(
        name="5 PM Peak Smog Jog",
        pm25=200.0,
        activity="exercise",
        age_group="adult",
        hours=1.0,
        mask_type="none",
    )
    sc_b = ActivityScenario(
        name="1 PM Clean Window Walk with N95",
        pm25=80.0,
        activity="light_walk",
        age_group="adult",
        hours=0.5,
        mask_type="n95",
    )
    comparison = impact_estimator.compare_scenarios(sc_a, sc_b)
    # Dose A: 200 * 2.2 * 1.0 * 1.0 = 440 µg
    # Dose B: 80 * 1.0 * 0.5 * 0.05 = 2 µg
    assert comparison.dose_a_ug == 440.0
    assert comparison.dose_b_ug == 2.0
    assert comparison.ratio == 220.0
    assert comparison.reduction_pct == 99.5
    assert "reduces personal inhaled PM2.5 dose by 99.5%" in comparison.interpretation
    assert "Indicative ranges" in comparison.disclaimer


def test_api_risk_and_whatif_endpoints():
    # 1. Profile create
    prof_payload = {
        "city": "Lucknow",
        "lat": 26.8467,
        "lon": 80.9462,
        "members": [{"age_band": "child", "under_5": True, "conditions": []}],
        "home_type": "apartment",
        "cooking_fuel": "lpg",
        "commute_mode": "metro",
        "commute_km": 5.0,
    }
    p_resp = client.post("/api/profile", json=prof_payload)
    assert p_resp.status_code == 200
    profile_data = p_resp.json()
    p_id = profile_data["id"]
    assert profile_data["lat"] == 26.85  # Rounded to 2 decimals

    # 2. POST /api/risk using profile_id
    r_resp = client.post("/api/risk", json={"profile_id": p_id, "aqi_category": "Poor"})
    assert r_resp.status_code == 200
    risk_data = r_resp.json()
    assert risk_data["overall_household_risk"] == "Very Poor"  # Poor + 1 (under_5) = Very Poor
    assert risk_data["member_risks"][0]["risk_level"] == "Very Poor"

    # 3. POST /api/whatif
    whatif_payload = {
        "scenario_a": {
            "name": "Morning Outdoor Play",
            "pm25": 180.0,
            "activity": "exercise",
            "age_group": "child",
            "hours": 1.0,
            "mask_type": "none",
        },
        "scenario_b": {
            "name": "Afternoon Indoor Play",
            "pm25": 40.0,
            "activity": "exercise",
            "age_group": "child",
            "hours": 1.0,
            "mask_type": "none",
        },
    }
    w_resp = client.post("/api/whatif", json=whatif_payload)
    assert w_resp.status_code == 200
    w_data = w_resp.json()
    assert w_data["dose_a_ug"] > w_data["dose_b_ug"]
    assert w_data["reduction_pct"] > 70.0
    assert "Indicative ranges" in w_data["disclaimer"]
