/**
 * PraanVayu API Client Module
 * Centralized API calls for all backend services
 */

const API_BASE = '/api';

export async function fetchCities() {
  const res = await fetch(`${API_BASE}/cities`);
  if (!res.ok) throw new Error(`Failed to fetch cities: ${res.statusText}`);
  return await res.json();
}

export async function fetchMemberRules() {
  const res = await fetch(`${API_BASE}/member-rules`);
  if (!res.ok) throw new Error(`Failed to fetch member rules: ${res.statusText}`);
  return await res.json();
}

export async function fetchAqi(lat, lon, city = '', refresh = false) {
  let url = `${API_BASE}/aqi?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}`;
  if (city) url += `&city=${encodeURIComponent(city)}`;
  if (refresh) url += `&refresh=true`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Failed to fetch AQI data: ${res.statusText}`);
  return await res.json();
}

export async function calculateRisk(payload) {
  const res = await fetch(`${API_BASE}/risk`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) throw new Error(`Failed to calculate risk: ${res.statusText}`);
  return await res.json();
}

export async function calculateWhatIf(payload) {
  const res = await fetch(`${API_BASE}/whatif`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) throw new Error(`Failed to calculate what-if scenario: ${res.statusText}`);
  return await res.json();
}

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

export async function getProfile(profileId) {
  const res = await fetch(`${API_BASE}/profile/${encodeURIComponent(profileId)}`);
  if (!res.ok) throw new Error(`Failed to retrieve profile: ${res.statusText}`);
  return await res.json();
}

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

export async function generateCommunityAdvisory(payload) {
  const res = await fetch(`${API_BASE}/community-advisory`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) throw new Error(`Community advisory failed: ${res.statusText}`);
  return await res.json();
}
