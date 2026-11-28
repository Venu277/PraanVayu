/**
 * PraanVayu Frontend Application Logic
 */
import { api } from "./api.js";

let state = {
  cities: [],
  selectedCity: null,
  activeProfileId: null,
  memberCounter: 0,
};

// DOM References
const citySelect = document.getElementById("city-select");
const aqiPreview = document.getElementById("aqi-preview");
const previewBadge = document.getElementById("preview-category-badge");
const previewPollutants = document.getElementById("preview-pollutants");
const previewInversion = document.getElementById("preview-inversion");
const membersContainer = document.getElementById("members-container");
const addMemberBtn = document.getElementById("add-member-btn");
const profileForm = document.getElementById("profile-form");
const getPlanBtn = document.getElementById("get-plan-btn");

const emptyState = document.getElementById("empty-state");
const planResults = document.getElementById("plan-results");
const staleBanner = document.getElementById("stale-banner");
const staleAge = document.getElementById("stale-age");
const planRiskBadge = document.getElementById("plan-risk-badge");
const planAqiTag = document.getElementById("plan-aqi-tag");
const planRiskHeadline = document.getElementById("plan-risk-headline");
const planSummary = document.getElementById("plan-summary");
const timelineContainer = document.getElementById("timeline-container");
const indoorActionsContainer = document.getElementById("indoor-actions-container");
const swapsContainer = document.getElementById("swaps-container");
const communityActionsList = document.getElementById("community-actions-list");
const warningSignsList = document.getElementById("warning-signs-list");
const planDisclaimer = document.getElementById("plan-disclaimer");

const errorBanner = document.getElementById("error-banner");
const errorMessage = document.getElementById("error-message");

const chatWindow = document.getElementById("chat-window");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const chatSendBtn = document.getElementById("chat-send-btn");

function showError(msg) {
  errorMessage.textContent = msg;
  errorBanner.classList.remove("hidden");
}

function clearError() {
  errorBanner.classList.add("hidden");
}

/**
 * Initialize cities and default UI state
 */
async function init() {
  try {
    state.cities = await api.fetchCities();
    citySelect.innerHTML = '<option value="">-- Choose a city --</option>';
    state.cities.forEach((c) => {
      const opt = document.createElement("option");
      opt.value = c.id;
      opt.textContent = `${c.name} (${c.state})`;
      citySelect.appendChild(opt);
    });

    // Default to Delhi if present
    const defaultCity = state.cities.find((c) => c.id === "delhi") || state.cities[0];
    if (defaultCity) {
      citySelect.value = defaultCity.id;
      handleCityChange(defaultCity.id);
    }

    // Add initial default household members (child + asthmatic senior)
    addMemberRow("Child", "under_5", []);
    addMemberRow("Grandmother", "over_65", ["asthma"]);

  } catch (err) {
    showError(`Failed to load cities: ${err.message}`);
  }
}

/**
 * Handle city selection change and fetch preview AQI
 */
async function handleCityChange(cityId) {
  clearError();
  const city = state.cities.find((c) => c.id === cityId);
  if (!city) {
    aqiPreview.classList.add("hidden");
    return;
  }
  state.selectedCity = city;

  try {
    const aqi = await api.fetchAqi(city.lat, city.lon, city.name);
    previewBadge.className = `aqi-badge aqi-${aqi.category.replace(/\s+/g, "-")}`;
    previewBadge.textContent = `CPCB AQI ${aqi.aqi} • ${aqi.category}`;
    previewPollutants.textContent = `PM2.5: ${aqi.pollutants.pm25} µg/m³ • PM10: ${aqi.pollutants.pm10} µg/m³`;
    previewInversion.textContent = aqi.weather.inversion_hint;
    aqiPreview.classList.remove("hidden");
  } catch (err) {
    console.warn("AQI preview load failed", err);
  }
}

/**
 * Add a dynamic member row
 */
function addMemberRow(defaultLabel = "", defaultAge = "18_to_64", defaultConditions = []) {
  state.memberCounter += 1;
  const rowId = `member-row-${state.memberCounter}`;

  const row = document.createElement("div");
  row.className = "member-row";
  row.id = rowId;

  row.innerHTML = `
    <div class="member-row-header">
      <input type="text" class="member-label" placeholder="e.g. Child, Grandmother" value="${defaultLabel}" style="width: 150px; font-weight: 600;" required>
      <select class="member-age" style="width: 120px;">
        <option value="under_5" ${defaultAge === "under_5" ? "selected" : ""}>Under 5 yrs</option>
        <option value="5_to_17" ${defaultAge === "5_to_17" ? "selected" : ""}>5 - 17 yrs</option>
        <option value="18_to_64" ${defaultAge === "18_to_64" ? "selected" : ""}>18 - 64 yrs</option>
        <option value="over_65" ${defaultAge === "over_65" ? "selected" : ""}>Over 65 yrs</option>
      </select>
      <button type="button" class="btn btn-danger remove-member-btn" title="Remove member">✕</button>
    </div>
    <div style="font-size: 0.75rem; color: var(--text-muted); margin-bottom: 0.2rem;">Health conditions / Vulnerabilities:</div>
    <div class="conditions-grid">
      <label class="checkbox-label">
        <input type="checkbox" class="cond-checkbox" value="asthma" ${defaultConditions.includes("asthma") ? "checked" : ""}> Asthma
      </label>
      <label class="checkbox-label">
        <input type="checkbox" class="cond-checkbox" value="copd" ${defaultConditions.includes("copd") ? "checked" : ""}> COPD
      </label>
      <label class="checkbox-label">
        <input type="checkbox" class="cond-checkbox" value="heart_condition" ${defaultConditions.includes("heart_condition") ? "checked" : ""}> Heart Condition
      </label>
      <label class="checkbox-label">
        <input type="checkbox" class="cond-checkbox" value="pregnancy" ${defaultConditions.includes("pregnancy") ? "checked" : ""}> Pregnancy
      </label>
      <label class="checkbox-label">
        <input type="checkbox" class="cond-checkbox" value="outdoor_worker" ${defaultConditions.includes("outdoor_worker") ? "checked" : ""}> Outdoor Worker
      </label>
    </div>
  `;

  row.querySelector(".remove-member-btn").addEventListener("click", () => {
    row.remove();
  });

  membersContainer.appendChild(row);
}

/**
 * Gather form inputs into ProfileCreate schema
 */
function gatherProfileData() {
  if (!state.selectedCity) throw new Error("Please select a city.");

  const memberRows = membersContainer.querySelectorAll(".member-row");
  const members = [];
  memberRows.forEach((r) => {
    const label = r.querySelector(".member-label").value.trim() || "Member";
    const age_band = r.querySelector(".member-age").value;
    const condCheckboxes = r.querySelectorAll(".cond-checkbox:checked");
    const conditions = Array.from(condCheckboxes).map((cb) => cb.value);
    members.push({ label, age_band, conditions });
  });

  return {
    city: state.selectedCity.name,
    lat: state.selectedCity.lat,
    lon: state.selectedCity.lon,
    members: members,
    home_type: document.getElementById("home-type").value,
    cooking_fuel: document.getElementById("cooking-fuel").value,
    commute_mode: document.getElementById("commute-mode").value,
    commute_km: parseFloat(document.getElementById("commute-km").value) || 0.0,
    work_from_home: document.getElementById("commute-mode").value === "wfh",
    owns_purifier: document.getElementById("owns-purifier").checked,
    owns_masks: document.getElementById("owns-masks").checked,
    language: "en",
  };
}

/**
 * Render personalized plan into DOM
 */
function renderPlan(plan, aqi) {
  // Stale badge
  if (aqi && aqi.is_stale) {
    staleAge.textContent = aqi.cache_age_minutes || "30";
    staleBanner.classList.remove("hidden");
  } else {
    staleBanner.classList.add("hidden");
  }

  // Summary & Headline
  const riskClass = (plan.risk_headline.includes("SEVERE") || plan.risk_headline.includes("Severe"))
    ? "aqi-Severe"
    : (plan.risk_headline.includes("VERY POOR") || plan.risk_headline.includes("Very Poor"))
    ? "aqi-Very-Poor"
    : "aqi-Poor";

  planRiskBadge.className = `aqi-badge ${riskClass}`;
  planRiskBadge.textContent = plan.risk_headline.split(":")[1]?.trim() || "Protection Active";
  planAqiTag.textContent = aqi ? `CPCB AQI ${aqi.aqi} • ${aqi.category}` : "Air Quality Analysis";
  planRiskHeadline.textContent = plan.risk_headline;
  planSummary.textContent = plan.summary;

  // Day Plan Timeline
  timelineContainer.innerHTML = "";
  plan.day_plan.forEach((item) => {
    const tItem = document.createElement("div");
    tItem.className = "timeline-item";
    tItem.innerHTML = `
      <div class="timeline-time">${item.window}</div>
      <div class="timeline-target">${item.who}</div>
      <div style="font-size: 0.9rem; font-weight: 600; color: #1e293b; margin: 0.2rem 0;">${item.advice}</div>
      <div style="font-size: 0.8rem; color: var(--text-muted);">${item.why}</div>
    `;
    timelineContainer.appendChild(tItem);
  });

  // Indoor Actions
  indoorActionsContainer.innerHTML = "";
  plan.indoor_actions.forEach((act) => {
    const aCard = document.createElement("div");
    aCard.className = "action-card";
    const stepsList = act.steps.map((s) => `<li>${s}</li>`).join("");
    aCard.innerHTML = `
      <div class="action-header">
        <strong style="font-size: 0.95rem; color: #0f172a;">${act.title}</strong>
        <span class="badge-tag">Cost: ${act.cost.toUpperCase()}</span>
      </div>
      <ul style="padding-left: 1.25rem; font-size: 0.85rem; color: #334155; margin: 0.35rem 0;">
        ${stepsList}
      </ul>
      <div class="impact-box">
        <strong>Expected Impact:</strong> ${act.impact.estimate} (${act.impact.confidence} Confidence)<br>
        <span style="color: var(--text-muted);">${act.impact.reasoning}</span>
      </div>
    `;
    indoorActionsContainer.appendChild(aCard);
  });

  // Sustainable Swaps
  swapsContainer.innerHTML = "";
  plan.sustainable_swaps.forEach((swap) => {
    const sCard = document.createElement("div");
    sCard.className = "action-card";
    sCard.innerHTML = `
      <div class="action-header">
        <strong style="font-size: 0.95rem; color: #0f172a;">🔄 ${swap.title}</strong>
        <span class="badge-tag">Effort: ${swap.effort.toUpperCase()}</span>
      </div>
      <div style="font-size: 0.85rem; color: #475569; margin: 0.25rem 0;">
        <strong>Replaces:</strong> ${swap.replaces}
      </div>
      <div style="font-size: 0.85rem; color: #047857; font-weight: 600;">
        Impact: ${swap.impact}
      </div>
    `;
    swapsContainer.appendChild(sCard);
  });

  // Community Actions
  communityActionsList.innerHTML = "";
  plan.community_actions.forEach((ca) => {
    const li = document.createElement("li");
    li.textContent = ca;
    communityActionsList.appendChild(li);
  });

  // Warning signs
  warningSignsList.innerHTML = "";
  plan.warning_signs.forEach((ws) => {
    const li = document.createElement("li");
    li.textContent = ws;
    warningSignsList.appendChild(li);
  });

  // Disclaimer
  planDisclaimer.textContent = plan.disclaimer;

  // Toggle Visibility
  emptyState.classList.add("hidden");
  planResults.classList.remove("hidden");
}

/**
 * Handle Profile Form Submission
 */
profileForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  clearError();

  getPlanBtn.disabled = true;
  getPlanBtn.innerHTML = '<span class="spinner"></span> Generating Plan...';

  try {
    const profilePayload = gatherProfileData();
    const profileRes = await api.saveProfile(profilePayload, state.activeProfileId);
    state.activeProfileId = profileRes.id;

    // Fetch AQI for fresh header display
    const aqiRes = await api.fetchAqi(profileRes.lat, profileRes.lon, profileRes.city);

    // Call personalized plan generation
    const planRes = await api.generatePlan(profileRes.id);

    renderPlan(planRes, aqiRes);

    // Enable chat interactions
    chatInput.disabled = false;
    chatSendBtn.disabled = false;

    // Suggest first follow-up question in chat placeholder
    if (planRes.follow_up_questions && planRes.follow_up_questions.length > 0) {
      chatInput.placeholder = `e.g. ${planRes.follow_up_questions[0]}`;
    }

  } catch (err) {
    showError(err.message || "Failed to generate plan");
  } finally {
    getPlanBtn.disabled = false;
    getPlanBtn.textContent = "Get My Personalized Plan";
  }
});

/**
 * Handle Grounded Chat Follow-up
 */
chatForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = chatInput.value.trim();
  if (!text || !state.activeProfileId) return;

  // Append user message
  appendChatBubble("user", text);
  chatInput.value = "";
  chatInput.disabled = true;
  chatSendBtn.disabled = true;

  try {
    const response = await api.sendChatMessage(state.activeProfileId, text);
    appendChatBubble("bot", response.reply);
  } catch (err) {
    appendChatBubble("bot", `Sorry, I encountered an issue: ${err.message}`);
  } finally {
    chatInput.disabled = false;
    chatSendBtn.disabled = false;
    chatInput.focus();
  }
});

function appendChatBubble(role, text) {
  const bubble = document.createElement("div");
  bubble.className = `chat-bubble chat-${role}`;
  bubble.textContent = text;
  chatWindow.appendChild(bubble);
  chatWindow.scrollTop = chatWindow.scrollHeight;
}

// Event Listeners
citySelect.addEventListener("change", (e) => handleCityChange(e.target.value));
addMemberBtn.addEventListener("click", () => addMemberRow());

// Initialize application on page load
init();
