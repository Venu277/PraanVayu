'use strict';

/**
 * PraanVayu Landing Page Controller
 * Fetches live environmental data and manages interactive controls
 */

import { fetchAqi } from './api.js';
import { animateCount } from './motion.js';

// Major cities for live stats strip with coordinates
const LIVE_CITIES = [
  { id: 'delhi', name: 'Delhi NCR', lat: 28.61, lon: 77.20 },
  { id: 'mumbai', name: 'Mumbai', lat: 19.07, lon: 72.87 },
  { id: 'bengaluru', name: 'Bengaluru', lat: 12.97, lon: 77.59 }
];

document.addEventListener('DOMContentLoaded', () => {
  loadLiveStats();
  initMobileMenu();
});

/**
 * Fetch and populate live AQI for 3 major Indian cities
 */
async function loadLiveStats() {
  for (const city of LIVE_CITIES) {
    try {
      const data = await fetchAqi(city.lat, city.lon, city.name);
      updateCityStat(city.id, data);
    } catch (err) {
      console.warn(`Could not load live AQI for ${city.name}:`, err);
      // Fallback display if network issue occurs
      const el = document.getElementById(`stat-aqi-${city.id}`);
      if (el) el.textContent = '--';
    }
  }
}

function updateCityStat(cityId, data) {
  const numEl = document.getElementById(`stat-aqi-${cityId}`);
  const badgeEl = document.getElementById(`stat-badge-${cityId}`);
  const metaEl = document.getElementById(`stat-meta-${cityId}`);

  if (numEl && typeof data.aqi === 'number') {
    numEl.setAttribute('data-count', data.aqi);
    animateCount(numEl, 0, data.aqi, 1400);
  }

  if (badgeEl && data.category) {
    badgeEl.textContent = data.category;
    // Map category to CSS class
    const categoryClass = getCategoryBadgeClass(data.category);
    badgeEl.className = `badge ${categoryClass}`;
  }

  if (metaEl && data.dominant_pollutant) {
    const rawPm = data.pollutants?.pm25 !== undefined ? data.pollutants.pm25 : data.pollutants?.pm2_5;
    const pmVal = rawPm !== undefined ? `PM2.5: ${Math.round(rawPm)} µg/m³` : `Dominant: ${data.dominant_pollutant}`;
    metaEl.textContent = `${pmVal} • CPCB NAQI`;
  }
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

/**
 * Mobile Navigation Toggle
 */
function initMobileMenu() {
  const toggleBtn = document.querySelector('.nav-mobile-btn');
  const menu = document.querySelector('.mobile-menu-overlay');
  if (!toggleBtn || !menu) return;

  toggleBtn.addEventListener('click', () => {
    const isOpen = menu.classList.toggle('active');
    toggleBtn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
  });

  // Close menu when clicking any mobile link
  menu.querySelectorAll('a').forEach(link => {
    link.addEventListener('click', () => {
      menu.classList.remove('active');
      toggleBtn.setAttribute('aria-expanded', 'false');
    });
  });
}
