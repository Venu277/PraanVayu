'use strict';

/**
 * PraanVayu Chatbot Controller
 * Circular floating trigger morphing into grounded chat window
 */

import { sendChatMessage, saveProfile } from './api.js';
import { dashboardState } from './dashboard.js';
import { getHouseholdMembersPayload } from './members.js';

let isChatOpen = false;
let isTyping = false;

document.addEventListener('DOMContentLoaded', () => {
  initChatWidget();
});

/**
 * Initialize Chat UI and Event Handlers
 */
export function initChatWidget() {
  const triggerBtn = document.getElementById('chat-floating-btn');
  const panel = document.getElementById('chat-panel');
  const closeBtn = document.getElementById('chat-close-btn');
  const sendBtn = document.getElementById('chat-send-btn');
  const input = document.getElementById('chat-input-field');

  if (!triggerBtn || !panel) return;

  // Toggle open
  triggerBtn.addEventListener('click', () => openChat());

  // Close handlers
  if (closeBtn) closeBtn.addEventListener('click', () => closeChat());

  // Escape key closes chat
  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && isChatOpen) {
      closeChat();
    }
  });

  // Send message on Enter or button click
  if (sendBtn) {
    sendBtn.addEventListener('click', () => submitChatMessage());
  }

  if (input) {
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        submitChatMessage();
      }
    });
  }

  // Listen for plan generation to populate suggested chips
  window.addEventListener('praanvayu:plan_generated', (e) => {
    const plan = e.detail?.plan;
    if (plan && plan.follow_up_questions) {
      populateSuggestedChips(plan.follow_up_questions);
    }
  });

  // Render initial welcome message
  renderBotMessage(
    "Hello! I am your PraanVayu Assistant. Ask me anything about today's smog, outdoor timings, mask usage, or protecting vulnerable family members.",
    "Medical Disclaimer: Environmental exposure guidance only. In clinical emergencies, contact medical services."
  );
}

export function openChat() {
  const triggerBtn = document.getElementById('chat-floating-btn');
  const panel = document.getElementById('chat-panel');
  const input = document.getElementById('chat-input-field');

  isChatOpen = true;
  if (triggerBtn) triggerBtn.classList.add('hidden');
  if (panel) {
    panel.classList.add('open');
    panel.setAttribute('aria-hidden', 'false');
  }

  setTimeout(() => {
    if (input) input.focus();
  }, 350);
}

export function closeChat() {
  const triggerBtn = document.getElementById('chat-floating-btn');
  const panel = document.getElementById('chat-panel');

  isChatOpen = false;
  if (panel) {
    panel.classList.remove('open');
    panel.setAttribute('aria-hidden', 'true');
  }
  if (triggerBtn) {
    triggerBtn.classList.remove('hidden');
    triggerBtn.focus();
  }
}

/**
 * Submit chat message and stream response
 */
async function submitChatMessage(prefilledText) {
  const input = document.getElementById('chat-input-field');
  const text = (prefilledText || input?.value || '').trim();
  if (!text || isTyping) return;

  if (input) input.value = '';

  // Render user bubble
  renderUserMessage(text);

  // Check if profile exists; if not, attempt auto-save or prompt
  let profileId = dashboardState.currentProfile?.id;
  if (!profileId) {
    if (dashboardState.selectedCity) {
      try {
        const payload = {
          city: dashboardState.selectedCity.name,
          lat: dashboardState.selectedCity.lat,
          lon: dashboardState.selectedCity.lon,
          members: getHouseholdMembersPayload(),
          home_type: dashboardState.lifestyle.home_type,
          cooking_fuel: dashboardState.lifestyle.cooking_fuel,
          commute_mode: dashboardState.lifestyle.commute_mode,
          commute_km: dashboardState.lifestyle.commute_km,
          work_from_home: dashboardState.lifestyle.work_from_home,
          owns_purifier: dashboardState.lifestyle.owns_purifier,
          owns_masks: dashboardState.lifestyle.owns_masks,
          language: dashboardState.lifestyle.language
        };
        const saved = await saveProfile(payload);
        dashboardState.currentProfile = saved;
        profileId = saved.id;
      } catch (err) {
        console.warn("Auto profile save error:", err);
      }
    }
  }

  if (!profileId) {
    renderBotMessage("Please configure your household and generate a protection plan first, so I can ground my answers in your exact air quality and demographic data.");
    return;
  }

  showTypingIndicator();

  try {
    const res = await sendChatMessage(profileId, text);
    hideTypingIndicator();
    renderBotMessage(res.reply, res.disclaimer);
  } catch (err) {
    hideTypingIndicator();
    console.error("Chat error:", err);
    renderBotMessage(
      `I encountered an error connecting to the advice service: ${err.message || 'Please try again later.'}`,
      "Ensure the local PraanVayu server is running."
    );
  }
}

function renderUserMessage(text) {
  const list = document.getElementById('chat-messages-list');
  if (!list) return;

  const bubble = document.createElement('div');
  bubble.className = 'chat-bubble user';
  bubble.textContent = text;
  list.appendChild(bubble);
  list.scrollTop = list.scrollHeight;
}

function renderBotMessage(text, disclaimer) {
  const list = document.getElementById('chat-messages-list');
  if (!list) return;

  const bubble = document.createElement('div');
  bubble.className = 'chat-bubble bot';

  let html = `<div style="white-space: pre-wrap;">${escapeHtml(text)}</div>`;
  if (disclaimer) {
    html += `<div class="chat-disclaimer">${escapeHtml(disclaimer)}</div>`;
  }

  bubble.innerHTML = html;
  list.appendChild(bubble);
  list.scrollTop = list.scrollHeight;
}

function showTypingIndicator() {
  isTyping = true;
  const list = document.getElementById('chat-messages-list');
  if (!list) return;

  let indicator = document.getElementById('chat-typing-indicator');
  if (!indicator) {
    indicator = document.createElement('div');
    indicator.id = 'chat-typing-indicator';
    indicator.className = 'chat-bubble bot typing-bubble';
    indicator.innerHTML = `
      <span class="typing-dot"></span>
      <span class="typing-dot"></span>
      <span class="typing-dot"></span>
    `;
    list.appendChild(indicator);
  }
  indicator.style.display = 'flex';
  list.scrollTop = list.scrollHeight;
}

function hideTypingIndicator() {
  isTyping = false;
  const indicator = document.getElementById('chat-typing-indicator');
  if (indicator) indicator.style.display = 'none';
}

function populateSuggestedChips(questions) {
  const container = document.getElementById('chat-suggested-chips');
  if (!container || !questions || !questions.length) return;

  container.innerHTML = '';
  questions.forEach(q => {
    const chip = document.createElement('button');
    chip.type = 'button';
    chip.className = 'chat-chip';
    chip.textContent = q;
    chip.addEventListener('click', () => {
      submitChatMessage(q);
    });
    container.appendChild(chip);
  });
}

function escapeHtml(str) {
  if (!str) return '';
  return String(str).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
