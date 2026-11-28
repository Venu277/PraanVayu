/**
 * PraanVayu Dashboard Controller
 * Wires city selection, live AQI readout, lifestyle options, and plan generation
 */

import { fetchCities, fetchAqi, saveProfile, generatePlan } from './api.js';
import { initMembers, getHouseholdMembersPayload, validateHousehold } from './members.js';

// Application state
export const dashboardState = {
  cities: [],
  selectedCity: null,
  currentAqi: null,
  currentProfile: null,
  currentPlan: null,
  lifestyle: {
    home_type: 'apartment',
    cooking_fuel: 'lpg',
    commute_mode: 'metro',
    commute_km: 5.0,
    work_from_home: false,
    owns_purifier: false,
    owns_masks: true,
    language: 'en'
  }
};

document.addEventListener('DOMContentLoaded', async () => {
  await loadCities();
  await initMembers();
  initLifestyleControls();
  initGenerateButton();
});

/**
 * 1. Load cities and setup selection
 */
async function loadCities() {
  const select = document.getElementById('city-select');
  if (!select) return;

  try {
    const cities = await fetchCities();
    dashboardState.cities = cities;
    select.innerHTML = '<option value="" disabled selected>Choose an Indian city...</option>';

    cities.forEach(city => {
      const opt = document.createElement('option');
      opt.value = city.name;
      opt.textContent = `${city.name} (${city.state})`;
      select.appendChild(opt);
    });

    select.addEventListener('change', async (e) => {
      const cityName = e.target.value;
      const city = cities.find(c => c.name === cityName);
      if (city) {
        await selectCity(city);
      }
    });

    // Default select Delhi NCR if present
    const defaultCity = cities.find(c => c.name.toLowerCase().includes('delhi')) || cities[0];
    if (defaultCity) {
      select.value = defaultCity.name;
      await selectCity(defaultCity);
    }
  } catch (err) {
    console.error("Failed to load cities:", err);
    select.innerHTML = '<option value="" disabled selected>Error loading cities</option>';
  }
}

/**
 * 2. Handle City Selection and Fetch Live AQI
 */
async function selectCity(city) {
  dashboardState.selectedCity = city;
  const readout = document.getElementById('city-aqi-readout');
  const chipCity = document.getElementById('dash-chip-city');
  const chipAqi = document.getElementById('dash-chip-aqi');

  if (chipCity) chipCity.textContent = city.name;
  if (readout) readout.style.display = 'block';

  try {
    const aqiData = await fetchAqi(city.lat, city.lon, city.name);
    dashboardState.currentAqi = aqiData;

    // Update Top Chip
    if (chipAqi) {
      chipAqi.textContent = aqiData.aqi;
      chipAqi.className = `badge ${getCategoryBadgeClass(aqiData.category)}`;
    }

    // Update Readout Box
    document.getElementById('readout-city-name').textContent = city.name;
    document.getElementById('readout-aqi-value').textContent = aqiData.aqi;

    const badge = document.getElementById('readout-aqi-badge');
    badge.textContent = aqiData.category;
    badge.className = `badge ${getCategoryBadgeClass(aqiData.category)}`;

    const staleBadge = document.getElementById('readout-stale-badge');
    if (staleBadge) {
      staleBadge.style.display = aqiData.is_stale ? 'inline-flex' : 'none';
      if (aqiData.is_stale && aqiData.stale_age_minutes) {
        staleBadge.textContent = `Cached (${aqiData.stale_age_minutes}m ago)`;
      }
    }

    const pollutantsEl = document.getElementById('readout-pollutants');
    if (pollutantsEl && aqiData.pollutants) {
      const pm25Val = aqiData.pollutants.pm25 !== undefined ? aqiData.pollutants.pm25 : aqiData.pollutants.pm2_5;
      const pm25 = pm25Val !== undefined ? Math.round(pm25Val) : '--';
      const pm10 = aqiData.pollutants.pm10 !== undefined ? Math.round(aqiData.pollutants.pm10) : '--';
      const dom = aqiData.dominant_pollutant || 'PM2.5';
      pollutantsEl.textContent = `PM2.5: ${pm25} µg/m³ • PM10: ${pm10} µg/m³ • Dominant: ${dom}`;
    }

    // Cleanest window hint from clean_windows
    const cleanWinEl = document.getElementById('readout-clean-window-text');
    if (cleanWinEl) {
      const windows = aqiData.clean_windows || aqiData.cleanest_windows || [];
      if (windows.length > 0) {
        const win = windows[0];
        const startFormatted = formatWindowTime(win.start_time || win.start);
        const endFormatted = formatWindowTime(win.end_time || win.end);
        cleanWinEl.textContent = `Cleanest window: ${startFormatted} to ${endFormatted} (Est. AQI ${win.avg_aqi || '--'}) • Safe brief ventilation`;
      } else {
        cleanWinEl.textContent = `Thermal inversion expected overnight. Minimum outdoor exposure recommended.`;
      }
    }
  } catch (err) {
    console.warn("Failed to fetch AQI for selected city:", err);
    if (chipAqi) chipAqi.textContent = '--';
  }
}

/**
 * 3. Initialize Lifestyle Segmented Controls & Toggles
 */
function initLifestyleControls() {
  // Home Structure
  setupSegmentedGroup('lifestyle-home-type', (val) => {
    dashboardState.lifestyle.home_type = val;
  });

  // Cooking Fuel
  setupSegmentedGroup('lifestyle-cooking-fuel', (val) => {
    dashboardState.lifestyle.cooking_fuel = val;
  });

  // Commute Mode
  setupSegmentedGroup('lifestyle-commute-mode', (val) => {
    dashboardState.lifestyle.commute_mode = val;
  });

  // Commute Km
  const kmInput = document.getElementById('commute-km');
  if (kmInput) {
    kmInput.addEventListener('change', (e) => {
      dashboardState.lifestyle.commute_km = parseFloat(e.target.value) || 0;
    });
  }

  // Toggles
  const purifierToggle = document.getElementById('owns-purifier-toggle');
  if (purifierToggle) {
    purifierToggle.addEventListener('change', (e) => {
      dashboardState.lifestyle.owns_purifier = e.target.checked;
    });
  }

  const masksToggle = document.getElementById('owns-masks-toggle');
  if (masksToggle) {
    masksToggle.addEventListener('change', (e) => {
      dashboardState.lifestyle.owns_masks = e.target.checked;
    });
  }

  const wfhToggle = document.getElementById('wfh-toggle');
  if (wfhToggle) {
    wfhToggle.addEventListener('change', (e) => {
      dashboardState.lifestyle.work_from_home = e.target.checked;
    });
  }

  // Language
  const langSelect = document.getElementById('plan-language');
  if (langSelect) {
    langSelect.addEventListener('change', (e) => {
      dashboardState.lifestyle.language = e.target.value;
    });
  }
}

function setupSegmentedGroup(containerId, onSelect) {
  const container = document.getElementById(containerId);
  if (!container) return;

  const items = container.querySelectorAll('.segmented-item');
  items.forEach(item => {
    item.addEventListener('click', () => {
      items.forEach(el => el.classList.remove('active', 'accent'));
      item.classList.add('active', 'accent');
      const val = item.getAttribute('data-value');
      if (val) onSelect(val);
    });
  });
}

/**
 * 4. Wire Plan Generation Button with Staged Progress Loader
 */
function initGenerateButton() {
  const btn = document.getElementById('btn-generate-plan');
  if (!btn) return;

  btn.addEventListener('click', async () => {
    const valid = validateHousehold();
    if (!valid.isValid) {
      alert(valid.message);
      return;
    }

    if (!dashboardState.selectedCity) {
      alert("Please select a city location first.");
      return;
    }

    await executePlanGeneration();
  });
}

/**
 * Execute Plan Generation Workflow
 */
export async function executePlanGeneration() {
  const btn = document.getElementById('btn-generate-plan');
  const loading = document.getElementById('plan-loading-state');
  const progressFill = document.getElementById('plan-progress-fill');
  const loadingText = document.getElementById('plan-loading-text');

  btn.disabled = true;
  loading.style.display = 'block';

  try {
    // Stage 1: Profile & Live Air Data
    loadingText.textContent = "Reading live air data and CPCB sub-indices...";
    progressFill.style.width = "30%";

    const membersPayload = getHouseholdMembersPayload();
    const profilePayload = {
      city: dashboardState.selectedCity.name,
      lat: dashboardState.selectedCity.lat,
      lon: dashboardState.selectedCity.lon,
      members: membersPayload,
      home_type: dashboardState.lifestyle.home_type,
      cooking_fuel: dashboardState.lifestyle.cooking_fuel,
      commute_mode: dashboardState.lifestyle.commute_mode,
      commute_km: dashboardState.lifestyle.commute_km,
      work_from_home: dashboardState.lifestyle.work_from_home,
      owns_purifier: dashboardState.lifestyle.owns_purifier,
      owns_masks: dashboardState.lifestyle.owns_masks,
      language: dashboardState.lifestyle.language
    };

    // Stage 2: Save Profile
    await sleep(400);
    loadingText.textContent = "Checking your household vulnerability matrix...";
    progressFill.style.width = "60%";

    const savedProfile = await saveProfile(profilePayload);
    dashboardState.currentProfile = savedProfile;

    // Stage 3: Generate Grounded Plan
    await sleep(400);
    loadingText.textContent = "Writing your personalized protection plan...";
    progressFill.style.width = "85%";

    const planData = await generatePlan({
      profile: savedProfile,
      aqi_data: dashboardState.currentAqi
    });
    dashboardState.currentPlan = planData;

    progressFill.style.width = "100%";
    loadingText.textContent = "Plan generated successfully!";

    await sleep(300);
    loading.style.display = 'none';
    btn.disabled = false;

    // Trigger results rendering event (implemented in Step 5)
    window.dispatchEvent(new CustomEvent('praanvayu:plan_generated', {
      detail: { plan: planData, profile: savedProfile, aqi: dashboardState.currentAqi }
    }));

  } catch (err) {
    console.error("Plan generation error:", err);
    loading.style.display = 'none';
    btn.disabled = false;
    alert(`Could not generate plan: ${err.message || 'Unknown error'}`);
  }
}

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

function formatWindowTime(timeStr) {
  if (!timeStr) return '--:--';
  if (timeStr.includes('T')) {
    const parts = timeStr.split('T');
    return parts[1]?.substring(0, 5) || timeStr;
  }
  return timeStr;
}

function getCategoryBadgeClass(category) {
  const norm = (category || '').toLowerCase();
  if (norm.includes('good')) return 'badge-aqi-good';
  if (norm.includes('satisfactory')) return 'badge-aqi-satisfactory';
  if (norm.includes('moderate')) return 'badge-aqi-moderate';
  if (norm.includes('poor') && !norm.includes('very')) return 'badge-aqi-poor';
  if (norm.includes('very poor')) return 'badge-aqi-very-poor';
  if (norm.includes('severe')) return 'badge-aqi-severe';
  return 'badge-subtle';
}
