/**
 * PraanVayu Frontend Application Logic
 * Single Source of Truth for Age Bands and Dynamic Member Rules.
 */
import { api } from "./api.js";

let state = {
  cities: [],
  selectedCity: null,
  activeProfileId: null,
  memberCounter: 0,
  memberRules: {
    age_bands: [
      { id: "child", label: "Child (0-12 yrs)", allowed_conditions: ["asthma", "heart_condition"] },
      { id: "teen",  label: "Teen (13-18 yrs)", allowed_conditions: ["asthma", "heart_condition"] },
      { id: "adult", label: "Adult (19-64 yrs)", allowed_conditions: ["asthma", "copd", "heart_condition", "pregnancy", "outdoor_worker"] },
      { id: "elder", label: "Elder (65+ yrs)", allowed_conditions: ["asthma", "copd", "heart_condition", "outdoor_worker"] }
    ],
    conditions: {
      asthma: "Asthma",
      copd: "COPD",
      heart_condition: "Heart condition",
      pregnancy: "Pregnancy",
      outdoor_worker: "Outdoor worker / long outdoor commute"
    }
  }
};

// DOM References
const citySelect = document.getElementById("city-select");
const aqiPreview = document.getElementById("aqi-preview");
const previewBadge = document.getElementById("preview-category-badge");
const previewPollutants = document.getElementById("preview-pollutants");
const previewInversion = document.getElementById("preview-inversion");
const membersContainer = document.getElementById("members-container");
const memberValidationMsg = document.getElementById("member-validation-msg");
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
 * Initialize cities, member rules, and default UI state
 */
async function init() {
  try {
    // 1. Fetch canonical member rules from backend single source of truth
    try {
      state.memberRules = await api.fetchMemberRules();
    } catch (ruleErr) {
      console.warn("Using fallback member rules:", ruleErr);
    }

    // 2. Fetch cities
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

    // 3. Add initial default household members
    addMemberRow("adult", ["pregnancy"], false, "Mom");
    addMemberRow("child", ["asthma"], true, "Kid");
    addMemberRow("elder", ["copd"], false, "Dadi");

    updateMemberLabels();
    validateHousehold();

  } catch (err) {
    showError(`Initialization error: ${err.message}`);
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
 * Render dynamic conditions checkboxes allowed strictly for given band
 */
function renderConditionsHtml(bandId, selectedConditions = [], under5 = false) {
  const bandRule = state.memberRules.age_bands.find((b) => b.id === bandId);
  const allowed = bandRule ? bandRule.allowed_conditions : [];

  let html = "";

  // For child members only: add optional under_5 checkbox
  if (bandId === "child") {
    html += `
      <div class="under5-box">
        <label class="checkbox-label" style="font-weight: 600;">
          <input type="checkbox" class="under5-checkbox" ${under5 ? "checked" : ""}>
          🍼 Younger than 5 years (+1 risk vulnerability)
        </label>
      </div>
    `;
  }

  html += `<div class="conditions-grid">`;
  allowed.forEach((condId) => {
    const label = state.memberRules.conditions[condId] || condId;
    const isChecked = selectedConditions.includes(condId);
    html += `
      <label class="checkbox-label">
        <input type="checkbox" class="cond-checkbox" value="${condId}" ${isChecked ? "checked" : ""}>
        ${label}
      </label>
    `;
  });
  html += `</div>`;

  return html;
}

/**
 * Add a dynamic member row defaulting to Adult
 */
function addMemberRow(defaultBand = "adult", defaultConditions = [], defaultUnder5 = false, defaultNickname = "") {
  const currentCount = membersContainer.querySelectorAll(".member-row").length;
  if (currentCount >= 12) {
    showError("Maximum 12 household members permitted.");
    return;
  }

  state.memberCounter += 1;
  const rowId = `member-row-${state.memberCounter}`;

  const row = document.createElement("div");
  row.className = "member-row";
  row.id = rowId;

  // Build age band options from member rules
  const bandOptions = state.memberRules.age_bands.map((b) =>
    `<option value="${b.id}" ${b.id === defaultBand ? "selected" : ""}>${b.label}</option>`
  ).join("");

  row.innerHTML = `
    <div class="member-row-header">
      <span class="member-display-label">Member</span>
      <select class="member-age" style="flex: 1;" required>
        ${bandOptions}
      </select>
      <input type="text" class="member-nickname" placeholder="Nickname (optional)" maxlength="20" value="${defaultNickname}" style="width: 140px; font-size: 0.85rem;">
      <button type="button" class="btn btn-danger remove-member-btn" title="Remove member">✕</button>
    </div>
    <div class="conditions-container">
      ${renderConditionsHtml(defaultBand, defaultConditions, defaultUnder5)}
    </div>
  `;

  // Dynamic band change handler: immediately uncheck and strip disallowed conditions
  const ageSelect = row.querySelector(".member-age");
  const conditionsBox = row.querySelector(".conditions-container");
  const nicknameInput = row.querySelector(".member-nickname");

  ageSelect.addEventListener("change", (e) => {
    const newBand = e.target.value;
    // Current checked conditions
    const checked = Array.from(conditionsBox.querySelectorAll(".cond-checkbox:checked")).map((cb) => cb.value);
    const bandRule = state.memberRules.age_bands.find((b) => b.id === newBand);
    const allowed = bandRule ? bandRule.allowed_conditions : [];
    // Only retain conditions valid in the new band
    const validFiltered = checked.filter((c) => allowed.includes(c));

    // Clear under_5 if not child
    const keepUnder5 = newBand === "child" && Boolean(conditionsBox.querySelector(".under5-checkbox:checked"));

    // Re-render conditions UI strictly for the new band
    conditionsBox.innerHTML = renderConditionsHtml(newBand, validFiltered, keepUnder5);

    updateMemberLabels();
    validateHousehold();
  });

  nicknameInput.addEventListener("input", () => {
    updateMemberLabels();
    validateHousehold();
  });

  // Remove button handler
  row.querySelector(".remove-member-btn").addEventListener("click", () => {
    const remaining = membersContainer.querySelectorAll(".member-row").length;
    if (remaining <= 1) {
      showError("At least one household member is required.");
      return;
    }
    row.remove();
    updateMemberLabels();
    validateHousehold();
  });

  membersContainer.appendChild(row);
  updateMemberLabels();
  validateHousehold();
}

/**
 * Auto-number member display labels per age band (e.g. Adult 1, Child 1)
 */
function updateMemberLabels() {
  const rows = membersContainer.querySelectorAll(".member-row");
  const counts = { child: 0, teen: 0, adult: 0, elder: 0 };

  rows.forEach((r) => {
    const band = r.querySelector(".member-age").value;
    counts[band] = (counts[band] || 0) + 1;
    const bandTitle = band.charAt(0).toUpperCase() + band.slice(1);
    const displayLabel = `${bandTitle} ${counts[band]}`;
    const labelSpan = r.querySelector(".member-display-label");
    if (labelSpan) {
      labelSpan.textContent = displayLabel;
    }

    // Disable remove button if only 1 member remains
    const removeBtn = r.querySelector(".remove-member-btn");
    if (removeBtn) {
      removeBtn.disabled = rows.length <= 1;
    }
  });
}

/**
 * Validate household composition and toggle Get Plan button
 */
function validateHousehold() {
  const rows = membersContainer.querySelectorAll(".member-row");
  let error = null;

  if (rows.length === 0) {
    error = "At least one household member is required.";
  } else if (rows.length > 12) {
    error = "Maximum 12 household members permitted.";
  }

  // Validate nickname lengths and band rules
  rows.forEach((r) => {
    const nick = r.querySelector(".member-nickname")?.value || "";
    if (nick.length > 20) {
      error = "Member nickname must not exceed 20 characters.";
    }
  });

  if (error) {
    memberValidationMsg.textContent = error;
    memberValidationMsg.classList.remove("hidden");
    getPlanBtn.disabled = true;
    return false;
  } else {
    memberValidationMsg.textContent = "";
    memberValidationMsg.classList.add("hidden");
    getPlanBtn.disabled = false;
    return true;
  }
}

/**
 * Gather form inputs into ProfileCreate schema
 */
function gatherProfileData() {
  if (!state.selectedCity) throw new Error("Please select a city.");
  if (!validateHousehold()) throw new Error("Please resolve member validation errors.");

  const memberRows = membersContainer.querySelectorAll(".member-row");
  const members = [];
  memberRows.forEach((r) => {
    const age_band = r.querySelector(".member-age").value;
    const condCheckboxes = r.querySelectorAll(".cond-checkbox:checked");
    const conditions = Array.from(condCheckboxes).map((cb) => cb.value);
    const under5Cb = r.querySelector(".under5-checkbox");
    const under_5 = age_band === "child" ? Boolean(under5Cb && under5Cb.checked) : false;
    const nickname = r.querySelector(".member-nickname").value.trim() || null;
    const label = r.querySelector(".member-display-label").textContent;

    members.push({
      label,
      age_band,
      conditions,
      under_5,
      nickname
    });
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
addMemberBtn.addEventListener("click", () => addMemberRow("adult"));

// Initialize application on page load
init();
