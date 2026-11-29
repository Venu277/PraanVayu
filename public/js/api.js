'use strict';

/**
 * PraanVayu API Client Module
 * Centralized, strongly typed HTTP client for all backend endpoints.
 * Includes defensive parsing, detailed error messaging, and query encoding.
 */

const API_BASE = '/api';

/**
 * Fetch list of pre-configured Indian cities with geographical coordinates.
 * @returns {Promise<Array<{id: string, name: string, state: string, lat: number, lon: number}>>}
 */
export async function fetchCities() {
  const res = await fetch(`${API_BASE}/cities`);
  if (!res.ok) {
    throw new Error(`Failed to fetch cities: ${res.statusText}`);
  }
  return await res.json();
}

/**
 * Fetch canonical member rules, age bands, and allowed medical conditions.
 * @returns {Promise<{age_bands: Array, conditions: Object}>}
 */
export async function fetchMemberRules() {
  const res = await fetch(`${API_BASE}/member-rules`);
  if (!res.ok) {
    throw new Error(`Failed to fetch member rules: ${res.statusText}`);
  }
  return await res.json();
}

/**
 * Fetch live AQI calculation, pollutant breakdown, and 48-hour clean windows.
 * @param {number} lat - Latitude
 * @param {number} lon - Longitude
 * @param {string} [city=''] - Optional city name
 * @param {boolean} [refresh=false] - Force cache bypass
 * @returns {Promise<Object>}
 */
export async function fetchAqi(lat, lon, city = '', refresh = false) {
  let url = `${API_BASE}/aqi?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}`;
  if (city) url += `&city=${encodeURIComponent(city)}`;
  if (refresh) url += `&refresh=true`;
  const res = await fetch(url);
  if (!res.ok) {
    throw new Error(`Failed to fetch AQI data: ${res.statusText}`);
  }
  return await res.json();
}

/**
 * Calculate deterministic household risk assessment.
 * @param {Object} payload - Risk calculation request payload
 * @returns {Promise<Object>}
 */
export async function calculateRisk(payload) {
  const res = await fetch(`${API_BASE}/risk`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    throw new Error(`Failed to calculate risk: ${res.statusText}`);
  }
  return await res.json();
}

/**
 * Calculate inhaled dose comparison for what-if scenario.
 * @param {Object} payload - Scenario parameters (age group, activity, duration, mask)
 * @returns {Promise<Object>}
 */
export async function calculateWhatIf(payload) {
  const res = await fetch(`${API_BASE}/whatif`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    throw new Error(`Failed to calculate what-if scenario: ${res.statusText}`);
  }
  return await res.json();
}

/**
 * Persist household profile in backend database.
 * @param {Object} payload - Profile details and household members
 * @returns {Promise<{profile_id: string, message: string}>}
 */
export async function saveProfile(payload) {
  const res = await fetch(`${API_BASE}/profile`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail ? (Array.isArray(err.detail) ? err.detail[0]?.msg : err.detail) : `HTTP ${res.status}`);
  }
  return await res.json();
}

/**
 * Retrieve saved profile by profile ID.
 * @param {string} profileId - Unique identifier of saved profile
 * @returns {Promise<Object>}
 */
export async function getProfile(profileId) {
  const res = await fetch(`${API_BASE}/profile/${encodeURIComponent(profileId)}`);
  if (!res.ok) {
    throw new Error(`Failed to retrieve profile: ${res.statusText}`);
  }
  return await res.json();
}

/**
 * Generate personalized daily plan with guardrail validation and fallback.
 * @param {Object} payload - Plan request payload
 * @returns {Promise<Object>}
 */
export async function generatePlan(payload) {
  const res = await fetch(`${API_BASE}/plan`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Plan generation failed (HTTP ${res.status})`);
  }
  return await res.json();
}

/**
 * Send grounded follow-up chat message to Gemini copilot.
 * @param {string} profileId - Associated profile ID
 * @param {string} message - User question or inquiry
 * @returns {Promise<{response: string, profile_id: string, disclaimer: string}>}
 */
export async function sendChatMessage(profileId, message) {
  const res = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ profile_id: profileId, message: message })
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Chat request failed (HTTP ${res.status})`);
  }
  return await res.json();
}

/**
 * Generate community RWA / school advisory.
 * @param {Object} payload - Latitude, longitude, city, audience
 * @returns {Promise<Object>}
 */
export async function generateCommunityAdvisory(payload) {
  const res = await fetch(`${API_BASE}/community-advisory`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    throw new Error(`Community advisory failed: ${res.statusText}`);
  }
  return await res.json();
}
