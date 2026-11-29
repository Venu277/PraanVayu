"""Deterministic rule-based risk evaluation engine."""

import json

from backend.models.profile import HouseholdMember, ProfileCreate
from backend.models.risk_impact import MemberRisk, RiskResponse
from backend.models.static_data import GuardrailsData
from main.config import settings

AQI_LEVELS = ["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"]
VULNERABLE_CONDITIONS = {"asthma", "copd", "heart_condition", "pregnancy"}


class RiskEngine:
    def __init__(self):
        self.guardrails_data = self._load_guardrails()

    def _load_guardrails(self) -> GuardrailsData:
        path = settings.DATA_DIR / "guardrails.json"
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return GuardrailsData(**data)

    def evaluate_member_risk(
        self, member: HouseholdMember, base_category: str, profile: ProfileCreate | None = None
    ) -> MemberRisk:
        """
        Evaluate personal risk for a single household member.
        Base level: AQI category index (0-5).

        Vulnerability Rules (Documented & Deterministic):
        - +1 for Young Child (under_5 == True in child band)
        - +1 for Elder (65+ years)
        - +1 for each diagnosed vulnerability condition: asthma, copd, heart_condition, pregnancy
        - Total vulnerability score is capped at +2.
        - Children (5-12) and teens (13-18) without asthma/heart conditions have base score 0,
          meaning their baseline sensitivity aligns with the ambient category unless pre-existing
          conditions or under-5 status is declared.
        - +1 for outdoor worker or long outdoor commute (>=15 km via 2-wheeler/cycle/walk).
        - Clamped to maximum index 5 ('Severe').
        """
        base_idx = AQI_LEVELS.index(base_category) if base_category in AQI_LEVELS else 2

        band_val = (
            member.age_band.value if hasattr(member.age_band, "value") else str(member.age_band)
        )

        # 1. Vulnerability evaluation
        vulnerability_score = 0
        vulnerability_tags = []

        if band_val == "child" and member.under_5:
            vulnerability_score += 1
            vulnerability_tags.append("Young Child (<5 yrs)")
        elif band_val == "elder":
            vulnerability_score += 1
            vulnerability_tags.append("Elder (65+ yrs)")

        member_conditions = [
            c.value if hasattr(c, "value") else str(c).lower() for c in member.conditions
        ]
        for cond in member_conditions:
            if cond in VULNERABLE_CONDITIONS:
                vulnerability_score += 1
                vulnerability_tags.append(cond.replace("_", " ").title())

        # Cap vulnerability boost at +2
        vulnerability_boost = min(vulnerability_score, 2)

        # 2. Exposure factor
        exposure_boost = 0
        is_outdoor_worker = "outdoor_worker" in member_conditions
        has_long_commute = False
        if (
            profile
            and profile.commute_km >= 15.0
            and profile.commute_mode in ["two_wheeler", "walk", "cycle"]
        ):
            has_long_commute = True

        if is_outdoor_worker or has_long_commute:
            exposure_boost = 1
            vulnerability_tags.append("High Outdoor Commute/Work Exposure")

        # Total personal risk index
        personal_idx = min(base_idx + vulnerability_boost + exposure_boost, len(AQI_LEVELS) - 1)
        personal_level = AQI_LEVELS[personal_idx]

        # Guardrail summary for this member's risk level
        tier = self.guardrails_data.levels.get(
            personal_level, self.guardrails_data.levels["Severe"]
        )
        summary = []
        if not tier.outdoor_exercise_allowed:
            summary.append("Outdoor exercise strictly prohibited")
        if tier.mask_required:
            summary.append("N95/FFP2 mask required when outdoors")
        if not tier.vulnerable_outdoor_allowed:
            summary.append("Remain indoors during peak inversion hours")
        summary.extend(tier.mandatory_precautions[:2])

        label = member.label or band_val.capitalize()
        return MemberRisk(
            label=label,
            age_band=band_val,
            risk_level=personal_level,
            vulnerability_tags=vulnerability_tags,
            guardrail_summary=summary,
        )

    def evaluate_household_risk(self, base_category: str, profile: ProfileCreate) -> RiskResponse:
        """
        Evaluate personal risk for each member and determine overall household risk.
        Maps the overall risk to hard guardrails.
        """
        if base_category not in AQI_LEVELS:
            base_category = "Moderate"

        member_risks: list[MemberRisk] = []
        highest_idx = AQI_LEVELS.index(base_category)

        for m in profile.members:
            m_risk = self.evaluate_member_risk(m, base_category, profile)
            member_risks.append(m_risk)
            highest_idx = max(highest_idx, AQI_LEVELS.index(m_risk.risk_level))

        # Check household-level exposure if no members defined
        if not profile.members:
            exposure_boost = 0
            if profile.commute_km >= 15.0 and profile.commute_mode in [
                "two_wheeler",
                "walk",
                "cycle",
            ]:
                exposure_boost = 1
            highest_idx = min(highest_idx + exposure_boost, len(AQI_LEVELS) - 1)

        overall_level = AQI_LEVELS[highest_idx]
        guardrails_tier = self.guardrails_data.levels.get(
            overall_level, self.guardrails_data.levels["Severe"]
        )

        return RiskResponse(
            base_aqi_category=base_category,
            overall_household_risk=overall_level,
            member_risks=member_risks,
            guardrails=guardrails_tier,
            disclaimer=self.guardrails_data.disclaimer,
        )
