"""Pydantic schemas for household profile with single-source-of-truth member rules."""

import json
import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator

from main.config import settings


class AgeBand(StrEnum):
    CHILD = "child"
    TEEN = "teen"
    ADULT = "adult"
    ELDER = "elder"


class Condition(StrEnum):
    ASTHMA = "asthma"
    COPD = "copd"
    HEART_CONDITION = "heart_condition"
    PREGNANCY = "pregnancy"
    OUTDOOR_WORKER = "outdoor_worker"


def get_member_rules() -> dict[str, Any]:
    """Load member rules from /data/member_rules.json."""
    path = settings.DATA_DIR / "member_rules.json"
    if path.exists():
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {
        "age_bands": [
            {
                "id": "child",
                "label": "Child (0-12 yrs)",
                "allowed_conditions": ["asthma", "heart_condition"],
            },
            {
                "id": "teen",
                "label": "Teen (13-18 yrs)",
                "allowed_conditions": ["asthma", "heart_condition"],
            },
            {
                "id": "adult",
                "label": "Adult (19-64 yrs)",
                "allowed_conditions": [
                    "asthma",
                    "copd",
                    "heart_condition",
                    "pregnancy",
                    "outdoor_worker",
                ],
            },
            {
                "id": "elder",
                "label": "Elder (65+ yrs)",
                "allowed_conditions": ["asthma", "copd", "heart_condition", "outdoor_worker"],
            },
        ],
        "conditions": {
            "asthma": "Asthma",
            "copd": "COPD",
            "heart_condition": "Heart condition",
            "pregnancy": "Pregnancy",
            "outdoor_worker": "Outdoor worker / long outdoor commute",
        },
    }


class HouseholdMember(BaseModel):
    age_band: AgeBand = Field(
        ..., description="Age category: child (0-12), teen (13-18), adult (19-64), elder (65+)"
    )
    conditions: list[Condition] = Field(
        default_factory=list, description="Health vulnerability tags allowed for this age band"
    )
    under_5: bool = Field(
        default=False, description="Whether child is under 5 years old (valid only for child band)"
    )
    nickname: str | None = Field(
        default=None, max_length=20, description="Optional cosmetic nickname (max 20 characters)"
    )
    label: str | None = Field(
        default=None, description="Auto-generated role identifier (e.g. Adult 1, Child 1)"
    )

    @model_validator(mode="after")
    def validate_conditions_and_age(self) -> "HouseholdMember":
        rules = get_member_rules()
        band_rule = next((b for b in rules["age_bands"] if b["id"] == self.age_band.value), None)
        allowed = set(band_rule["allowed_conditions"]) if band_rule else set()

        # Rule 1: under_5 is allowed ONLY for child
        if self.under_5 and self.age_band != AgeBand.CHILD:
            raise ValueError(
                f"Younger than 5 years (under_5) is only valid for child members, not {self.age_band.value}."
            )

        # Rule 2: Conditions must be in allowed list for the band
        for c in self.conditions:
            cond_val = c.value if isinstance(c, Condition) else str(c)
            if cond_val not in allowed:
                if cond_val == "pregnancy":
                    raise ValueError("Pregnancy is only valid for adult members.")
                elif cond_val == "copd":
                    raise ValueError(f"COPD is not valid for {self.age_band.value} members.")
                elif cond_val == "outdoor_worker":
                    raise ValueError(
                        f"Outdoor worker is not valid for {self.age_band.value} members."
                    )
                else:
                    raise ValueError(
                        f"Condition '{cond_val}' is not allowed for {self.age_band.value} members."
                    )

        # Assign default label if missing
        if not self.label:
            self.label = self.age_band.value.capitalize()

        return self


class ProfileCreate(BaseModel):
    city: str = Field(..., description="City name (e.g. Delhi, Mumbai)")
    lat: float = Field(..., description="Latitude coordinate")
    lon: float = Field(..., description="Longitude coordinate")
    members: list[HouseholdMember] = Field(
        ...,
        min_length=1,
        max_length=12,
        description="Household members list (at least 1 and at most 12 members required)",
    )
    home_type: str = Field(
        default="apartment", description="apartment, independent_house, or informal_settlement"
    )
    cooking_fuel: str = Field(default="lpg", description="lpg, induction, biomass, or other")
    commute_mode: str = Field(
        default="metro", description="metro, bus, car, two_wheeler, walk, cycle, or wfh"
    )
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

    @model_validator(mode="after")
    def format_member_labels(self) -> "ProfileCreate":
        """Auto-generate structured display labels for members (e.g. Adult 1, Child 1)."""
        counts: dict[str, int] = {"child": 0, "teen": 0, "adult": 0, "elder": 0}
        for m in self.members:
            counts[m.age_band.value] += 1
            band_title = m.age_band.value.capitalize()
            # If label is empty, generic, or just band name, assign numbered label
            if (
                not m.label
                or m.label in ["Member", band_title]
                or m.label.startswith(f"{band_title} ")
            ):
                label = f"{band_title} {counts[m.age_band.value]}"
                if m.nickname:
                    label += f" ({m.nickname})"
                m.label = label
        return self


class Profile(ProfileCreate):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
