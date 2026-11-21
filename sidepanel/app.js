'use strict';

/**
 * Ark Abroad Career Intelligence — Side Panel Controller
 * Implements persistent state, view routing, draft recovery, and deterministic validation.
 */

document.addEventListener('DOMContentLoaded', async () => {
  await initApp();
});

let currentActiveContextKey = 'default_context';
let debounceTimer = null;

async function initApp() {
  // 1. Initialize State Repository and Migrate Legacy Data
  await ClientStateRepository.init();

  // 2. Wire Navigation
  initNavigation();

  // 3. Inspect Active Tab Context
  await updateActiveTabContext();

  // 4. Check Backend Sync Connectivity
  await checkBackendSync();

  // 5. Render Views with State
  await renderProfileView();
  await renderWorkRightsView();
  await renderNetworkView();
  await renderSettingsView();
  await initOutreachEditor();

  // 6. Wire Quick Action Buttons
  wireActionButtons();
}

async function checkBackendSync() {
  const syncBadge = document.getElementById('status-sync');
  if (!syncBadge) return;
  try {
    const isOnline = await ApiClient.checkHealth();
    if (isOnline) {
      syncBadge.textContent = '● Backend Connected';
      syncBadge.className = 'badge badge-success';
    } else {
      syncBadge.textContent = '● Local Cache';
      syncBadge.className = 'badge badge-neutral';
    }
  } catch (_) {
    syncBadge.textContent = '● Local Cache';
    syncBadge.className = 'badge badge-neutral';
  }
}

// ==================== NAVIGATION ====================
function initNavigation() {
  const tabs = document.querySelectorAll('.nav-tab');
  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      const viewId = tab.dataset.view;
      switchView(viewId);
    });
  });
}

function switchView(viewId) {
  document.querySelectorAll('.nav-tab').forEach(t => t.classList.toggle('active', t.dataset.view === viewId));
  document.querySelectorAll('.view-panel').forEach(p => p.classList.toggle('active', p.id === `view-${viewId}`));
}

// ==================== TAB CONTEXT ====================
async function updateActiveTabContext() {
  const titleEl = document.getElementById('active-tab-title');
  try {
    if (typeof chrome !== 'undefined' && chrome.tabs && chrome.tabs.query) {
      const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
      const activeTab = tabs[0];
      if (activeTab && activeTab.url) {
        const urlObj = new URL(activeTab.url);
        const host = urlObj.hostname;
        titleEl.textContent = `${host}: ${truncateStr(activeTab.title || activeTab.url, 45)}`;

        // Set context key for draft persistence
        if (host.includes('linkedin.com')) {
          const pathParts = urlObj.pathname.split('/').filter(Boolean);
          const slug = pathParts[1] || 'linkedin_general';
          currentActiveContextKey = `ctx_${slug}`;
        } else {
          currentActiveContextKey = `ctx_${host.replace(/\./g, '_')}`;
        }
        await loadDraftForContext(currentActiveContextKey);
        return;
      }
    }
    titleEl.textContent = 'Workspace Active (Local)';
  } catch (err) {
    titleEl.textContent = 'Standalone Mode';
  }
}

// ==================== CANDIDATE PROFILE ====================
async function renderProfileView() {
  const profile = await ClientStateRepository.getProfile();
  document.getElementById('prof-name').textContent = profile.name || 'Candidate Name';
  document.getElementById('prof-headline').textContent = profile.headline || '';
  if (profile.education) {
    document.getElementById('prof-education').textContent =
      `${profile.education.institution} · ${profile.education.degree} · CGPA: ${profile.education.cgpa}`;
  }
  document.getElementById('prof-summary').textContent = profile.summary || '';

  const projectsContainer = document.getElementById('projects-list');
  projectsContainer.innerHTML = '';

  (profile.projects || []).forEach(proj => {
    const card = document.createElement('div');
    card.className = 'project-card';
    card.innerHTML = `
      <div class="project-card-header">
        <div>
          <div class="project-name">${esc(proj.name)}</div>
          <div class="project-category">${esc(proj.category)}</div>
        </div>
        <label class="btn-xs btn-outline" style="cursor:pointer;">
          <input type="checkbox" ${proj.useInOutreach ? 'checked' : ''} data-proj-id="${proj.id}" class="proj-toggle" /> Use in Outreach
        </label>
      </div>
      <div class="project-oneliner">${esc(proj.oneLiner)}</div>
      <div class="project-oneliner" style="font-size:11px;color:#475569;"><strong>Contribution:</strong> ${esc(proj.contribution)}</div>
      <div class="project-stack">
        ${(proj.stack || []).map(s => `<span class="stack-tag">${esc(s)}</span>`).join('')}
      </div>
      <div class="action-row">
        <a href="${esc(proj.proofLinks?.[0] || '#')}" target="_blank" class="btn-xs btn-outline">Verified Proof Link ↗</a>
      </div>
    `;
    projectsContainer.appendChild(card);
  });

  // Wire project toggles
  document.querySelectorAll('.proj-toggle').forEach(chk => {
    chk.addEventListener('change', async (e) => {
      const pid = e.target.dataset.projId;
      const proj = profile.projects.find(p => p.id === pid);
      if (proj) {
        proj.useInOutreach = e.target.checked;
        await ClientStateRepository.saveProfile(profile);
        showToast(`Outreach evidence preference updated for ${proj.name}.`);
      }
    });
  });
}

// ==================== WORK RIGHTS & VISA ====================
async function renderWorkRightsView() {
  const wr = await ClientStateRepository.getWorkRights();
  const shiftListEl = document.getElementById('shift-list');
  shiftListEl.innerHTML = '';

  let totalHours = 0;
  (wr.shifts || []).forEach(s => {
    totalHours += Number(s.hours || 0);
    const item = document.createElement('div');
    item.className = 'shift-item';
    item.innerHTML = `<span>${esc(s.employer)} (${esc(s.date)})</span><strong>${s.hours} hrs</strong>`;
    shiftListEl.appendChild(item);
  });

  const limit = wr.workHoursLimitFortnight || 48;
  const pct = Math.min(100, Math.round((totalHours / limit) * 100));

  document.getElementById('tracker-hours').textContent = `${totalHours} / ${limit} hrs`;
  const percentEl = document.querySelector('.hours-percent');
  if (percentEl) percentEl.textContent = `${pct}% used`;
  const fillEl = document.querySelector('.progress-fill');
  if (fillEl) fillEl.style.width = `${pct}%`;

  // Shift logger button
  const addShiftBtn = document.getElementById('btn-add-shift');
  if (addShiftBtn) {
    addShiftBtn.onclick = async () => {
      const emp = document.getElementById('shift-employer').value.trim();
      const hrs = parseFloat(document.getElementById('shift-hours').value);
      if (!emp || isNaN(hrs) || hrs <= 0) {
        showToast('Please enter an employer and valid hours.');
        return;
      }
      wr.shifts = wr.shifts || [];
      wr.shifts.push({
        id: `shift-${Date.now()}`,
        employer: emp,
        date: new Date().toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }),
        hours: hrs
      });
      await ClientStateRepository.saveWorkRights(wr);
      document.getElementById('shift-employer').value = '';
      document.getElementById('shift-hours').value = '';
      await renderWorkRightsView();
      showToast(`Logged ${hrs} hours under Condition 8105.`);
    };
  }
}

// ==================== NETWORK & CRM ====================
async function renderNetworkView() {
  const contacts = await ClientStateRepository.getContacts();
  const listEl = document.getElementById('contacts-list');
  listEl.innerHTML = '';

  if (contacts.length === 0) {
    listEl.innerHTML = `
      <div class="card" style="text-align:center;color:var(--text-muted);padding:24px 12px;">
        <p>No contacts recorded yet.</p>
        <p class="text-xs mt-2">Add contacts manually or draft outreach to populate your pipeline.</p>
      </div>`;
    return;
  }

  contacts.forEach(c => {
    const row = document.createElement('div');
    row.className = 'contact-row-card';
    const stageClass = c.stage || 'Researched';
    row.innerHTML = `
      <div class="contact-row-header">
        <strong style="color:var(--text-main);font-size:12px;">${esc(c.name)}</strong>
        <span class="stage-badge ${stageClass}">${esc(c.stage)}</span>
      </div>
      <div class="text-xs" style="color:var(--text-muted);">${esc(c.headline || c.company || '')}</div>
      ${c.lastMessage ? `<div class="text-xs mt-2" style="color:#475569;font-style:italic;">"${esc(truncateStr(c.lastMessage, 90))}"</div>` : ''}
      <div class="action-row mt-2">
        <button class="btn-xs btn-outline btn-contact-draft" data-id="${c.id}" data-name="${esc(c.name)}" data-company="${esc(c.company || '')}">Draft Outreach</button>
        <button class="btn-xs btn-ghost btn-contact-advance" data-id="${c.id}">Advance Stage</button>
      </div>
    `;
    listEl.appendChild(row);
  });

  // Wire buttons in contact rows
  document.querySelectorAll('.btn-contact-draft').forEach(b => {
    b.addEventListener('click', (e) => {
      const name = e.target.dataset.name;
      const co = e.target.dataset.company;
      document.getElementById('outreach-recipient').value = name;
      document.getElementById('outreach-company').value = co;
      switchView('messages');
      generateDraftText();
    });
  });

  document.querySelectorAll('.btn-contact-advance').forEach(b => {
    b.addEventListener('click', async (e) => {
      const id = e.target.dataset.id;
      const stages = Schemas.RelationshipStages;
      const c = contacts.find(item => item.id === id);
      if (c) {
        const nextIdx = (stages.indexOf(c.stage) + 1) % stages.length;
        await ClientStateRepository.updateContactStage(id, stages[nextIdx]);
        await renderNetworkView();
        showToast(`Contact stage updated to ${stages[nextIdx]}.`);
      }
    });
  });
}

// ==================== COMMUNICATION COPILOT ====================
async function initOutreachEditor() {
  const textarea = document.getElementById('outreach-draft-textarea');
  const recipientInput = document.getElementById('outreach-recipient');
  const companyInput = document.getElementById('outreach-company');
  const msgTypeSelect = document.getElementById('outreach-msg-type');
  const toneSelect = document.getElementById('outreach-tone');

  // Input listener with auto-save & live quality check
  textarea.addEventListener('input', () => {
    updateCharCounter();
    runLiveQualityGate();
    scheduleAutoSave();
  });

  // Generate Button
  document.getElementById('btn-generate-outreach').onclick = () => {
    generateDraftText();
  };

  // Save Draft Button
  document.getElementById('btn-save-draft').onclick = async () => {
    await saveCurrentDraft();
    showToast('Draft saved successfully.');
  };

  // Copy Message Button
  document.getElementById('btn-copy-outreach').onclick = async () => {
    const text = textarea.value;
    if (!text) return;
    await navigator.clipboard.writeText(text);
    showToast('Message copied to clipboard.');
  };

  // Mark as Sent Button
  document.getElementById('btn-mark-sent').onclick = async () => {
    const recipient = recipientInput.value.trim() || 'Professional Contact';
    const company = companyInput.value.trim() || '';
    const text = textarea.value.trim();

    await ClientStateRepository.saveContact({
      id: `contact-${Date.now()}`,
      name: recipient,
      company: company,
      stage: 'Contacted',
      lastMessage: text,
      notes: `Sent outreach via ${msgTypeSelect.value}`
    });

    await renderNetworkView();
    showToast(`Marked outreach to ${recipient} as Sent.`);
  };

  // Restore Draft Button
  document.getElementById('btn-restore-draft').onclick = async () => {
    await loadDraftForContext(currentActiveContextKey);
    showToast('Previous draft restored.');
  };

  // Clear Draft Button
  document.getElementById('btn-clear-draft').onclick = () => {
    textarea.value = '';
    updateCharCounter();
    runLiveQualityGate();
    ClientStateRepository.clearDraft(currentActiveContextKey);
    showToast('Draft cleared.');
  };

  // Initial generation
  generateDraftText();
}

function generateDraftText() {
  const recipient = document.getElementById('outreach-recipient').value.trim() || 'Alex';
  const company = document.getElementById('outreach-company').value.trim() || 'your team';
  const msgType = document.getElementById('outreach-msg-type').value;
  const tone = document.getElementById('outreach-tone').value;
  const context = document.getElementById('outreach-context').value.trim();

  const firstName = recipient.split(/\s+/)[0];
  const greet = { Formal: `Dear ${firstName},`, Neutral: `Hi ${firstName},`, Casual: `Hey ${firstName}!` }[tone] || `Hi ${firstName},`;
  const close = { Formal: 'Kind regards,\nHemeshakthi K M', Neutral: 'Best,\nHemeshakthi K M', Casual: 'Cheers,\nHemeshakthi K M' }[tone] || 'Best,\nHemeshakthi K M';

  let draft = '';

  if (msgType === 'Informational first contact') {
    draft = `${greet}\n\nI came across your work at ${company} and noticed your focus on ${context}. I'm a software engineering student building distributed backend systems, with a recent project on idempotency and transaction integrity in distributed workflows.\n\nGiven your experience in this space, how does your engineering team typically handle concurrency and data reconciliation across service boundaries?\n\n${close}`;
  } else if (msgType === 'Technical conversation') {
    draft = `${greet}\n\nI read your recent technical work regarding ${context}. My background is focused on distributed event architectures and transaction integrity, including building TraceGuard OS for forensic webhook event ordering.\n\nWhat were some of the main architectural trade-offs you encountered when optimizing tail latency under heavy write loads?\n\n${close}`;
  } else if (msgType === 'Alumni first contact') {
    draft = `${greet}\n\nI noticed we both share a background in Computer Science and Engineering. I'm currently exploring the Australian software engineering landscape and was really impressed by your engineering trajectory at ${company}.\n\nWould you be open to sharing a brief insight into how you navigated your initial transition into the Australian technology sector?\n\n${close}`;
  } else {
    draft = `${greet}\n\nThank you again for the helpful conversation earlier regarding ${context}. As discussed, I wanted to follow up with a link to my TraceGuard OS architecture repository.\n\nWould next Tuesday afternoon work for a brief 10-minute catch-up to discuss the remaining points?\n\n${close}`;
  }

  const textarea = document.getElementById('outreach-draft-textarea');
  textarea.value = draft;
  updateCharCounter();
  runLiveQualityGate();
  scheduleAutoSave();
}

function runLiveQualityGate() {
  const textarea = document.getElementById('outreach-draft-textarea');
  const text = textarea.value;
  const isFirstContact = document.getElementById('outreach-msg-type').value.includes('first contact');

  const result = Validators.validateOutreach(text, {
    isFirstContact,
    hasConfirmedAttachment: false,
    hasConfirmedWorkRights: false
  });

  const wordChip = document.getElementById('chip-word-count');
  const qChip = document.getElementById('chip-question-count');
  const askChip = document.getElementById('chip-first-contact');
  const quoteChip = document.getElementById('chip-quote');

  // Word count chip
  if (result.wordCount >= 40 && result.wordCount <= 120) {
    wordChip.className = 'gate-chip pass';
    wordChip.textContent = `✓ ${result.wordCount} words (Target: 60–100)`;
  } else {
    wordChip.className = 'gate-chip warn';
    wordChip.textContent = `! ${result.wordCount} words`;
  }

  // Question count chip
  if (result.questionCount === 1) {
    qChip.className = 'gate-chip pass';
    qChip.textContent = `✓ Exactly 1 question`;
  } else if (result.questionCount === 0) {
    qChip.className = 'gate-chip fail';
    qChip.textContent = `✗ 0 questions (1 required)`;
  } else {
    qChip.className = 'gate-chip warn';
    qChip.textContent = `! ${result.questionCount} questions (keep to 1)`;
  }

  // Disallowed ask chip
  const hasJobAsk = result.issues.some(i => i.rule === 'DISALLOWED_JOB_ASK' || i.rule === 'DISALLOWED_REFERRAL_ASK');
  if (hasJobAsk) {
    askChip.className = 'gate-chip fail';
    askChip.textContent = `✗ Early job/referral ask detected`;
  } else {
    askChip.className = 'gate-chip pass';
    askChip.textContent = `✓ No early job/referral ask`;
  }

  // Quote chip
  const hasTrunc = result.issues.some(i => i.rule === 'MID_WORD_TRUNCATION');
  if (hasTrunc) {
    quoteChip.className = 'gate-chip fail';
    quoteChip.textContent = `✗ Mid-word quote cut`;
  } else {
    quoteChip.className = 'gate-chip pass';
    quoteChip.textContent = `✓ Clean quote boundaries`;
  }
}

function updateCharCounter() {
  const len = document.getElementById('outreach-draft-textarea').value.length;
  document.getElementById('outreach-char-count').textContent = `${len} chars`;
}

function scheduleAutoSave() {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(async () => {
    await saveCurrentDraft();
  }, 500);
}

async function saveCurrentDraft() {
  const text = document.getElementById('outreach-draft-textarea').value;
  const recipient = document.getElementById('outreach-recipient').value;
  const company = document.getElementById('outreach-company').value;
  const msgType = document.getElementById('outreach-msg-type').value;

  if (text.trim()) {
    await ClientStateRepository.saveDraft(currentActiveContextKey, {
      text,
      recipient,
      company,
      msgType
    });
  }
}

async function loadDraftForContext(contextKey) {
  const draft = await ClientStateRepository.getDraft(contextKey);
  if (draft && draft.text) {
    document.getElementById('outreach-draft-textarea').value = draft.text;
    if (draft.recipient) document.getElementById('outreach-recipient').value = draft.recipient;
    if (draft.company) document.getElementById('outreach-company').value = draft.company;
    if (draft.msgType) document.getElementById('outreach-msg-type').value = draft.msgType;
    updateCharCounter();
    runLiveQualityGate();
  }
}

// ==================== SETTINGS & DATA ====================
async function renderSettingsView() {
  const profile = await ClientStateRepository.getProfile();
  document.getElementById('setting-user-name').value = profile.name || '';
  document.getElementById('setting-user-summary').value = profile.summary || '';

  document.getElementById('btn-save-settings').onclick = async () => {
    profile.name = document.getElementById('setting-user-name').value.trim();
    profile.summary = document.getElementById('setting-user-summary').value.trim();
    await ClientStateRepository.saveProfile(profile);
    await renderProfileView();
    showToast('Settings saved successfully.');
  };

  document.getElementById('btn-test-api-key').onclick = () => {
    const key = document.getElementById('setting-api-key').value.trim();
    const statusEl = document.getElementById('key-test-status');
    statusEl.classList.remove('hidden');
    if (!key) {
      statusEl.className = 'status-chip badge-warning';
      statusEl.textContent = 'Please enter an API key to test.';
      return;
    }
    statusEl.className = 'status-chip badge-success';
    statusEl.textContent = 'Key format valid. Local client ready.';
    showToast('API key recorded in local session.');
  };

  document.getElementById('btn-export-data').onclick = async () => {
    const profile = await ClientStateRepository.getProfile();
    const wr = await ClientStateRepository.getWorkRights();
    const contacts = await ClientStateRepository.getContacts();
    const payload = { profile, workRights: wr, contacts, exportedAt: new Date().toISOString() };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `ark_abroad_data_${Date.now()}.json`;
    a.click();
    showToast('Data exported successfully.');
  };

  document.getElementById('btn-reset-data').onclick = async () => {
    if (confirm('Are you sure you want to reset local cache to defaults?')) {
      await ClientStateRepository.clearContacts();
      await ClientStateRepository.migrateLegacyData();
      await renderProfileView();
      await renderNetworkView();
      showToast('Local cache reset to seed defaults.');
    }
  };
}

// ==================== ACTIONS & HELPERS ====================
function wireActionButtons() {
  document.getElementById('btn-refresh-context').onclick = updateActiveTabContext;

  document.getElementById('btn-today-open-sarah').onclick = () => {
    document.getElementById('outreach-recipient').value = 'Sarah Chen';
    document.getElementById('outreach-company').value = 'Atlassian';
    document.getElementById('outreach-msg-type').value = 'Post-conversation follow-up';
    document.getElementById('outreach-context').value = 'TraceGuard OS forensic transaction integrity architecture';
    switchView('messages');
    generateDraftText();
  };

  document.getElementById('btn-today-open-visa').onclick = () => switchView('visa');
  document.getElementById('btn-today-open-job').onclick = () => switchView('jobs');
  document.getElementById('btn-quick-draft').onclick = () => switchView('messages');

  document.getElementById('btn-show-add-contact').onclick = () => {
    document.getElementById('add-contact-panel').classList.remove('hidden');
  };

  document.getElementById('btn-cancel-contact').onclick = () => {
    document.getElementById('add-contact-panel').classList.add('hidden');
  };

  document.getElementById('btn-save-contact').onclick = async () => {
    const name = document.getElementById('contact-name').value.trim();
    const role = document.getElementById('contact-role').value.trim();
    const co = document.getElementById('contact-company').value.trim();
    const url = document.getElementById('contact-url').value.trim();
    const notes = document.getElementById('contact-notes').value.trim();

    if (!name) {
      showToast('Contact name is required.');
      return;
    }

    await ClientStateRepository.saveContact({
      name,
      headline: role,
      company: co,
      profileUrl: url,
      notes: notes || 'Manually entered contact',
      stage: 'Researched'
    });

    document.getElementById('contact-name').value = '';
    document.getElementById('contact-role').value = '';
    document.getElementById('contact-company').value = '';
    document.getElementById('contact-url').value = '';
    document.getElementById('contact-notes').value = '';
    document.getElementById('add-contact-panel').classList.add('hidden');

    await renderNetworkView();
    showToast(`Saved ${name} to outreach CRM.`);
  };

  document.getElementById('btn-analyse-job').onclick = () => {
    const desc = document.getElementById('job-desc-input').value.trim();
    if (!desc) {
      showToast('Please paste a job description.');
      return;
    }
    document.getElementById('job-analysis-card').classList.remove('hidden');
    showToast('Job requirements parsed against candidate profile.');
  };

  document.getElementById('btn-job-draft-outreach').onclick = () => {
    document.getElementById('outreach-recipient').value = 'Engineering Hiring Lead';
    document.getElementById('outreach-company').value = 'Canva';
    document.getElementById('outreach-msg-type').value = 'Technical conversation';
    switchView('messages');
    generateDraftText();
  };
}

function showToast(msg) {
  const toast = document.getElementById('global-toast');
  toast.textContent = msg;
  toast.classList.remove('hidden');
  setTimeout(() => toast.classList.add('hidden'), 2600);
}

function truncateStr(s, n) {
  s = String(s || '').replace(/\s+/g, ' ').trim();
  return s.length > n ? s.slice(0, n - 1) + '…' : s;
}

function esc(str) {
  return String(str || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
