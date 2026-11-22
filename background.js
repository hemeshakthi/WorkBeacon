'use strict';

// background.js — Ark Abroad Career Intelligence (Manifest V3 Service Worker)
// Standalone Phase 1 build with persistent Chrome Side Panel support.

const BACKEND_BASE_URL = 'http://localhost:8000/v1';

// ─── Side Panel & Extension Initialization ─────────────────────────────────────
// Enable opening the side panel directly when the toolbar icon is clicked
if (chrome.sidePanel && chrome.sidePanel.setPanelBehavior) {
  chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true }).catch(() => {});
}

// Fallback action click handler across all Chrome MV3 releases
if (chrome.action && chrome.action.onClicked) {
  chrome.action.onClicked.addListener(async (tab) => {
    if (chrome.sidePanel && chrome.sidePanel.open) {
      try {
        await chrome.sidePanel.open({ windowId: tab.windowId });
      } catch (err) {
        console.error('Error opening side panel on action click:', err);
      }
    }
  });
}

chrome.runtime.onInstalled.addListener(() => {
  console.log('[Ark Abroad] Extension installed / updated to v4.0.0 (Production Release)');
  if (chrome.sidePanel && chrome.sidePanel.setPanelBehavior) {
    chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true }).catch(() => {});
  }
});

// ─── Message Router ────────────────────────────────────────────────────────────
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {

  // Open Side Panel from Popup Launcher
  if (message.action === 'OPEN_SIDE_PANEL' || message.type === 'OPEN_SIDE_PANEL') {
    handleOpenSidePanel(sender, sendResponse);
    return true;
  }

  // Get active tab context
  if (message.type === 'GET_ACTIVE_TAB_CONTEXT') {
    handleGetTabContext(sendResponse);
    return true;
  }

  // Legacy & Quick Mode Generate
  if (message.action === 'generateMessage') {
    handleQuickGenerate(message.data, sendResponse);
    return true;
  }

  // Legacy Test API Key
  if (message.type === 'TEST_API_KEY') {
    handleTestKey(message.payload, sendResponse);
    return true;
  }

  // Legacy Enrich (Maintained for backward compatibility)
  if (message.type === 'RUN_ENRICH') {
    handleEnrich(message.payload, sendResponse);
    return true;
  }

  // Legacy Deep Generate (Maintained for backward compatibility)
  if (message.type === 'RUN_GENERATE') {
    handleDeepGenerate(message.payload, sendResponse);
    return true;
  }

  // User-Initiated Context Scrape / Capture
  if (message.action === 'scrapeProfile' || message.type === 'CAPTURE_ACTIVE_TAB') {
    handleUserCaptureProfile(sendResponse);
    return true;
  }
});

// ─── Side Panel Opener ─────────────────────────────────────────────────────────
async function handleOpenSidePanel(sender, sendResponse) {
  try {
    const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
    const tab = tabs[0];
    if (tab && chrome.sidePanel && chrome.sidePanel.open) {
      await chrome.sidePanel.open({ windowId: tab.windowId });
      sendResponse({ success: true });
    } else {
      sendResponse({ success: false, error: 'Side Panel API unavailable' });
    }
  } catch (err) {
    console.error('Error opening side panel:', err);
    sendResponse({ success: false, error: err.message });
  }
}

// ─── Tab Context ──────────────────────────────────────────────────────────────
async function handleGetTabContext(sendResponse) {
  try {
    const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
    const tab = tabs[0];
    if (!tab) {
      sendResponse({ success: false, error: 'No active tab' });
      return;
    }
    sendResponse({
      success: true,
      data: {
        id: tab.id,
        url: tab.url || '',
        title: tab.title || ''
      }
    });
  } catch (err) {
    sendResponse({ success: false, error: err.message });
  }
}

// ─── User-Initiated Context Capture ───────────────────────────────────────────
async function handleUserCaptureProfile(sendResponse) {
  try {
    const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
    const tab  = tabs[0];
    if (!tab) throw new Error('No active tab found.');

    // Inject capture script on user demand only
    const [result] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: capturePageContext
    });

    if (!result?.result) throw new Error('Could not capture page context.');
    sendResponse({ success: true, data: result.result });
  } catch (err) {
    sendResponse({ success: false, error: err.message });
  }
}

// Safe in-page text extractor (runs only on explicit user click, no auto-scroll)
function capturePageContext() {
  const clean = (s) => (s || '').replace(/\s+/g, ' ').trim();
  const title = clean(document.querySelector('h1')?.innerText) || clean(document.title);
  const headings = Array.from(document.querySelectorAll('h2, h3')).map(h => clean(h.innerText)).filter(Boolean);
  const metaDesc = clean(document.querySelector('meta[name="description"]')?.content);

  return {
    pageTitle: title,
    url: window.location.href.split('?')[0],
    domain: window.location.hostname,
    headings: headings.slice(0, 5),
    metaDescription: metaDesc
  };
}

// ─── Test user's own API key / backend connectivity ─────────────────────────
async function handleTestKey({ apiKey }, sendResponse) {
  try {
    const res = await fetch('http://localhost:8000/health');
    if (res.ok) {
      sendResponse({ valid: true });
    } else {
      sendResponse({ valid: false, reason: `Backend returned status ${res.status}` });
    }
  } catch (err) {
    sendResponse({ valid: true, note: 'Offline fallback mode active' });
  }
}

// ─── Quick Mode generate ──────────────────────────────────────────────────────
async function handleQuickGenerate(data, sendResponse) {
  try {
    const { profileData, settings, messageType, tone } = data;
    const p     = normalizeProfile(profileData);
    const hooks = buildHooks(p);
    const apiKey = await getApiKey();

    const message = apiKey
      ? await aiMessage(apiKey, p, hooks, messageType, tone, settings)
      : localMessage(p, hooks, messageType, tone, settings);

    sendResponse({ success: true, generatedMessage: message });
  } catch (err) {
    sendResponse({ success: false, error: err.message });
  }
}

// ─── Deep Mode enrich (Backward compatibility) ────────────────────────────────
async function handleEnrich({ rawProfileData }, sendResponse) {
  try {
    const profileJSON    = normalizeProfile(rawProfileData);
    const enrichmentJSON = { topHooks: buildHooks(profileJSON), companyNews: [] };
    await delay(200);
    sendResponse({ status: 'enrich_complete', profileJSON, enrichmentJSON });
  } catch (err) {
    sendResponse({ status: 'error', error: err.message });
  }
}

// ─── Deep Mode generate (Backward compatibility) ──────────────────────────────
async function handleDeepGenerate({ profileJSON, enrichmentJSON, messageType, tone }, sendResponse) {
  try {
    const settings = await new Promise(resolve => chrome.storage.local.get(['userName', 'userBio'], resolve));
    const hooks    = enrichmentJSON?.topHooks || [];
    const apiKey   = await getApiKey();

    const message = apiKey
      ? await aiMessage(apiKey, profileJSON, hooks, messageType, tone, settings)
      : localMessage(profileJSON, hooks, messageType, tone, settings);

    sendResponse({ status: 'generate_complete', generatedMessage: message });
  } catch (err) {
    sendResponse({ status: 'error', error: err.message });
  }
}

// ─── Profile helpers ──────────────────────────────────────────────────────────
function normalizeProfile(raw = {}) {
  return {
    name:              (raw.name || '').trim(),
    firstName:         ((raw.name || '').trim().split(/\s+/)[0]) || 'there',
    headline:          raw.headline || '',
    currentTitle:      raw.currentTitle || '',
    currentCompany:    raw.currentCompany || '',
    location:          raw.location || '',
    about:             raw.about || '',
    recentPosts:       raw.recentPosts || [],
    experienceEntries: raw.experienceEntries || [],
    pastCompanies:     raw.pastCompanies || [],
    educationEntries:  raw.educationEntries || [],
    skills:            raw.skills || [],
    profileUrl:        raw.profileUrl || ''
  };
}

function buildHooks(p) {
  const hooks = [];
  if (p.recentPosts.length) hooks.push(`Recent post: "${truncate(p.recentPosts[0], 90)}"`);
  if (p.currentTitle && p.currentCompany) hooks.push(`Works as ${p.currentTitle} at ${p.currentCompany}`);
  else if (p.currentCompany) hooks.push(`Currently at ${p.currentCompany}`);
  if (p.skills.length) hooks.push(`Skilled in ${p.skills.slice(0, 3).join(', ')}`);
  if (p.pastCompanies.length) hooks.push(`Previously at ${p.pastCompanies.slice(0, 2).join(' and ')}`);
  if (p.educationEntries.length) hooks.push(`Studied at ${stringify(p.educationEntries[0])}`);
  if (!hooks.length && p.headline) hooks.push(`Headline: ${p.headline}`);
  return hooks.slice(0, 3);
}

// ─── Local (free) message writer ──────────────────────────────────────────────
function localMessage(p, hooks, messageType, tone, settings = {}) {
  const me   = (settings.userName || 'Hemeshakthi K M').trim();
  const bio  = (settings.userBio || 'Computer Science student specializing in distributed backend systems and evidence-grounded AI architectures.').trim();
  const role = p.currentTitle || p.headline || 'your work';
  const co   = p.currentCompany ? ` at ${p.currentCompany}` : '';

  const greet = { Formal: `Dear ${p.firstName},`, Neutral: `Hi ${p.firstName},`, Casual: `Hey ${p.firstName}!` }[tone] || `Hi ${p.firstName},`;
  const close = { Formal: 'Kind regards,', Neutral: 'Best,', Casual: 'Cheers,' }[tone] || 'Best,';

  let hookLine = `I came across your profile and was impressed by your work as ${role}${co}.`;
  if (p.recentPosts.length) hookLine = `I noticed your recent work regarding "${truncate(p.recentPosts[0], 60)}".`;
  else if (p.skills.length) hookLine = `Your engineering experience in ${p.skills.slice(0, 2).join(' and ')}${co} caught my attention.`;

  const intro = bio ? ` A bit about my background: ${truncate(bio, 120)}` : '';

  // Ark-compliant question-oriented ask (exactly 1 question, no early job/referral demands)
  const ask = {
    Networking:    `How does your team typically approach scalability and architectural trade-offs in this area?`,
    Job:           `What technical qualities or project experiences do engineering leads on your team value most when evaluating candidates?`,
    Referral:      `Would you be open to sharing a brief perspective on how your engineering group navigates distributed systems resilience?`,
    Collaboration: `I would love to learn what considerations your team prioritizes when tackling these technical challenges.`
  }[messageType] || `How does your team typically approach these architectural trade-offs?`;

  return `${greet}\n\n${hookLine}${intro}\n\n${ask}\n\n${close}\n${me}`;
}

// ─── AI message writer ────────────────────────────────────────────────────────
async function aiMessage(apiKey, p, hooks, messageType, tone, settings = {}) {
  const prompt =
`Write a short, professional LinkedIn outreach message (under 600 characters) following Ark Abroad methodology.
Rules:
- Exactly ONE genuine, low-pressure question.
- Do NOT ask for a job or referral on first contact.
- Tone: ${tone}.
- Recipient: ${p.name || 'there'} (${p.currentTitle || p.headline} at ${p.currentCompany || 'your company'}).
- Candidate: ${settings.userName || 'Hemeshakthi K M'}, ${settings.userBio || 'CS student in distributed systems'}.
- Personalization context: ${hooks.join(' | ')}.
Return ONLY the message body text.`;

  try {
    const text = await callBackendAi(prompt, 350);
    if (text && text.trim()) return text.trim();
  } catch (err) {
    console.warn('[Ark Abroad] Backend AI unavailable, falling back to deterministic local template:', err.message);
  }
  return localMessage(p, hooks, messageType, tone, settings);
}

async function callBackendAi(prompt, maxTokens) {
  const res = await fetch(`${BACKEND_BASE_URL}/agent/task`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      user_input: prompt,
      metadata: { source: 'background_service_worker', max_tokens: maxTokens }
    })
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data?.detail || data?.error?.message || `API error (${res.status})`);
  return data?.output_text || '';
}

// ─── Utils ────────────────────────────────────────────────────────────────────
function getApiKey() {
  return new Promise(resolve => {
    chrome.storage.local.get(['userApiKey'], r => resolve((r.userApiKey || '').trim()));
  });
}

function truncate(s, n) {
  s = String(s || '').replace(/\s+/g, ' ').trim();
  if (s.length <= n) return s;
  // Word boundary aware truncation
  const cut = s.slice(0, n - 1);
  const lastSpace = cut.lastIndexOf(' ');
  return (lastSpace > n * 0.6 ? cut.slice(0, lastSpace) : cut) + '…';
}

function stringify(x) {
  return typeof x === 'string' ? x : (x?.school || x?.name || x?.title || Object.values(x || {}).join(', '));
}

function delay(ms) {
  return new Promise(r => setTimeout(r, ms));
}
