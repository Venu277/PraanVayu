"""Pydantic schemas for household profile."""
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field, field_validator
import uuid

class HouseholdMember(BaseModel):
    label: str = Field(..., description="Privacy-safe role identifier (e.g. Child, Grandmother, Father)")
    age_band: str = Field(
        ...,
        description="Age category: 'under_5', '5_to_17', '18_to_64', or 'over_65'"
    )
    conditions: List[str] = Field(
        default_factory=list,
        description="Health vulnerability tags: 'asthma', 'copd', 'heart_condition', 'pregnancy', 'outdoor_worker'"
    )

class ProfileCreate(BaseModel):
    city: str = Field(..., description="City name (e.g. Delhi, Mumbai)")
    lat: float = Field(..., description="Latitude coordinate")
    lon: float = Field(..., description="Longitude coordinate")
    members: List[HouseholdMember] = Field(default_factory=list)
    home_type: str = Field(default="apartment", description="apartment, independent_house, or informal_settlement")
    cooking_fuel: str = Field(default="lpg", description="lpg, induction, biomass, or other")
    commute_mode: str = Field(default="metro", description="metro, bus, car, two_wheeler, walk, cycle, or wfh")
    commute_km: float = Field(default=5.0, ge=0.0)
    work_from_home: bool = Field(default=False)
    owns_purifier: bool = Field(default=False)
    owns_masks: bool = Field(default=False)
    language: str = Field(default="en")

    @field_validator("lat", "lon")
    @classmethod
    def round_coordinates(cls, v: float) -> float:
        """Enforce privacy by rounding coordinates to 2 decimal places (~1.1 km)."""
        return round(float(v), 2)

class Profile(ProfileCreate):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
