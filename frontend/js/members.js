'use strict';

/**
 * PraanVayu Household Members Management Module
 * Enforces canonical age bands and dynamic condition rules
 */

import { fetchMemberRules } from './api.js';

let memberRules = null;
let membersState = [];

/**
 * Initialize member rules and load initial member
 */
export async function initMembers() {
  try {
    memberRules = await fetchMemberRules();
  } catch (err) {
    console.warn("Could not fetch member rules, using defaults:", err);
    memberRules = {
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
    };
  }

  // Initial state: 1 default adult member
  membersState = [
    {
      id: generateId(),
      age_band: "adult",
      conditions: [],
      under_5: false,
      nickname: ""
    }
  ];

  renderMembers();
  wireAddMemberButton();
}

function generateId() {
  return 'm_' + Math.random().toString(36).slice(2, 11);
}

/**
 * Add a new member defaulting to Adult
 */
export function addMember() {
  if (membersState.length >= 12) {
    showValidationError("Maximum 12 household members allowed.");
    return;
  }
  membersState.push({
    id: generateId(),
    age_band: "adult",
    conditions: [],
    under_5: false,
    nickname: ""
  });
  renderMembers();
  triggerValidation();
}

/**
 * Remove member by ID (prevent removing last remaining)
 */
export function removeMember(id) {
  if (membersState.length <= 1) {
    showValidationError("At least one household member is required.");
    return;
  }
  membersState = membersState.filter(m => m.id !== id);
  renderMembers();
  triggerValidation();
}

/**
 * Switch age band for a member
 * Automatically strips conditions not permitted for new band
 */
export function setMemberAgeBand(id, newBand) {
  const member = membersState.find(m => m.id === id);
  if (!member || member.age_band === newBand) return;

  member.age_band = newBand;

  // Clear under_5 if not child
  if (newBand !== "child") {
    member.under_5 = false;
  }

  // Strip conditions not allowed in new band
  const bandRule = memberRules.age_bands.find(b => b.id === newBand);
  const allowed = bandRule ? bandRule.allowed_conditions : [];
  member.conditions = member.conditions.filter(c => allowed.includes(c));

  renderMembers();
  triggerValidation();
}

/**
 * Toggle a condition for a member
 */
export function toggleMemberCondition(id, condition) {
  const member = membersState.find(m => m.id === id);
  if (!member) return;

  const idx = member.conditions.indexOf(condition);
  if (idx > -1) {
    member.conditions.splice(idx, 1);
  } else {
    // Check if allowed
    const bandRule = memberRules.age_bands.find(b => b.id === member.age_band);
    if (bandRule && bandRule.allowed_conditions.includes(condition)) {
      member.conditions.push(condition);
    }
  }
  renderMembers();
}

/**
 * Toggle under_5 for child member
 */
export function toggleMemberUnder5(id, checked) {
  const member = membersState.find(m => m.id === id);
  if (!member || member.age_band !== "child") return;
  member.under_5 = !!checked;
}

/**
 * Set cosmetic nickname
 */
export function setMemberNickname(id, nickname) {
  const member = membersState.find(m => m.id === id);
  if (member) {
    member.nickname = (nickname || '').substring(0, 20);
    // Update display label in card header directly without full re-render
    const labelEl = document.getElementById(`member-label-${id}`);
    if (labelEl) {
      labelEl.textContent = computeDisplayLabel(member);
    }
  }
}

/**
 * Compute auto-numbered label (e.g. "Adult 1", "Child 1 (Aarav)")
 */
function computeDisplayLabel(member) {
  const bandCounts = {};
  for (const m of membersState) {
    bandCounts[m.age_band] = (bandCounts[m.age_band] || 0) + 1;
    if (m.id === member.id) {
      const bandTitle = m.age_band.charAt(0).toUpperCase() + m.age_band.slice(1);
      let label = `${bandTitle} ${bandCounts[m.age_band]}`;
      if (m.nickname && m.nickname.trim()) {
        label += ` (${m.nickname.trim()})`;
      }
      return label;
    }
  }
  return member.age_band;
}

/**
 * Render the entire members list in the DOM
 */
export function renderMembers() {
  const container = document.getElementById('members-list-container');
  if (!container || !memberRules) return;

  container.innerHTML = '';

  const isOnlyOne = membersState.length <= 1;
  const isMax = membersState.length >= 12;

  membersState.forEach((member, index) => {
    const card = document.createElement('div');
    card.className = 'card card-subtle member-row-card';
    card.id = `member-card-${member.id}`;
    card.style.marginBottom = '16px';
    card.style.padding = '18px';

    const displayLabel = computeDisplayLabel(member);
    const bandRule = memberRules.age_bands.find(b => b.id === member.age_band);
    const allowedConditions = bandRule ? bandRule.allowed_conditions : [];

    card.innerHTML = `
      <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; gap: 8px; flex-wrap: wrap;">
        <div style="display: flex; align-items: center; gap: 8px;">
          <span class="badge badge-amber" id="member-label-${member.id}">${displayLabel}</span>
          <input 
            type="text" 
            class="input member-nickname-input" 
            placeholder="Nickname (opt, max 20)" 
            maxlength="20"
            value="${escapeHtml(member.nickname || '')}"
            style="height: 32px; width: 180px; font-size: 13px; padding: 0 10px;"
            data-member-id="${member.id}"
            aria-label="Optional nickname for ${displayLabel}"
          >
        </div>
        <button 
          type="button" 
          class="btn btn-secondary btn-sm remove-member-btn" 
          data-member-id="${member.id}"
          ${isOnlyOne ? 'disabled aria-disabled="true"' : ''}
          aria-label="Remove member ${displayLabel}"
          title="${isOnlyOne ? 'Cannot remove the last member' : 'Remove member'}"
          style="color: var(--text-muted);"
        >
          <span data-icon="trash"></span>
          Remove
        </button>
      </div>

      <!-- Segmented Age Band Selector -->
      <div style="margin-bottom: 14px;">
        <div class="segmented-control wrap-mobile">
          <button type="button" class="segmented-item ${member.age_band === 'child' ? 'active accent' : ''}" data-band="child" data-member-id="${member.id}">Child (0-12)</button>
          <button type="button" class="segmented-item ${member.age_band === 'teen' ? 'active accent' : ''}" data-band="teen" data-member-id="${member.id}">Teen (13-18)</button>
          <button type="button" class="segmented-item ${member.age_band === 'adult' ? 'active accent' : ''}" data-band="adult" data-member-id="${member.id}">Adult (19-64)</button>
          <button type="button" class="segmented-item ${member.age_band === 'elder' ? 'active accent' : ''}" data-band="elder" data-member-id="${member.id}">Elder (65+)</button>
        </div>
      </div>

      <!-- Child-only under-5 checkbox -->
      ${member.age_band === 'child' ? `
        <div class="toggle-wrapper" style="padding: 6px 0 12px; border-bottom: 1px solid var(--border-subtle); margin-bottom: 12px;">
          <span class="toggle-label" style="font-size: 13px;">Younger than 5 years (Infant / Toddler vulnerability)</span>
          <label class="toggle" for="under5-toggle-${member.id}">
            <input type="checkbox" id="under5-toggle-${member.id}" class="under5-toggle" data-member-id="${member.id}" ${member.under_5 ? 'checked' : ''} aria-label="Younger than 5 years (Infant / Toddler vulnerability)">
            <span class="toggle-slider"></span>
          </label>
        </div>
      ` : ''}

      <!-- Dynamic Conditions Chips -->
      <div>
        <div class="form-label" style="margin-bottom: 6px; font-size: 11px;">
          <span>Allowed Vulnerability / Exposure Tags</span>
        </div>
        <div class="demo-row" style="margin-top: 4px; gap: 8px;">
          ${allowedConditions.map(condKey => {
            const label = memberRules.conditions[condKey] || condKey;
            const isSelected = member.conditions.includes(condKey);
            return `
              <button 
                type="button" 
                class="chip ${isSelected ? 'selected' : ''}" 
                aria-pressed="${isSelected ? 'true' : 'false'}"
                data-condition="${condKey}"
                data-member-id="${member.id}"
                style="font-size: 12px; padding: 4px 10px;"
              >
                <span class="chip-check" data-icon="check"></span>
                ${escapeHtml(label)}
              </button>
            `;
          }).join('')}
        </div>
      </div>
    `;

    container.appendChild(card);
  });

  // Attach event listeners
  container.querySelectorAll('.remove-member-btn').forEach(btn => {
    btn.addEventListener('click', () => removeMember(btn.getAttribute('data-member-id')));
  });

  container.querySelectorAll('.segmented-item').forEach(btn => {
    btn.addEventListener('click', () => {
      setMemberAgeBand(btn.getAttribute('data-member-id'), btn.getAttribute('data-band'));
    });
  });

  container.querySelectorAll('.chip').forEach(btn => {
    btn.addEventListener('click', () => {
      toggleMemberCondition(btn.getAttribute('data-member-id'), btn.getAttribute('data-condition'));
    });
  });

  container.querySelectorAll('.under5-toggle').forEach(input => {
    input.addEventListener('change', (e) => {
      toggleMemberUnder5(input.getAttribute('data-member-id'), e.target.checked);
    });
  });

  container.querySelectorAll('.member-nickname-input').forEach(input => {
    input.addEventListener('input', (e) => {
      setMemberNickname(input.getAttribute('data-member-id'), e.target.value);
    });
  });

  // Re-run icon initialization for inserted SVG placeholders
  if (window.initIcons) window.initIcons();

  // Update add button state
  const addBtn = document.getElementById('add-member-btn');
  if (addBtn) {
    addBtn.disabled = isMax;
    if (isMax) {
      addBtn.setAttribute('title', 'Maximum 12 members reached');
    } else {
      addBtn.removeAttribute('title');
    }
  }

  triggerValidation();
}

function wireAddMemberButton() {
  const addBtn = document.getElementById('add-member-btn');
  if (addBtn) {
    addBtn.onclick = () => addMember();
  }
}

export function validateHousehold() {
  if (!membersState.length) {
    return { isValid: false, message: "At least one household member is required." };
  }
  if (membersState.length > 12) {
    return { isValid: false, message: "Household size cannot exceed 12 members." };
  }
  return { isValid: true };
}

function triggerValidation() {
  const result = validateHousehold();
  const msgEl = document.getElementById('household-validation-msg');
  const genBtn = document.getElementById('btn-generate-plan');

  if (msgEl) {
    if (!result.isValid) {
      msgEl.textContent = result.message;
      msgEl.style.display = 'block';
    } else {
      msgEl.textContent = '';
      msgEl.style.display = 'none';
    }
  }

  if (genBtn) {
    genBtn.disabled = !result.isValid;
  }
}

function showValidationError(msg) {
  const msgEl = document.getElementById('household-validation-msg');
  if (msgEl) {
    msgEl.textContent = msg;
    msgEl.style.display = 'block';
  }
}

export function getHouseholdMembersPayload() {
  const counts = { child: 0, teen: 0, adult: 0, elder: 0 };
  return membersState.map(m => {
    counts[m.age_band] = (counts[m.age_band] || 0) + 1;
    const bandTitle = m.age_band.charAt(0).toUpperCase() + m.age_band.slice(1);
    let label = `${bandTitle} ${counts[m.age_band]}`;
    if (m.nickname && m.nickname.trim()) {
      label += ` (${m.nickname.trim()})`;
    }
    return {
      age_band: m.age_band,
      conditions: [...m.conditions],
      under_5: m.age_band === "child" ? !!m.under_5 : false,
      nickname: m.nickname ? m.nickname.trim() : null,
      label: label
    };
  });
}

function escapeHtml(str) {
  return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
