"""Deterministic rule-based risk evaluation engine."""

import json

from backend.models.profile import HouseholdMember, ProfileCreate
from backend.models.risk_impact import MemberRisk, RiskResponse
from backend.models.static_data import GuardrailsData
from main.config import settings

AQI_LEVELS = ["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"]
VULNERABLE_CONDITIONS = {"asthma", "copd", "heart_condition", "pregnancy"}


class RiskEngine:
    """Deterministic rule-based risk evaluation engine based on CPCB standards."""

    def __init__(self) -> None:
        """Initialize RiskEngine and load safety guardrails from data store."""
        self.guardrails_data = self._load_guardrails()

    def _load_guardrails(self) -> GuardrailsData:
        """Load and parse statutory guardrail levels and guidelines from JSON."""
        path = settings.DATA_DIR / "guardrails.json"
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return GuardrailsData(**data)

    def evaluate_member_risk(
        self, member: HouseholdMember, base_category: str, profile: ProfileCreate | None = None
    ) -> MemberRisk:
        """Evaluate personal risk and vulnerability index for a single household member.

        Args:
            member: Household member demographics, age band, and conditions.
            base_category: CPCB ambient AQI category (e.g. 'Poor', 'Very Poor').
            profile: Optional household profile containing commute and lifestyle factors.

        Returns:
            MemberRisk: Member-specific personal risk level, vulnerability tags, and guardrails.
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
        """Evaluate personal risks for all household members and derive overall household risk.

        Args:
            base_category: Ambient CPCB AQI classification.
            profile: Complete household profile with member list and environment parameters.

        Returns:
            RiskResponse: Aggregated household risk level, individual evaluations, and guardrail directives.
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
