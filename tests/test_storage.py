"""Unit tests for SQLite storage layer and repositories."""

import pytest

from backend.models.profile import HouseholdMember, ProfileCreate
from storage.aqi_cache_repo import AqiCacheRepository
from storage.chat_repo import ChatRepository
from storage.database import init_db
from storage.profile_repo import ProfileRepository


@pytest.fixture
def temp_db(tmp_path):
    db_file = str(tmp_path / "test_praanvayu.db")
    init_db(db_file)
    return db_file


def test_profile_repository_crud(temp_db):
    repo = ProfileRepository(temp_db)

    # 1. Create Profile
    profile_in = ProfileCreate(
        city="Delhi",
        lat=28.6139,  # Should round to 28.61
        lon=77.2090,  # Should round to 77.21
        members=[
            HouseholdMember(
                label="Elderly Mother", age_band="elder", conditions=["asthma", "heart_condition"]
            ),
            HouseholdMember(label="Toddler", age_band="child", under_5=True, conditions=[]),
        ],
        home_type="apartment",
        cooking_fuel="lpg",
        commute_mode="metro",
        commute_km=12.5,
        work_from_home=False,
        owns_purifier=True,
        owns_masks=True,
        language="en",
    )
    profile = repo.create(profile_in)
    assert profile.id is not None
    assert profile.lat == 28.61
    assert profile.lon == 77.21
    assert len(profile.members) == 2

    # 2. Get Profile
    fetched = repo.get(profile.id)
    assert fetched is not None
    assert fetched.city == "Delhi"
    assert fetched.members[0].label == "Elderly Mother"
    assert fetched.members[0].conditions == ["asthma", "heart_condition"]

    # 3. Update Profile
    update_data = ProfileCreate(
        city="Delhi",
        lat=28.61,
        lon=77.21,
        members=[
            HouseholdMember(label="Elderly Mother", age_band="elder", conditions=["asthma"]),
        ],
        home_type="apartment",
        cooking_fuel="induction",
        commute_mode="wfh",
        commute_km=0.0,
        work_from_home=True,
        owns_purifier=True,
        owns_masks=True,
        language="hi",
    )
    updated = repo.update(profile.id, update_data)
    assert updated is not None
    assert updated.cooking_fuel == "induction"
    assert updated.language == "hi"
    assert len(updated.members) == 1

    # 4. List Profiles
    all_profiles = repo.list_all()
    assert len(all_profiles) >= 1
    assert any(p.id == profile.id for p in all_profiles)


def test_chat_repository(temp_db):
    profile_repo = ProfileRepository(temp_db)
    chat_repo = ChatRepository(temp_db)

    # Create parent profile
    profile = profile_repo.create(
        ProfileCreate(
            city="Mumbai",
            lat=19.07,
            lon=72.88,
            members=[HouseholdMember(age_band="adult", conditions=[])],
        )
    )

    # Add messages
    chat_repo.add_message(profile.id, "user", "Can my child play outside today?")
    chat_repo.add_message(
        profile.id, "assistant", "Based on current AQI, outdoor play is not advised."
    )
    chat_repo.add_message(profile.id, "user", "What about in the afternoon?")

    history = chat_repo.get_history(profile.id, limit=10)
    assert len(history) == 3
    assert history[0]["role"] == "user"
    assert history[0]["message"] == "Can my child play outside today?"
    assert history[1]["role"] == "assistant"
    assert history[2]["message"] == "What about in the afternoon?"

    # Test limit
    recent = chat_repo.get_history(profile.id, limit=2)
    assert len(recent) == 2
    assert recent[0]["role"] == "assistant"
    assert recent[1]["role"] == "user"


def test_aqi_cache_repository(temp_db):
    cache_repo = AqiCacheRepository(temp_db)
    key = "28.61_77.21"
    sample_payload = {"city": "Delhi", "aqi": 342, "category": "Very Poor"}

    # 1. Miss
    miss = cache_repo.get(key)
    assert miss is None
    assert cache_repo.get_stale(key) is None

    # 2. Store
    cache_repo.set(key, sample_payload)

    # 3. Hit within max age
    hit = cache_repo.get(key, max_age_seconds=10)
    assert hit is not None
    data, age = hit
    assert data["aqi"] == 342
    assert age >= 0.0

    # 4. Expired fresh get, but stale hit available
    hit_expired = cache_repo.get(key, max_age_seconds=-1)  # forced expiration
    assert hit_expired is None
    stale_hit = cache_repo.get_stale(key)
    assert stale_hit is not None
    stale_data, stale_age = stale_hit
    assert stale_data["aqi"] == 342
    assert stale_age >= 0.0
