/**
 * PraanVayu Dashboard Controller
 * Wires city selection, live AQI readout, lifestyle options, and plan generation
 */

import { fetchCities, fetchAqi, saveProfile, generatePlan, calculateRisk, calculateWhatIf, generateCommunityAdvisory } from './api.js';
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

    // Render results below panel and smooth-scroll
    await renderPlanResults(planData, savedProfile, dashboardState.currentAqi);

  } catch (err) {
    console.error("Plan generation error:", err);
    loading.style.display = 'none';
    btn.disabled = false;
    alert(`Could not generate plan: ${err.message || 'Unknown error'}`);
  }
}

/**
 * 5. Render Plan Results Bento Grid
 */
async function renderPlanResults(plan, profile, aqi) {
  const container = document.getElementById('plan-results-section');
  if (!container) return;

  // Fetch deterministic risk details for member breakdown
  let riskData = null;
  try {
    riskData = await calculateRisk({
      profile: profile,
      aqi_category: aqi ? aqi.category : 'Moderate'
    });
  } catch (err) {
    console.warn("Could not fetch deterministic risk breakdown:", err);
  }

  // Pollutants values
  const rawPm25 = aqi?.pollutants?.pm25 !== undefined ? aqi.pollutants.pm25 : aqi?.pollutants?.pm2_5;
  const pm25Val = rawPm25 !== undefined ? Math.round(rawPm25) : 180;
  const pm10Val = aqi?.pollutants?.pm10 ? Math.round(aqi.pollutants.pm10) : '--';
  const dominantPollutant = aqi?.dominant_pollutant || 'PM2.5';
  const aqiNum = aqi?.aqi || 280;
  const aqiCat = aqi?.category || 'Poor';

  // Best clean window
  let cleanWindowStr = "No clear window detected. Seal windows during nocturnal peak.";
  if (aqi?.clean_windows && aqi.clean_windows.length > 0) {
    const w = aqi.clean_windows[0];
    cleanWindowStr = `${formatWindowTime(w.start_time)} to ${formatWindowTime(w.end_time)} (Est. AQI ${w.avg_aqi})`;
  }

  container.style.display = 'block';

  container.innerHTML = `
    <div class="results-header-box">
      <div class="badge badge-amber" style="margin-bottom: 12px;">
        <span data-icon="sparkles"></span>
        Personalized Protection Plan Generated
      </div>
      <h2 class="h2 two-tone-title">${escapeHtml(plan.risk_headline)}</h2>
      <p class="text-lg" style="max-width: 720px; margin: 12px auto 0;">${escapeHtml(plan.summary)}</p>
      ${plan.is_fallback ? `
        <div class="badge badge-subtle" style="margin-top: 10px;">
          Deterministic Safety Plan (Offline Engine Verified)
        </div>
      ` : ''}
    </div>

    <div class="results-bento-grid">
      
      <!-- Card 1: Live AQI Hero Card (Col 4) -->
      <div class="card card-raised col-4 card-interactive card-amber-glow">
        <div style="display: flex; align-items: center; justify-content: space-between;">
          <div class="eyebrow">${escapeHtml(profile.city)} Live</div>
          <span class="badge ${getCategoryBadgeClass(aqiCat)}">${escapeHtml(aqiCat)}</span>
        </div>
        <div style="margin-top: 16px;">
          <div style="font-size: 52px; font-weight: 700; line-height: 1; letter-spacing: -0.04em; color: var(--text-primary);">
            ${aqiNum}
          </div>
          <div style="font-size: 11px; text-transform: uppercase; color: var(--text-muted); letter-spacing: 0.06em; margin-top: 4px;">
            Indian CPCB National AQI
          </div>
        </div>
        <div style="border-top: 1px solid var(--border-subtle); margin-top: 18px; padding-top: 14px; display: flex; flex-direction: column; gap: 8px;">
          <div style="font-size: 13px; color: var(--text-secondary);">
            <strong>PM2.5:</strong> ${pm25Val} µg/m³ • <strong>PM10:</strong> ${pm10Val} µg/m³
          </div>
          <div style="font-size: 12px; color: var(--accent-amber); display: flex; align-items: center; gap: 6px;">
            <span data-icon="clock"></span>
            <span>${cleanWindowStr}</span>
          </div>
        </div>
      </div>

      <!-- Card 2: Household & Member Risk Matrix (Col 8) -->
      <div class="card card-raised col-8 card-interactive">
        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; flex-wrap: wrap; gap: 8px;">
          <div class="eyebrow">Vulnerability Assessment</div>
          <span class="badge ${getCategoryBadgeClass(riskData?.overall_household_risk || aqiCat)}">
            Overall Risk: ${escapeHtml(riskData?.overall_household_risk || aqiCat)}
          </span>
        </div>
        <h3 class="h4" style="margin-bottom: 14px;">Member-by-Member Safety Status</h3>
        
        <div style="max-height: 220px; overflow-y: auto;">
          ${(riskData?.member_risks || []).map(m => `
            <div class="member-risk-item">
              <div>
                <span style="font-weight: 600; color: var(--text-primary);">${escapeHtml(m.label)}</span>
                <span class="text-xs text-muted" style="margin-left: 6px;">(${m.age_band})</span>
                <div style="margin-top: 4px; display: flex; gap: 4px; flex-wrap: wrap;">
                  ${m.vulnerability_tags.map(t => `<span class="badge badge-subtle" style="font-size: 10px; padding: 2px 6px;">${escapeHtml(t)}</span>`).join('')}
                </div>
              </div>
              <div>
                <span class="badge ${getCategoryBadgeClass(m.risk_level)}">${escapeHtml(m.risk_level)}</span>
              </div>
            </div>
          `).join('')}
        </div>
      </div>

      <!-- Card 3: Day Plan Timeline (Col 12) -->
      <div class="card col-12 card-interactive">
        <div class="eyebrow">Diurnal Schedule</div>
        <h3 class="h4" style="margin-top: 6px; margin-bottom: 20px;">Hour-by-Hour Protection Timeline</h3>
        
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 20px;">
          ${plan.day_plan.map(item => `
            <div class="timeline-card">
              <div class="timeline-window-badge">${escapeHtml(item.window)}</div>
              <div style="font-size: 15px; font-weight: 600; color: var(--text-primary); margin-bottom: 6px;">
                ${escapeHtml(item.advice)}
              </div>
              <div style="font-size: 12px; color: var(--accent-amber); margin-bottom: 4px;">
                <strong>Applies to:</strong> ${escapeHtml(item.who)}
              </div>
              <p class="text-xs" style="color: var(--text-muted);">${escapeHtml(item.why)}</p>
            </div>
          `).join('')}
        </div>
      </div>

      <!-- Card 4: Indoor Air Actions (Col 8) -->
      <div class="card card-raised col-8 card-interactive">
        <div class="eyebrow">Indoor Defense</div>
        <h3 class="h4" style="margin-top: 6px; margin-bottom: 16px;">Evidence-Based Indoor Interventions</h3>

        <div style="display: flex; flex-direction: column; gap: 16px;">
          ${plan.indoor_actions.map(act => `
            <div class="card card-subtle" style="padding: 16px;">
              <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 6px;">
                <h4 class="h5" style="color: var(--text-primary);">${escapeHtml(act.title)}</h4>
                <div style="display: flex; gap: 6px;">
                  <span class="badge badge-subtle">Cost: ${escapeHtml(act.cost)}</span>
                  <span class="badge badge-amber">Confidence: ${escapeHtml(act.impact.confidence)}</span>
                </div>
              </div>

              <ul style="margin: 10px 0 0 16px; font-size: 13px; color: var(--text-secondary); line-height: 1.5;">
                ${act.steps.map(s => `<li>${escapeHtml(s)}</li>`).join('')}
              </ul>

              <div class="impact-box">
                <div class="impact-metric">${escapeHtml(act.impact.estimate)}</div>
                <div style="font-size: 11px; color: var(--text-muted); margin-top: 2px;">
                  ${escapeHtml(act.impact.reasoning)}
                </div>
              </div>
            </div>
          `).join('')}
        </div>
      </div>

      <!-- Card 5: Sustainable Swaps (Col 4) -->
      <div class="card col-4 card-interactive">
        <div class="eyebrow">Low-Effort Swaps</div>
        <h3 class="h4" style="margin-top: 6px; margin-bottom: 16px;">Daily Habit Upgrades</h3>

        <div style="display: flex; flex-direction: column; gap: 14px;">
          ${plan.sustainable_swaps.map(swap => `
            <div class="card card-subtle" style="padding: 14px;">
              <div style="display: flex; align-items: center; justify-content: space-between; gap: 8px;">
                <span style="font-size: 14px; font-weight: 600; color: var(--text-primary);">${escapeHtml(swap.title)}</span>
                <span class="badge badge-subtle" style="white-space: nowrap; flex-shrink: 0;">Effort: ${escapeHtml(swap.effort)}</span>
              </div>
              <div style="font-size: 12px; color: var(--text-muted); margin-top: 4px;">
                Replaces: <em>${escapeHtml(swap.replaces)}</em>
              </div>
              <div style="font-size: 13px; font-weight: 600; color: #10B981; margin-top: 6px;">
                ${escapeHtml(swap.impact)}
              </div>
            </div>
          `).join('')}
        </div>
      </div>

      <!-- Card 6: Interactive What-If Inhaled Dose Comparison (Col 6) -->
      <div class="card card-raised col-6 card-interactive" id="whatif-container">
        <div class="eyebrow">Dosimetry Simulator</div>
        <h3 class="h4" style="margin-top: 6px; margin-bottom: 8px;">Compare Inhaled Particle Dose</h3>
        <p class="text-xs text-muted">Calculate physical lung deposition using ventilation rate (m³/h) and duration.</p>

        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 14px;">
          <div class="form-group" style="margin-bottom: 0;">
            <label class="form-label" style="font-size: 10px;">Activity Level</label>
            <select id="whatif-activity" class="select" style="height: 42px; font-size: 13px; padding-right: 32px;">
              <option value="exercise" selected>Exercise / Running</option>
              <option value="light_walk">Light Walking</option>
              <option value="rest">Rest / Sitting</option>
            </select>
          </div>
          <div class="form-group" style="margin-bottom: 0;">
            <label class="form-label" style="font-size: 10px;">Duration (Hours)</label>
            <input type="number" id="whatif-hours" class="input" min="0.25" max="8" step="0.25" value="1.0" style="height: 42px; font-size: 13px;">
          </div>
        </div>

        <button type="button" id="btn-run-whatif" class="btn btn-secondary btn-sm" style="margin-top: 14px; width: 100%;">
          <span data-icon="activity"></span>
          Calculate Inhaled Dose Difference
        </button>

        <!-- Visual Dose Meter -->
        <div class="whatif-meter" id="whatif-meter-box">
          <div class="whatif-bar-row">
            <div class="whatif-bar-label">Scenario A (Peak, No Mask)</div>
            <div class="whatif-bar-track">
              <div id="whatif-bar-a" class="whatif-bar-fill scenario-a" style="width: 100%;"></div>
            </div>
            <div id="whatif-val-a" class="whatif-value text-amber">-- µg</div>
          </div>

          <div class="whatif-bar-row">
            <div class="whatif-bar-label">Scenario B (Clean Window + N95)</div>
            <div class="whatif-bar-track">
              <div id="whatif-bar-b" class="whatif-bar-fill scenario-b" style="width: 18%;"></div>
            </div>
            <div id="whatif-val-b" class="whatif-value" style="color: #10B981;">-- µg</div>
          </div>
        </div>

        <div id="whatif-interpretation" style="font-size: 12px; color: #10B981; font-weight: 500; margin-top: 10px; background: rgba(16, 185, 129, 0.08); padding: 8px 12px; border-radius: var(--radius-sm);">
          Click calculate to model exact particulate intake difference.
        </div>
      </div>

      <!-- Card 7: Community Advisory & Actions (Col 6) -->
      <div class="card card-raised col-6 card-interactive">
        <div class="eyebrow">Community & Society</div>
        <h3 class="h4" style="margin-top: 6px; margin-bottom: 12px;">1-Page Apartment / RWA Notice</h3>
        
        <p class="text-xs text-secondary" style="margin-bottom: 12px;">
          Share actionable protocols with your residential association, security committee, or school.
        </p>

        <button type="button" id="btn-gen-advisory" class="btn btn-secondary btn-sm" style="width: 100%; margin-bottom: 14px;">
          <span data-icon="copy"></span>
          Generate 1-Page Society Advisory Notice
        </button>

        <div id="advisory-result-box" style="display: none;">
          <div style="display: flex; justify-content: flex-end; margin-bottom: 8px;">
            <button type="button" id="btn-copy-advisory" class="btn btn-primary btn-sm" style="font-size: 11px; height: 28px;">
              <span data-icon="copy"></span> Copy Text
            </button>
          </div>
          <div id="advisory-text-content" class="advisory-modal-content"></div>
        </div>
      </div>

      <!-- Card 8: Warning Signs & Medical Disclaimer (Col 12) -->
      <div class="card col-12" style="background: rgba(239, 68, 68, 0.06); border-color: rgba(239, 68, 68, 0.25);">
        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 10px;">
          <span data-icon="alertTriangle" style="color: #EF4444;"></span>
          <h4 class="h5" style="color: #EF4444;">Emergency Clinical Warning Signs</h4>
        </div>
        <ul style="margin-left: 20px; font-size: 13px; color: var(--text-primary); line-height: 1.6;">
          ${plan.warning_signs.map(sign => `<li>${escapeHtml(sign)}</li>`).join('')}
        </ul>
        <div style="border-top: 1px solid rgba(239, 68, 68, 0.15); margin-top: 14px; padding-top: 10px; font-size: 11px; color: var(--text-muted); line-height: 1.5;">
          ${escapeHtml(plan.disclaimer)}
        </div>
      </div>

    </div>
  `;

  // Re-run icons for newly created cards
  if (window.initIcons) window.initIcons();

  // Wire What-If Calculator click
  wireWhatIfCalculator(pm25Val);

  // Wire Community Advisory Generator
  wireCommunityAdvisory(profile, aqi);

  // Smooth scroll down to results
  container.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/**
 * Wire What-If Calculator in Results
 */
function wireWhatIfCalculator(currentPm25) {
  const btn = document.getElementById('btn-run-whatif');
  if (!btn) return;

  btn.addEventListener('click', async () => {
    btn.disabled = true;
    const activity = document.getElementById('whatif-activity')?.value || 'exercise';
    const hours = parseFloat(document.getElementById('whatif-hours')?.value) || 1.0;

    try {
      const resp = await calculateWhatIf({
        scenario_a: {
          name: "Scenario A: Morning Smog Peak",
          pm25: currentPm25,
          activity: activity,
          age_group: "adult",
          hours: hours,
          mask_type: "none"
        },
        scenario_b: {
          name: "Scenario B: Cleanest Afternoon Window + N95",
          pm25: Math.max(30, Math.round(currentPm25 * 0.45)),
          activity: activity === 'exercise' ? 'light_walk' : activity,
          age_group: "adult",
          hours: hours,
          mask_type: "n95"
        }
      });

      document.getElementById('whatif-val-a').textContent = `${Math.round(resp.dose_a_ug)} µg`;
      document.getElementById('whatif-val-b').textContent = `${Math.round(resp.dose_b_ug)} µg`;

      // Ratio bar percentage
      const pct = Math.max(5, Math.min(100, Math.round((resp.dose_b_ug / resp.dose_a_ug) * 100)));
      document.getElementById('whatif-bar-b').style.width = `${pct}%`;

      document.getElementById('whatif-interpretation').textContent = 
        `Reduction: ${resp.reduction_pct}% less particulate lung deposition in Scenario B! (${resp.interpretation})`;

    } catch (err) {
      console.error("What-if calculation failed:", err);
    } finally {
      btn.disabled = false;
    }
  });

  // Run initial calculation automatically
  btn.click();
}

/**
 * Wire Community Advisory Generator in Results
 */
function wireCommunityAdvisory(profile, aqi) {
  const btnGen = document.getElementById('btn-gen-advisory');
  const box = document.getElementById('advisory-result-box');
  const content = document.getElementById('advisory-text-content');
  const btnCopy = document.getElementById('btn-copy-advisory');

  if (!btnGen) return;

  btnGen.addEventListener('click', async () => {
    btnGen.disabled = true;
    btnGen.textContent = "Drafting Advisory Notice...";

    try {
      const adv = await generateCommunityAdvisory({
        city: profile.city,
        lat: profile.lat,
        lon: profile.lon,
        audience: "Apartment Society & School RWA"
      });

      box.style.display = 'block';
      content.textContent = `=== ${adv.advisory_title.toUpperCase()} ===\nCity: ${adv.city} | CPCB AQI: ${adv.aqi} (${adv.category})\n\n${adv.advisory_content}\n\n--- IMMEDIATE ACTIONS ---\n` +
        adv.immediate_actions.map((act, i) => `${i+1}. ${act}`).join('\n') +
        `\n\n${adv.disclaimer}`;

    } catch (err) {
      console.error("Advisory error:", err);
      alert("Could not generate community advisory.");
    } finally {
      btnGen.disabled = false;
      btnGen.innerHTML = `<span data-icon="copy"></span> Regenerate Society Advisory Notice`;
      if (window.initIcons) window.initIcons();
    }
  });

  if (btnCopy) {
    btnCopy.addEventListener('click', () => {
      const text = content.textContent;
      navigator.clipboard.writeText(text).then(() => {
        btnCopy.textContent = "Copied!";
        setTimeout(() => {
          btnCopy.innerHTML = `<span data-icon="copy"></span> Copy Text`;
          if (window.initIcons) window.initIcons();
        }, 2000);
      });
    });
  }
}

function escapeHtml(str) {
  if (!str) return '';
  return String(str).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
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
