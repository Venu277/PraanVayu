"""Comprehensive tests for member rules, validation matrix, age bands, and migrations."""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.models.profile import (
    AgeBand,
    Condition,
    HouseholdMember,
    ProfileCreate,
)
from backend.services.risk_engine import RiskEngine
from main.main import app
from storage.database import init_db
from storage.profile_repo import ProfileRepository, migrate_member_data

client = TestClient(app)


# 1. API endpoint GET /api/member-rules
def test_get_member_rules_endpoint():
    res = client.get("/api/member-rules")
    assert res.status_code == 200
    data = res.json()
    assert "age_bands" in data
    assert "conditions" in data
    assert len(data["age_bands"]) == 4
    band_ids = [b["id"] for b in data["age_bands"]]
    assert band_ids == ["child", "teen", "adult", "elder"]
    assert data["conditions"]["pregnancy"] == "Pregnancy"


# 2. Every valid combination is accepted
@pytest.mark.parametrize(
    "band,conditions,under_5",
    [
        (AgeBand.CHILD, [], False),
        (AgeBand.CHILD, [Condition.ASTHMA], True),
        (AgeBand.CHILD, [Condition.HEART_CONDITION], False),
        (AgeBand.CHILD, [Condition.ASTHMA, Condition.HEART_CONDITION], True),
        (AgeBand.TEEN, [], False),
        (AgeBand.TEEN, [Condition.ASTHMA], False),
        (AgeBand.TEEN, [Condition.HEART_CONDITION], False),
        (AgeBand.ADULT, [], False),
        (
            AgeBand.ADULT,
            [
                Condition.ASTHMA,
                Condition.COPD,
                Condition.HEART_CONDITION,
                Condition.PREGNANCY,
                Condition.OUTDOOR_WORKER,
            ],
            False,
        ),
        (AgeBand.ELDER, [], False),
        (
            AgeBand.ELDER,
            [Condition.ASTHMA, Condition.COPD, Condition.HEART_CONDITION, Condition.OUTDOOR_WORKER],
            False,
        ),
    ],
)
def test_valid_member_combinations(band, conditions, under_5):
    member = HouseholdMember(age_band=band, conditions=conditions, under_5=under_5)
    assert member.age_band == band
    assert member.under_5 == under_5
    assert len(member.conditions) == len(conditions)


# 3. Invalid combinations are rejected with ValidationError / 422
@pytest.mark.parametrize(
    "band,conditions,under_5,expected_msg",
    [
        # Pregnancy forbidden for child, teen, elder
        (AgeBand.CHILD, [Condition.PREGNANCY], False, "Pregnancy is only valid for adult members"),
        (AgeBand.TEEN, [Condition.PREGNANCY], False, "Pregnancy is only valid for adult members"),
        (AgeBand.ELDER, [Condition.PREGNANCY], False, "Pregnancy is only valid for adult members"),
        # COPD forbidden for child, teen
        (AgeBand.CHILD, [Condition.COPD], False, "COPD is not valid for child members"),
        (AgeBand.TEEN, [Condition.COPD], False, "COPD is not valid for teen members"),
        # Outdoor worker forbidden for child, teen
        (
            AgeBand.CHILD,
            [Condition.OUTDOOR_WORKER],
            False,
            "Outdoor worker is not valid for child members",
        ),
        (
            AgeBand.TEEN,
            [Condition.OUTDOOR_WORKER],
            False,
            "Outdoor worker is not valid for teen members",
        ),
        # under_5 forbidden on teen, adult, elder
        (AgeBand.TEEN, [], True, "under_5) is only valid for child members, not teen"),
        (AgeBand.ADULT, [], True, "under_5) is only valid for child members, not adult"),
        (AgeBand.ELDER, [], True, "under_5) is only valid for child members, not elder"),
    ],
)
def test_invalid_member_combinations_rejected(band, conditions, under_5, expected_msg):
    with pytest.raises(ValidationError) as exc:
        HouseholdMember(age_band=band, conditions=conditions, under_5=under_5)
    assert expected_msg in str(exc.value)


# 4. API rejects invalid combinations with HTTP 422
def test_api_rejects_invalid_combination_422():
    # Child with pregnancy
    payload = {
        "city": "Delhi",
        "lat": 28.61,
        "lon": 77.21,
        "members": [{"age_band": "child", "conditions": ["pregnancy"]}],
    }
    res = client.post("/api/profile", json=payload)
    assert res.status_code == 422
    assert "Pregnancy is only valid for adult members" in res.text

    # Elder with under_5
    payload_under5 = {
        "city": "Delhi",
        "lat": 28.61,
        "lon": 77.21,
        "members": [{"age_band": "elder", "conditions": [], "under_5": True}],
    }
    res_u5 = client.post("/api/profile", json=payload_under5)
    assert res_u5.status_code == 422
    assert "under_5) is only valid for child members" in res_u5.text


# 5. Empty household and >12 members rejected
def test_household_size_limits():
    # Empty household
    with pytest.raises(ValidationError):
        ProfileCreate(city="Delhi", lat=28.61, lon=77.21, members=[])

    # API returns 422 on empty members list
    res_empty = client.post(
        "/api/profile", json={"city": "Delhi", "lat": 28.61, "lon": 77.21, "members": []}
    )
    assert res_empty.status_code == 422

    # Household with 13 members (> 12)
    thirteen_members = [HouseholdMember(age_band=AgeBand.ADULT, conditions=[]) for _ in range(13)]
    with pytest.raises(ValidationError):
        ProfileCreate(city="Delhi", lat=28.61, lon=77.21, members=thirteen_members)

    # API returns 422 on > 12 members
    res_13 = client.post(
        "/api/profile",
        json={
            "city": "Delhi",
            "lat": 28.61,
            "lon": 77.21,
            "members": [{"age_band": "adult", "conditions": []} for _ in range(13)],
        },
    )
    assert res_13.status_code == 422


# 6. Risk engine results for each band, including child with and without under_5
def test_risk_engine_new_bands():
    re = RiskEngine()

    # Child WITHOUT under_5, no conditions -> Base AQI level unchanged
    child_normal = HouseholdMember(age_band=AgeBand.CHILD, conditions=[], under_5=False)
    risk_cn = re.evaluate_member_risk(child_normal, "Moderate")
    assert risk_cn.risk_level == "Moderate"

    # Child WITH under_5 -> +1 vulnerability -> Moderate + 1 = Poor
    child_u5 = HouseholdMember(age_band=AgeBand.CHILD, conditions=[], under_5=True)
    risk_u5 = re.evaluate_member_risk(child_u5, "Moderate")
    assert risk_u5.risk_level == "Poor"
    assert "Young Child (<5 yrs)" in risk_u5.vulnerability_tags

    # Child WITH under_5 AND asthma -> +2 vulnerability -> Moderate + 2 = Very Poor
    child_u5_asthma = HouseholdMember(
        age_band=AgeBand.CHILD, conditions=[Condition.ASTHMA], under_5=True
    )
    risk_u5_a = re.evaluate_member_risk(child_u5_asthma, "Moderate")
    assert risk_u5_a.risk_level == "Very Poor"

    # Teen healthy -> Base level unchanged
    teen = HouseholdMember(age_band=AgeBand.TEEN, conditions=[])
    risk_teen = re.evaluate_member_risk(teen, "Moderate")
    assert risk_teen.risk_level == "Moderate"

    # Teen with asthma -> +1 -> Poor
    teen_asthma = HouseholdMember(age_band=AgeBand.TEEN, conditions=[Condition.ASTHMA])
    risk_ta = re.evaluate_member_risk(teen_asthma, "Moderate")
    assert risk_ta.risk_level == "Poor"

    # Adult healthy -> Base level unchanged
    adult = HouseholdMember(age_band=AgeBand.ADULT, conditions=[])
    risk_adult = re.evaluate_member_risk(adult, "Moderate")
    assert risk_adult.risk_level == "Moderate"

    # Adult pregnant -> +1 -> Poor
    adult_preg = HouseholdMember(age_band=AgeBand.ADULT, conditions=[Condition.PREGNANCY])
    risk_ap = re.evaluate_member_risk(adult_preg, "Moderate")
    assert risk_ap.risk_level == "Poor"

    # Elder healthy -> +1 vulnerability -> Moderate + 1 = Poor
    elder = HouseholdMember(age_band=AgeBand.ELDER, conditions=[])
    risk_elder = re.evaluate_member_risk(elder, "Moderate")
    assert risk_elder.risk_level == "Poor"
    assert "Elder (65+ yrs)" in risk_elder.vulnerability_tags

    # Elder with COPD -> +2 vulnerability (capped) -> Moderate + 2 = Very Poor
    elder_copd = HouseholdMember(age_band=AgeBand.ELDER, conditions=[Condition.COPD])
    risk_ec = re.evaluate_member_risk(elder_copd, "Moderate")
    assert risk_ec.risk_level == "Very Poor"


# 7. Migration of old-format profiles
def test_profile_migration(tmp_path):
    db_file = str(tmp_path / "test_migration.db")
    init_db(db_file)
    # Ensure repository initializes properly
    _ = ProfileRepository(db_file)

    # Legacy raw profile representation
    raw_old_member = {
        "label": "Old Toddler",
        "age_band": "under_5",
        "conditions": ["asthma", "pregnancy"],  # 'pregnancy' was invalidly recorded in old format
    }
    migrated = migrate_member_data(raw_old_member)
    assert migrated["age_band"] == "child"
    assert migrated["under_5"] is True
    # 'pregnancy' dropped, 'asthma' retained
    assert migrated["conditions"] == ["asthma"]

    raw_old_senior = {"label": "Old Senior", "age_band": "over_65", "conditions": ["copd"]}
    migrated_senior = migrate_member_data(raw_old_senior)
    assert migrated_senior["age_band"] == "elder"
    assert migrated_senior["under_5"] is False
    assert migrated_senior["conditions"] == ["copd"]
