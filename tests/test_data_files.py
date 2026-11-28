"""Test static data files loading and schema validation."""
import json
from pathlib import Path
from backend.models.static_data import (
    CityItem,
    CpcbBreakpointsData,
    GuardrailsData,
    ImpactTableData,
    MemberRulesData
)
from main.config import settings

def test_cities_json():
    path = settings.DATA_DIR / "cities.json"
    assert path.exists(), f"Missing {path}"
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    assert isinstance(data, list)
    assert len(data) >= 10
    cities = [CityItem(**c) for c in data]
    city_ids = [c.id for c in cities]
    assert "delhi" in city_ids
    assert "mumbai" in city_ids
    assert "bengaluru" in city_ids

def test_cpcb_breakpoints_json():
    path = settings.DATA_DIR / "cpcb_breakpoints.json"
    assert path.exists(), f"Missing {path}"
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    parsed = CpcbBreakpointsData(**data)
    category_names = [c.name for c in parsed.categories]
    expected = ["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"]
    assert category_names == expected
    # Verify PM2.5 and PM10 exist for all categories
    for cat in parsed.categories:
        assert "pm25" in cat.breakpoints
        assert "pm10" in cat.breakpoints

def test_guardrails_json():
    path = settings.DATA_DIR / "guardrails.json"
    assert path.exists(), f"Missing {path}"
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    parsed = GuardrailsData(**data)
    assert "Severe" in parsed.levels
    assert "Good" in parsed.levels
    assert not parsed.levels["Severe"].outdoor_exercise_allowed
    assert parsed.levels["Good"].outdoor_exercise_allowed
    assert parsed.disclaimer

def test_impact_table_json():
    path = settings.DATA_DIR / "impact_table.json"
    assert path.exists(), f"Missing {path}"
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    parsed = ImpactTableData(**data)
    assert "Indicative ranges" in parsed.disclaimer
    action_ids = [a.id for a in parsed.actions]
    # Check all required actions are present
    required_actions = [
        "hepa_purifier",
        "closing_windows_peak",
        "n95_mask",
        "shift_exercise_window",
        "wet_mopping",
        "public_transit_swap",
        "clean_cooking_fuel",
        "zero_waste_burning",
        "seal_draft_gaps",
        "diy_box_fan_filter",
        "houseplants"
    ]
    for req in required_actions:
        assert req in action_ids, f"Missing required impact action: {req}"
    # Verify houseplants has low confidence
    houseplants = next(a for a in parsed.actions if a.id == "houseplants")
    assert houseplants.confidence == "Low"

def test_prompt_templates():
    prompts_dir = settings.DATA_DIR / "prompts"
    for name in ["system_prompt.txt", "plan_prompt.txt", "chat_prompt.txt"]:
        p = prompts_dir / name
        assert p.exists(), f"Missing prompt file {p}"
        content = p.read_text(encoding="utf-8")
        assert len(content) > 100

def test_member_rules_json():
    path = settings.DATA_DIR / "member_rules.json"
    assert path.exists(), f"Missing {path}"
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    parsed = MemberRulesData(**data)
    band_ids = [b.id for b in parsed.age_bands]
    assert band_ids == ["child", "teen", "adult", "elder"]
    assert "pregnancy" in parsed.conditions
    assert "copd" in parsed.conditions
    # Pregnancy allowed only for adult
    for b in parsed.age_bands:
        if b.id == "adult":
            assert "pregnancy" in b.allowed_conditions
        else:
            assert "pregnancy" not in b.allowed_conditions
        # COPD and outdoor worker not allowed for child or teen
        if b.id in ["child", "teen"]:
            assert "copd" not in b.allowed_conditions
            assert "outdoor_worker" not in b.allowed_conditions
