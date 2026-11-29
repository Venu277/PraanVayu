"""Impact estimator and empirical inhaled dose calculator."""

import json

from backend.models.risk_impact import ActivityScenario, WhatIfResponse
from backend.models.static_data import ImpactAction, ImpactTableData
from main.config import settings

# EPA / Inhalation Dosimetry breathing rates in m³/hour for child, teen, adult, and elder
BREATHING_RATES: dict[str, dict[str, float]] = {
    "child": {"rest": 0.3, "light_walk": 0.6, "exercise": 1.2},
    "teen": {"rest": 0.4, "light_walk": 0.8, "exercise": 1.8},
    "adult": {"rest": 0.5, "light_walk": 1.0, "exercise": 2.2},
    "elder": {"rest": 0.45, "light_walk": 0.85, "exercise": 1.6},
}

# Fractional particulate penetration factor through masks
MASK_PENETRATION: dict[str, float] = {
    "none": 1.0,
    "cloth": 0.75,  # ~25% filtration efficiency
    "surgical": 0.60,  # ~40% efficiency due to side leakage
    "n95": 0.05,  # ~95% efficiency with perimeter seal
}


class ImpactEstimator:
    """Estimator for indoor mitigation interventions and physical inhaled dose calculations."""

    def __init__(self) -> None:
        """Initialize ImpactEstimator and load verified scientific impact table."""
        self.impact_data = self._load_impact_table()

    def _load_impact_table(self) -> ImpactTableData:
        """Load verified impact actions and empirical reductions from storage."""
        path = settings.DATA_DIR / "impact_table.json"
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return ImpactTableData(**data)

    def get_actions(self) -> list[ImpactAction]:
        """Retrieve complete list of available mitigation actions."""
        return self.impact_data.actions

    def get_action_by_id(self, action_id: str) -> ImpactAction | None:
        """Retrieve a specific intervention action by its identifier.

        Args:
            action_id: Unique intervention key (e.g. 'hepa_purifier', 'wet_mopping').

        Returns:
            ImpactAction or None: Found intervention model or None.
        """
        for act in self.impact_data.actions:
            if act.id == action_id:
                return act
        return None

    def calculate_inhaled_dose(self, scenario: ActivityScenario) -> float:
        """Calculate total inhaled particulate mass in micrograms (µg).

        Formula: dose = PM2.5 (µg/m³) × breathing_rate (m³/h) × hours × mask_penetration

        Args:
            scenario: Activity scenario containing exposure duration, PM2.5, mask, and age group.

        Returns:
            float: Total inhaled particulate mass in micrograms.
        """
        age_key = scenario.age_group.lower()
        if age_key not in BREATHING_RATES:
            age_key = "adult"

        activity_key = scenario.activity.lower()
        if activity_key not in BREATHING_RATES[age_key]:
            activity_key = "light_walk"

        rate = BREATHING_RATES[age_key][activity_key]
        mask_key = scenario.mask_type.lower()
        penetration = MASK_PENETRATION.get(mask_key, 1.0)

        dose = scenario.pm25 * rate * scenario.hours * penetration
        return round(dose, 2)

    def compare_scenarios(
        self, scenario_a: ActivityScenario, scenario_b: ActivityScenario
    ) -> WhatIfResponse:
        """Compare inhaled dose between two activity scenarios.

        Args:
            scenario_a: Baseline activity scenario (e.g., outdoor unmasked jog).
            scenario_b: Modified or mitigated activity scenario (e.g., indoor walk with N95).

        Returns:
            WhatIfResponse: Comparative ratio, reduction percentage, and clear interpretation.
        """
        dose_a = self.calculate_inhaled_dose(scenario_a)
        dose_b = self.calculate_inhaled_dose(scenario_b)

        if dose_b > 0:
            ratio = round(dose_a / dose_b, 2)
        else:
            ratio = 1.0 if dose_a == 0 else 999.0

        if dose_a > 0:
            reduction_pct = round(((dose_a - dose_b) / dose_a) * 100.0, 1)
        else:
            reduction_pct = 0.0

        if dose_a > dose_b:
            interpretation = (
                f"Switching from '{scenario_a.name}' to '{scenario_b.name}' reduces personal inhaled PM2.5 dose "
                f"by {reduction_pct}% (a {ratio}x lower lung deposition)."
            )
        elif dose_b > dose_a:
            higher_ratio = round(dose_b / max(dose_a, 0.01), 2)
            interpretation = (
                f"'{scenario_b.name}' results in {higher_ratio}x HIGHER inhaled PM2.5 dose than '{scenario_a.name}'. "
                f"Caution is advised."
            )
        else:
            interpretation = "Both scenarios produce virtually identical inhaled particulate doses."

        return WhatIfResponse(
            scenario_a_name=scenario_a.name,
            scenario_b_name=scenario_b.name,
            dose_a_ug=dose_a,
            dose_b_ug=dose_b,
            ratio=ratio,
            reduction_pct=reduction_pct,
            interpretation=interpretation,
            disclaimer=self.impact_data.disclaimer,
        )
