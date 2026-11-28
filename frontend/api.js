/**
 * PraanVayu API Client Module
 * Encapsulates all backend HTTP interactions so the frontend can be
 * maintained or replaced independently.
 */
const API_BASE = "";

export const api = {
  /**
   * Fetch pre-configured list of Indian cities with coordinates.
   */
  async fetchCities() {
    const res = await fetch(`${API_BASE}/api/cities`);
    if (!res.ok) throw new Error(`Failed to fetch cities: ${res.statusText}`);
    return await res.json();
  },

  /**
   * Fetch canonical member age bands and allowed conditions matrix.
   */
  async fetchMemberRules() {
    const res = await fetch(`${API_BASE}/api/member-rules`);
    if (!res.ok) throw new Error(`Failed to fetch member rules: ${res.statusText}`);
    return await res.json();
  },

  /**
   * Retrieve live/cached CPCB AQI and weather forecast.
   */
  async fetchAqi(lat, lon, city = null, refresh = false) {
    const params = new URLSearchParams({ lat, lon });
    if (city) params.append("city", city);
    if (refresh) params.append("refresh", "true");
    const res = await fetch(`${API_BASE}/api/aqi?${params.toString()}`);
    if (!res.ok) throw new Error(`Failed to fetch AQI data: ${res.statusText}`);
    return await res.json();
  },

  /**
   * Create or update a household profile.
   */
  async saveProfile(profileData, profileId = null) {
    let url = `${API_BASE}/api/profile`;
    if (profileId) url += `?profile_id=${encodeURIComponent(profileId)}`;
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(profileData),
    });
    if (!res.ok) throw new Error(`Failed to save profile: ${res.statusText}`);
    return await res.json();
  },

  /**
   * Generate full personalized plan grounded in deterministic facts.
   */
  async generatePlan(profileId) {
    const res = await fetch(`${API_BASE}/api/plan`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ profile_id: profileId }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `Failed to generate plan (${res.status})`);
    }
    return await res.json();
  },

  /**
   * Send a question to the grounded chat assistant.
   */
  async sendChatMessage(profileId, message) {
    const res = await fetch(`${API_BASE}/api/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ profile_id: profileId, message }),
    });
    if (!res.ok) throw new Error(`Chat error: ${res.statusText}`);
    return await res.json();
  },

  /**
   * Compare inhaled particulate dose between two scenarios.
   */
  async compareWhatIf(scenarioA, scenarioB) {
    const res = await fetch(`${API_BASE}/api/whatif`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scenario_a: scenarioA, scenario_b: scenarioB }),
    });
    if (!res.ok) throw new Error(`What-If error: ${res.statusText}`);
    return await res.json();
  }
};
