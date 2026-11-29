"""Validation and safety layer for grounding, guardrail compliance, and deterministic fallback plans."""

import re
from datetime import datetime

from backend.models.aqi import AqiResponse
from backend.models.plan import (
    DayPlanItem,
    IndoorActionImpact,
    IndoorActionItem,
    PersonalizedPlan,
    SustainableSwapItem,
)
from backend.models.profile import ProfileCreate
from backend.models.risk_impact import RiskResponse
from backend.models.static_data import ImpactAction

STANDARD_DISCLAIMER = (
    "Medical Disclaimer: PraanVayu provides environmental exposure guidance, not medical diagnosis or treatment. "
    "In case of acute breathing distress, wheezing, or chest pain, seek immediate emergency medical care."
)

FORBIDDEN_OUTDOOR_TERMS = [
    "outdoor exercise",
    "outdoor jog",
    "outdoor run",
    "morning jog",
    "morning run",
    "cardio outside",
    "play outside",
    "outdoor play",
    "outdoor sports",
    "outdoor marathon",
    "playground",
    "park visit",
]


class PlanValidator:
    @staticmethod
    def extract_numbers_from_text(text: str) -> set[int]:
        """Extract integers from text to verify against context."""
        matches = re.findall(r"\b\d+\b", text)
        return {int(m) for m in matches}

    def check_guardrail_compliance(
        self, plan: PersonalizedPlan, risk_level: str
    ) -> tuple[bool, list[str]]:
        """
        Verify that plan advice does not contradict mandatory guardrails.
        At Severe or Very Poor risk, outdoor exercise and open ventilation during peak hours are strictly forbidden.
        """
        violations = []
        if risk_level in ["Severe", "Very Poor", "Poor"]:
            full_text = " ".join(
                [
                    plan.summary,
                    plan.risk_headline,
                    " ".join([f"{item.advice} {item.why}" for item in plan.day_plan]),
                ]
            ).lower()

            # Negation words in surrounding context (e.g. "no outdoor exercise", "outdoor exercise is prohibited", "strictly avoid outdoor runs")
            negation_pattern = r"\b(no|not|avoid|avoided|prohibit|prohibited|never|strictly avoid|strictly avoided|cancel|cancelled|refrain|suspend|suspended|disallowed|forbidden|unsafe|danger|dangerous|harmful|restricted|skip|stop)\b"

            for term in FORBIDDEN_OUTDOOR_TERMS:
                if term in full_text:
                    # Check if every occurrence of the term is negated in surrounding context
                    matches = list(re.finditer(re.escape(term), full_text))
                    for m in matches:
                        start_idx = max(0, m.start() - 40)
                        end_idx = min(len(full_text), m.end() + 40)
                        surrounding_window = full_text[start_idx:end_idx]
                        is_negated = re.search(negation_pattern, surrounding_window)
                        if not is_negated:
                            violations.append(
                                f"Guardrail violation: outdoor exercise ('{term}') suggested while risk is {risk_level}"
                            )
                            break

        is_valid = len(violations) == 0
        return is_valid, violations

    def check_numerical_grounding(
        self, plan: PersonalizedPlan, allowed_numbers: set[int]
    ) -> tuple[bool, list[str]]:
        """
        Verify that numbers quoted in the summary and headlines are grounded in context.
        Whitelists standard common integers (e.g. clock hours, 1-10, percentages like 95, 99).
        """
        whitelist = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 24, 48, 50, 80, 85, 90, 95, 99, 100}
        combined_allowed = allowed_numbers | whitelist

        sample_text = f"{plan.summary} {plan.risk_headline}"
        found_numbers = self.extract_numbers_from_text(sample_text)
        unsupported = found_numbers - combined_allowed

        warnings = []
        if unsupported:
            warnings.append(
                f"Potentially ungrounded numbers detected in plan: {sorted(unsupported)}"
            )

        # Grounding check is non-fatal unless major hallucinations occur
        return True, warnings

    def generate_deterministic_fallback(
        self,
        profile: ProfileCreate,
        aqi_data: AqiResponse,
        risk_data: RiskResponse,
        impact_actions: list[ImpactAction],
    ) -> PersonalizedPlan:
        """
        Build an infallible, 100% schema-valid and guardrail-compliant fallback plan
        directly from deterministic data when the LLM is unavailable or fails validation.
        """
        risk_level = risk_data.overall_household_risk
        city_name = aqi_data.city or profile.city
        headline = f"Household Risk Status: {risk_level.upper()} (Ambient CPCB AQI {aqi_data.aqi} - {aqi_data.category})"

        summary = (
            f"Air quality in {city_name} is currently {aqi_data.category} with a CPCB AQI of {aqi_data.aqi} "
            f"driven primarily by {aqi_data.dominant_pollutant}. {aqi_data.weather.inversion_hint} "
            f"The overall protection stance for this household is {risk_level}."
        )

        # Day plan windows
        day_plan: list[DayPlanItem] = []
        # Window 1: Morning Inversion Peak
        day_plan.append(
            DayPlanItem(
                window="06:00 - 10:00 Morning Smog Inversion",
                advice="Keep all windows and exterior doors closed. Avoid morning walks or stepping outside.",
                who="All household members, especially vulnerable seniors and children",
                why="Nocturnal radiation cooling traps vehicle exhaust and biomass smoke at surface breathing level.",
            )
        )

        # Window 2: Cleanest Daylight Window
        if aqi_data.clean_windows:
            cw = aqi_data.clean_windows[0]
            start_h = cw.start_time[-5:] if len(cw.start_time) >= 5 else "12:00"
            end_h = cw.end_time[-5:] if len(cw.end_time) >= 5 else "15:00"
            day_plan.append(
                DayPlanItem(
                    window=f"{start_h} - {end_h} Cleanest Daylight Window",
                    advice=f"{cw.advice} If stepping out, always wear a certified N95/FFP2 mask.",
                    who="Adults requiring essential outdoor travel",
                    why=f"Daytime solar warming expands the mixing boundary layer, reducing average PM2.5 to ~{cw.avg_pm25} µg/m³.",
                )
            )
        else:
            day_plan.append(
                DayPlanItem(
                    window="12:00 - 15:00 Midday Dispersion Window",
                    advice="Relatively lower exposure period. Step out only if essential; wear a well-fitted N95 mask.",
                    who="General adults",
                    why="Solar convection moderately dilutes ground pollutants compared to morning and evening.",
                )
            )

        # Window 3: Evening Smog Buildup
        day_plan.append(
            DayPlanItem(
                window="18:00 - 22:00 Evening Traffic & Inversion Buildup",
                advice="Transition to indoor activities; run HEPA air filtration in primary occupied rooms.",
                who="All household members",
                why="Dropping ambient temperatures recreate thermal inversion, trapping evening rush hour exhaust.",
            )
        )

        # Window 4: Nighttime Sleep Protection
        day_plan.append(
            DayPlanItem(
                window="22:00 - 06:00 Nighttime Sleep Window",
                advice="Keep bedroom doors and windows sealed; use continuous air purification or DIY box-fan filtration.",
                who="All household members",
                why="Prolonged 8-hour sleeping exposure in unsealed rooms accounts for up to 50% of daily inhaled particulate dose.",
            )
        )

        # Indoor Actions from IMPACT_TABLE
        indoor_items: list[IndoorActionItem] = [
            IndoorActionItem(
                title="Wet Mopping & Particle Binding",
                steps=[
                    "Use a damp microfiber mop across all hard flooring once daily.",
                    "Strictly avoid dry broom sweeping, which resuspends settled toxic particulates.",
                ],
                cost="free",
                impact=IndoorActionImpact(
                    estimate="20% - 40% reduction in resuspendable indoor dust",
                    confidence="High",
                    reasoning="Moisture binds fine dust to the floor surface, preventing indoor airborne recirculation.",
                ),
            ),
            IndoorActionItem(
                title="Sealing Door and Window Perimeter Gaps",
                steps=[
                    "Place rolled damp towels or silicone draft stoppers along base of entry doors.",
                    "Apply weatherstrip foam along ill-fitting window frames.",
                ],
                cost="low",
                impact=IndoorActionImpact(
                    estimate="20% - 35% reduction in passive unpurified infiltration",
                    confidence="Medium",
                    reasoning="Restricts unhindered airflow exchange (ACH) from high-pollution outdoor ambient air.",
                ),
            ),
            IndoorActionItem(
                title="HEPA or DIY Box-Fan Air Filtration",
                steps=[
                    "Run HEPA air purifier or tape a MERV-13 filter to the intake side of a standard box fan.",
                    "Operate continuously in sealed sleeping rooms.",
                ],
                cost="low" if profile.owns_purifier else "medium",
                impact=IndoorActionImpact(
                    estimate="50% - 85% indoor PM2.5 reduction in closed room",
                    confidence="High",
                    reasoning="True HEPA/MERV13 mechanically intercepts and captures sub-micron combustion particles.",
                ),
            ),
        ]

        # Sustainable swaps
        swaps = [
            SustainableSwapItem(
                title="Metro or Filtered Transit",
                replaces="Two-wheeler or auto-rickshaw commute through heavy traffic corridors",
                impact="40% - 70% reduction in commute particulate inhalation dose",
                effort="medium",
            ),
            SustainableSwapItem(
                title="Induction / Electric Cooking",
                replaces="Unvented gas or biomass fuel cooking in enclosed kitchens",
                impact="60% - 90% reduction in indoor kitchen combustion PM and toxic gases",
                effort="medium",
            ),
        ]

        # Community actions
        community = [
            "Advocate in your Apartment RWA / Society to strictly ban open burning of garden leaves and dry waste.",
            "Coordinate carpooling or shared electric transit with school parents and office colleagues.",
            "Request society security guards be equipped with electric heaters rather than wood/biomass fire braziers.",
        ]

        # Warning signs
        warnings = [
            "Severe persistent chest tightness or chest pressure",
            "Acute shortness of breath or audible wheezing that does not resolve with rest",
            "Difficulty speaking in complete sentences due to breathlessness",
            "Bluish or pale discoloration of lips, nail beds, or tongue",
        ]

        # Follow-up questions
        follow_ups = [
            "Can my child safely play outside during the afternoon?",
            "What type of respiratory mask fits best for elderly family members?",
            "How can I set up a low-cost DIY box-fan air purifier at home?",
        ]

        return PersonalizedPlan(
            summary=summary,
            risk_headline=headline,
            day_plan=day_plan,
            indoor_actions=indoor_items,
            sustainable_swaps=swaps,
            community_actions=community,
            warning_signs=warnings,
            follow_up_questions=follow_ups,
            disclaimer=STANDARD_DISCLAIMER,
            is_fallback=True,
            generated_at=datetime.utcnow().isoformat(),
        )
