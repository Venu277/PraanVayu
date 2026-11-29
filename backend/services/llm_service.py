"""LLM Orchestrator using official google-genai SDK with structured output and grounding."""

import json
import logging
from datetime import datetime
from typing import Any

from google import genai
from google.genai import types

from backend.models.aqi import AqiResponse
from backend.models.plan import (
    ChatResponse,
    CommunityAdvisoryResponse,
    PersonalizedPlan,
    PersonalizedPlanGenaiSchema,
)
from backend.models.profile import ProfileCreate
from backend.models.risk_impact import RiskResponse
from backend.services.aqi_service import AqiService
from backend.services.impact_estimator import ImpactEstimator
from backend.services.risk_engine import RiskEngine
from backend.services.validator import STANDARD_DISCLAIMER, PlanValidator
from main.config import settings
from storage.chat_repo import ChatRepository
from storage.profile_repo import ProfileRepository

logger = logging.getLogger("praanvayu.llm")


class LlmService:
    def __init__(
        self,
        db_path: str | None = None,
        aqi_service: AqiService | None = None,
        risk_engine: RiskEngine | None = None,
        impact_estimator: ImpactEstimator | None = None,
        validator: PlanValidator | None = None,
    ):
        self.aqi_service = aqi_service or AqiService(db_path)
        self.risk_engine = risk_engine or RiskEngine()
        self.impact_estimator = impact_estimator or ImpactEstimator()
        self.validator = validator or PlanValidator()
        self.profile_repo = ProfileRepository(db_path)
        self.chat_repo = ChatRepository(db_path)

        self.api_key = settings.GEMINI_API_KEY
        self.model_name = settings.GEMINI_MODEL
        if not self.model_name or self.model_name == "gemini-2.5-flash":
            self.model_name = "gemini-2.5-flash-lite"
        self._init_client()

    def _init_client(self):
        if self.api_key and self.api_key.strip():
            try:
                self.client = genai.Client(
                    api_key=self.api_key.strip(), http_options={"timeout": 60000}
                )
            except Exception as e:
                logger.warning("Failed to initialize google-genai Client: %s", e)
                self.client = None
        else:
            self.client = None

    def _generate_with_fallback(self, contents: Any, config: Any) -> Any:
        """Attempt content generation with the primary model; fall back to alternatives if deprecated or unavailable."""
        candidates = [self.model_name]
        for fallback in [
            "gemini-2.5-flash-lite",
            "gemini-2.5-flash",
            "gemini-3.1-flash-lite",
            "gemini-3.5-flash",
        ]:
            if fallback not in candidates:
                candidates.append(fallback)

        last_error = None
        for model in candidates:
            try:
                logger.info("Calling Gemini with model=%s", model)
                response = self.client.models.generate_content(
                    model=model, contents=contents, config=config
                )
                self.model_name = model
                return response
            except Exception as e:
                last_error = e
                logger.warning("Gemini call with model %s failed: %s", model, e)
        raise last_error

    def _load_prompt_template(self, filename: str) -> str:
        path = settings.DATA_DIR / "prompts" / filename
        with open(path, encoding="utf-8") as f:
            return f.read()

    def build_context_block(
        self, profile: ProfileCreate, aqi_data: AqiResponse, risk_data: RiskResponse
    ) -> str:
        """Construct the grounded CONTEXT block with verified deterministic facts only."""
        clean_windows_text = (
            "\n".join(
                [
                    f"- {w.start_time} to {w.end_time} (Duration: {w.duration_hours}h, Avg PM2.5: {w.avg_pm25} µg/m³, Category: {w.category}) -> {w.advice}"
                    for w in aqi_data.clean_windows
                ]
            )
            if aqi_data.clean_windows
            else "No significant clean window identified in the next 24h."
        )

        members_text = (
            "\n".join(
                [
                    f"- {m.label}: Band={m.age_band.value if hasattr(m.age_band, 'value') else m.age_band}"
                    f"{' (Younger than 5 yrs)' if m.under_5 else ''}"
                    f"{f' [Nickname: {m.nickname}]' if m.nickname else ''}"
                    f", Conditions={[c.value if hasattr(c, 'value') else str(c) for c in m.conditions]}"
                    for m in profile.members
                ]
            )
            if profile.members
            else "General adult household without declared special vulnerabilities."
        )

        personal_risks_text = (
            "\n".join(
                [
                    f"- {m.label}: Risk Level={m.risk_level}, Vulnerability Tags={m.vulnerability_tags}, Rules={m.guardrail_summary}"
                    for m in risk_data.member_risks
                ]
            )
            if risk_data.member_risks
            else f"Overall household evaluated at {risk_data.overall_household_risk}."
        )

        impact_actions = self.impact_estimator.get_actions()
        impact_table_text = "\n".join(
            [
                f"- {a.title} (ID: {a.id}, Cost: {a.cost}, Effort: {a.effort}, Confidence: {a.confidence}): "
                f"Reduction Range={a.indicative_effect_range}. Mechanism: {a.mechanism}"
                for a in impact_actions
            ]
        )

        guardrails_tier = risk_data.guardrails
        guardrails_text = (
            f"Tier: {guardrails_tier.level}\n"
            f"- Outdoor Exercise Allowed: {guardrails_tier.outdoor_exercise_allowed}\n"
            f"- Ventilation Allowed: {guardrails_tier.ventilation_allowed}\n"
            f"- N95 Mask Required: {guardrails_tier.mask_required}\n"
            f"- Vulnerable Outdoors Allowed: {guardrails_tier.vulnerable_outdoor_allowed}\n"
            f"- Mandatory Precautions: {', '.join(guardrails_tier.mandatory_precautions)}\n"
            f"- Prohibited Actions: {', '.join(guardrails_tier.prohibited_actions)}"
        )

        context = f"""[LOCATION & AIR QUALITY]
City: {aqi_data.city or profile.city} (Lat: {aqi_data.lat}, Lon: {aqi_data.lon})
Current CPCB AQI: {aqi_data.aqi} ({aqi_data.category})
Dominant Pollutant: {aqi_data.dominant_pollutant}
Current Pollutants: PM2.5={aqi_data.pollutants.pm25} µg/m³, PM10={aqi_data.pollutants.pm10} µg/m³, NO2={aqi_data.pollutants.no2} µg/m³, SO2={aqi_data.pollutants.so2} µg/m³, CO={aqi_data.pollutants.co} mg/m³, O3={aqi_data.pollutants.o3} µg/m³
Weather: Temp={aqi_data.weather.temperature}°C, Humidity={aqi_data.weather.humidity}%, Wind Speed={aqi_data.weather.wind_speed} km/h
Inversion Condition: {aqi_data.weather.inversion_hint}

[CLEANEST UPCOMING WINDOWS (Next 24-48h)]
{clean_windows_text}

[HOUSEHOLD PROFILE & LIFESTYLE]
Home Type: {profile.home_type}
Cooking Fuel: {profile.cooking_fuel}
Commute Mode: {profile.commute_mode} ({profile.commute_km} km)
Work From Home: {profile.work_from_home}
Owns Air Purifier: {profile.owns_purifier}
Owns Masks: {profile.owns_masks}
Members:
{members_text}

[EVALUATED PERSONAL & HOUSEHOLD RISK]
Overall Household Risk Level: {risk_data.overall_household_risk}
Member Evaluations:
{personal_risks_text}

[HARD GUARDRAILS FOR CURRENT RISK TIER]
{guardrails_text}

[EVALUATED IMPACT ACTIONS TABLE]
{impact_table_text}
"""
        return context

    async def generate_personalized_plan(
        self,
        profile: ProfileCreate,
        lat: float | None = None,
        lon: float | None = None,
        city: str | None = None,
    ) -> PersonalizedPlan:
        """
        Generate a personalized, grounded daily plan via Gemini structured output.
        Enforces schema validation and guardrail compliance.
        Falls back seamlessly to the deterministic generator if LLM is unavailable or fails.
        """
        target_lat = lat if lat is not None else profile.lat
        target_lon = lon if lon is not None else profile.lon
        target_city = city or profile.city

        # 1. Retrieve deterministic facts
        aqi_data = await self.aqi_service.get_aqi_data(
            lat=target_lat, lon=target_lon, city=target_city
        )
        risk_data = self.risk_engine.evaluate_household_risk(
            base_category=aqi_data.category, profile=profile
        )
        impact_actions = self.impact_estimator.get_actions()

        # If no Gemini client is configured, return deterministic fallback directly
        if not self.client:
            logger.info("No Gemini API client configured. Generating deterministic fallback plan.")
            return self.validator.generate_deterministic_fallback(
                profile=profile,
                aqi_data=aqi_data,
                risk_data=risk_data,
                impact_actions=impact_actions,
            )

        # 2. Build prompts and context
        context_block = self.build_context_block(profile, aqi_data, risk_data)
        system_instruction = self._load_prompt_template("system_prompt.txt")
        plan_prompt_template = self._load_prompt_template("plan_prompt.txt")
        prompt = plan_prompt_template.replace("{context_block}", context_block)

        # 3. Attempt Gemini generation (with 1 retry on validation failure)
        max_attempts = 2
        for attempt in range(max_attempts):
            try:
                config = types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    response_schema=PersonalizedPlanGenaiSchema,
                    temperature=0.2,
                )
                response = self._generate_with_fallback(contents=prompt, config=config)

                response_text = response.text
                plan_dict = json.loads(response_text)
                plan = PersonalizedPlan(**plan_dict)
                plan.is_fallback = False
                plan.disclaimer = STANDARD_DISCLAIMER
                plan.generated_at = datetime.utcnow().isoformat()

                # Ensure at least 3 day plan windows for full diurnal coverage
                if len(plan.day_plan) < 3:
                    fb_plan = self.validator.generate_deterministic_fallback(
                        profile=profile,
                        aqi_data=aqi_data,
                        risk_data=risk_data,
                        impact_actions=impact_actions,
                    )
                    existing_text = " ".join([d.window for d in plan.day_plan]).lower()
                    for fb_slot in fb_plan.day_plan:
                        if len(plan.day_plan) >= 4:
                            break
                        if (
                            "night" in fb_slot.window.lower()
                            and "night" not in existing_text
                            or "morning" in fb_slot.window.lower()
                            and "morning" not in existing_text
                            or len(plan.day_plan) < 3
                        ):
                            plan.day_plan.append(fb_slot)

                # Guardrail validation check
                is_compliant, violations = self.validator.check_guardrail_compliance(
                    plan, risk_data.overall_household_risk
                )
                if not is_compliant:
                    logger.warning(
                        "Gemini plan guardrail violation on attempt %d: %s", attempt + 1, violations
                    )
                    prompt += f"\n\nCRITICAL FIX: Your previous plan violated safety guardrails ({', '.join(violations)}). Strictly obey HARD_GUARDRAILS."
                    continue

                return plan

            except Exception as e:
                logger.warning("Gemini call attempt %d failed: %s", attempt + 1, e)

        # If both attempts fail, return safe fallback
        logger.warning(
            "LLM generation failed after retries. Returning safe deterministic fallback plan."
        )
        return self.validator.generate_deterministic_fallback(
            profile=profile, aqi_data=aqi_data, risk_data=risk_data, impact_actions=impact_actions
        )

    async def answer_chat(self, profile_id: str, message: str) -> ChatResponse:
        """
        Handle grounded follow-up chat turns using household profile, current AQI, and recent turns.
        """
        profile = self.profile_repo.get(profile_id)
        if not profile:
            raise ValueError(f"Profile {profile_id} not found")

        # Record user message in DB
        self.chat_repo.add_message(profile_id, "user", message)

        # Retrieve facts and chat history
        aqi_data = await self.aqi_service.get_aqi_data(
            lat=profile.lat, lon=profile.lon, city=profile.city
        )
        risk_data = self.risk_engine.evaluate_household_risk(
            base_category=aqi_data.category, profile=profile
        )
        history = self.chat_repo.get_history(profile_id, limit=6)

        history_text = "\n".join(
            [f"{h['role'].capitalize()}: {h['message']}" for h in history[:-1]]
        )

        if not self.client:
            # Deterministic grounded responder
            reply = (
                f"Based on current {aqi_data.category} air quality in {profile.city} (CPCB AQI {aqi_data.aqi}) "
                f"and your household risk level ({risk_data.overall_household_risk}): "
                f"All outdoor exercise is restricted under current guardrails. For outdoor travel, wear a certified N95 mask. "
                f"Keep windows closed and run HEPA filtration indoors."
            )
            self.chat_repo.add_message(profile_id, "assistant", reply)
            return ChatResponse(profile_id=profile_id, reply=reply, disclaimer=STANDARD_DISCLAIMER)

        context_block = self.build_context_block(profile, aqi_data, risk_data)
        chat_template = self._load_prompt_template("chat_prompt.txt")
        system_instruction = self._load_prompt_template("system_prompt.txt")

        prompt = (
            chat_template.replace("{context_block}", context_block)
            .replace("{chat_history}", history_text if history_text else "No prior turns.")
            .replace("{user_message}", message)
        )

        try:
            config = types.GenerateContentConfig(
                system_instruction=system_instruction, temperature=0.3
            )
            response = self._generate_with_fallback(contents=prompt, config=config)
            reply = response.text.strip()
            # If model wrapped response in JSON (e.g. {"response": "..."}), extract clean text
            if reply.startswith("{") and reply.endswith("}"):
                try:
                    parsed = json.loads(reply)
                    if isinstance(parsed, dict):
                        for k in ["response", "reply", "answer", "message", "text"]:
                            if k in parsed and isinstance(parsed[k], str):
                                reply = parsed[k].strip()
                                break
                except Exception:
                    pass
        except Exception as e:
            logger.warning("Gemini chat call failed: %s. Using grounded fallback.", e)
            reply = (
                f"Current CPCB AQI in {profile.city} is {aqi_data.aqi} ({aqi_data.category}). "
                f"Under your household risk status ({risk_data.overall_household_risk}), please avoid unmasked outdoor exposure "
                f"and run indoor air filtration."
            )

        self.chat_repo.add_message(profile_id, "assistant", reply)
        return ChatResponse(profile_id=profile_id, reply=reply, disclaimer=STANDARD_DISCLAIMER)

    async def generate_community_advisory(
        self,
        lat: float,
        lon: float,
        city: str | None = None,
        audience: str = "Apartment Society & School RWA",
    ) -> CommunityAdvisoryResponse:
        """Generate a one-page actionable community advisory for apartment societies, schools, or RWAs."""
        aqi_data = await self.aqi_service.get_aqi_data(lat=lat, lon=lon, city=city)
        cat = aqi_data.category
        city_name = aqi_data.city or "Local Area"

        title = (
            f"Urgent Community Air Quality Advisory: {cat.upper()} Pollution Alert ({city_name})"
        )

        actions = [
            "Strictly prohibit open burning of garden leaves, horticultural waste, and trash in society premises.",
            "Equip security guards and facility staff on night duty with electric heaters and certified N95 masks.",
            "Shift school morning assemblies and children's sports classes indoors; suspend outdoor sports during inversion peaks.",
            "Promote society carpooling and shared school transport to minimize local tailpipe congestion.",
            "Ensure regular wet cleaning/washing of internal society paved roads instead of dry broom sweeping.",
        ]

        content = (
            f"Dear Residents, School Administrators, and Management Committee Members,\n\n"
            f"As of today, ambient air quality across {city_name} has reached a CPCB AQI of {aqi_data.aqi} ({cat}), "
            f"with PM2.5 levels at {aqi_data.pollutants.pm25} µg/m³. {aqi_data.weather.inversion_hint}\n\n"
            f"At this pollution level, vulnerable groups—including children under 5, seniors over 65, pregnant women, "
            f"and residents with asthma or cardiovascular conditions—face severe health risks. "
            f"We urge immediate community-wide implementation of the protective measures outlined below."
        )

        return CommunityAdvisoryResponse(
            city=city_name,
            aqi=aqi_data.aqi,
            category=cat,
            advisory_title=title,
            advisory_content=content,
            immediate_actions=actions,
            disclaimer=STANDARD_DISCLAIMER,
        )
