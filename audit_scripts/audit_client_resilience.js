/**
 * Audit Client State Resilience:
 * Verifies draft persistence across tab context keys, service worker restart simulation,
 * and confirms zero localStorage usage.
 */

const assert = require('assert');
const fs = require('fs');
const path = require('path');

// 1. Mock chrome.storage.local
const storageMock = {};
global.chrome = {
  storage: {
    local: {
      get: (keys, callback) => {
        let result = {};
        if (typeof keys === 'string') {
          result[keys] = storageMock[keys];
        } else if (Array.isArray(keys)) {
          keys.forEach(k => { result[k] = storageMock[k]; });
        } else if (keys === null || typeof keys === 'undefined') {
          result = { ...storageMock };
        } else {
          result = { ...storageMock };
        }
        if (callback) callback(result);
        return Promise.resolve(result);
      },
      set: (items, callback) => {
        Object.assign(storageMock, items);
        if (callback) callback();
        return Promise.resolve();
      },
      remove: (keys, callback) => {
        const kArr = Array.isArray(keys) ? keys : [keys];
        kArr.forEach(k => delete storageMock[k]);
        if (callback) callback();
        return Promise.resolve();
      }
    }
  }
};

const { ClientStateRepository } = require('../shared/state.js');

async function runResilienceAudit() {
  console.log('=== CLIENT RESILIENCE & TAB SWITCH AUDIT ===');

  await ClientStateRepository.init();

  // Test A: Multi-tab context drafts survive switching tabs
  const tabA_key = 'linkedin:profile:sarah-chen';
  const tabB_key = 'linkedin:profile:david-miller';

  await ClientStateRepository.saveDraft(tabA_key, {
    recipient: 'Sarah Chen',
    company: 'Atlassian',
    text: 'Draft for Sarah about TraceGuard OS',
    msgType: 'First Contact'
  });

  await ClientStateRepository.saveDraft(tabB_key, {
    recipient: 'David Miller',
    company: 'Canva',
    text: 'Draft for David about distributed consensus',
    msgType: 'Follow-up'
  });

  // Switch to Tab A and inspect
  const draftA = await ClientStateRepository.getDraft(tabA_key);
  assert.strictEqual(draftA.recipient, 'Sarah Chen');
  assert.strictEqual(draftA.text, 'Draft for Sarah about TraceGuard OS');
  console.log('✓ Tab A draft intact when active');

  // Switch to Tab B and inspect
  const draftB = await ClientStateRepository.getDraft(tabB_key);
  assert.strictEqual(draftB.recipient, 'David Miller');
  assert.strictEqual(draftB.text, 'Draft for David about distributed consensus');
  console.log('✓ Tab B draft intact when switching to Tab B');

  // Switch back to Tab A
  const draftA_again = await ClientStateRepository.getDraft(tabA_key);
  assert.strictEqual(draftA_again.text, 'Draft for Sarah about TraceGuard OS');
  console.log('✓ Tab A draft restored upon returning to Tab A');

  // Test B: Worker restart simulation (memory cleared, repository re-initialized from disk/storage)
  console.log('--- Simulating Service Worker / Sidepanel Restart ---');
  // Re-initialize ClientStateRepository as a fresh instance
  delete require.cache[require.resolve('../shared/state.js')];
  const reloadedRepo = require('../shared/state.js').ClientStateRepository;
  await reloadedRepo.init();

  const restoredDraftA = await reloadedRepo.getDraft(tabA_key);
  assert.strictEqual(restoredDraftA.text, 'Draft for Sarah about TraceGuard OS');
  const restoredDraftB = await reloadedRepo.getDraft(tabB_key);
  assert.strictEqual(restoredDraftB.text, 'Draft for David about distributed consensus');
  console.log('✓ All tab drafts survived worker restart simulation');

  // Test C: Profile & Projects survive restart
  const reloadedProfile = await reloadedRepo.getProfile();
  assert.strictEqual(reloadedProfile.name, 'Hemeshakthi K M');
  assert(reloadedProfile.projects.length >= 3, 'Projects survived restart');
  console.log(`✓ Profile and ${reloadedProfile.projects.length} projects survived worker restart simulation`);

  // Test D: Verify zero localStorage calls in sidepanel JS
  console.log('--- Scanning for localStorage usage ---');
  const sidepanelFiles = [
    path.join(__dirname, '..', 'sidepanel', 'app.js'),
    path.join(__dirname, '..', 'shared', 'state.js'),
    path.join(__dirname, '..', 'shared', 'api_client.js')
  ];

  for (const f of sidepanelFiles) {
    const content = fs.readFileSync(f, 'utf8');
    assert(!content.includes('localStorage.'), `FORBIDDEN: localStorage found in ${path.basename(f)}`);
  }
  console.log('✓ Zero localStorage calls across sidepanel and shared code (chrome.storage.local only)');

  console.log('\n[AUDIT PASS] All client resilience and tab switch tests passed.');
}

runResilienceAudit().catch(err => {
  console.error('\n[AUDIT FAIL] Resilience audit error:', err);
  process.exit(1);
});
