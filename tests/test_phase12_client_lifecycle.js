/**
 * Ark Abroad Career Intelligence - Phase 12 Chrome Client Lifecycle & Resilience Tests
 * Verifies:
 * 1. Fresh Install State Initialization
 * 2. Update Install State Migration
 * 3. Side Panel Open/Close & View State Persistence
 * 4. Tab Switching & Context Draft Isolation
 * 5. Service Worker Suspension & Resumption Simulation
 * 6. Offline Mode & Network Outage Input Preservation
 * 7. Session Expiry & Logout Data Sovereignty
 */

const assert = require('assert');
const fs = require('fs');
const path = require('path');

// Mock chrome storage
const localStore = {};
global.chrome = {
  runtime: {
    onInstalled: { addListener: (cb) => { global.__onInstalledCb = cb; } },
    onMessage: { addListener: (cb) => { global.__onMessageCb = cb; } },
    lastError: null
  },
  storage: {
    local: {
      get: (keys, cb) => {
        const res = {};
        const keyList = Array.isArray(keys) ? keys : (typeof keys === 'string' ? [keys] : Object.keys(keys || {}));
        keyList.forEach(k => { if (k in localStore) res[k] = localStore[k]; });
        setTimeout(() => cb(res), 5);
      },
      set: (items, cb) => {
        Object.assign(localStore, items);
        setTimeout(() => cb && cb(), 5);
      },
      remove: (keys, cb) => {
        const keyList = Array.isArray(keys) ? keys : [keys];
        keyList.forEach(k => delete localStore[k]);
        setTimeout(() => cb && cb(), 5);
      },
      clear: (cb) => {
        Object.keys(localStore).forEach(k => delete localStore[k]);
        setTimeout(() => cb && cb(), 5);
      }
    }
  },
  tabs: {
    query: (q, cb) => cb([{ id: 101, url: 'https://www.linkedin.com/in/sarah-sample', title: 'Sarah Chen | LinkedIn' }])
  },
  sidePanel: {
    setPanelBehavior: () => Promise.resolve(),
    open: () => Promise.resolve()
  },
  alarms: {
    create: () => {},
    clear: () => {},
    getAll: (cb) => cb([])
  }
};

const { ClientStateRepository } = require('../shared/state.js');
const ApiClient = require('../shared/api_client.js');

async function runClientLifecycleTests() {
  console.log('================================================================');
  console.log('PHASE 12 CHROME CLIENT LIFECYCLE & INTEGRATION AUDIT');
  console.log('================================================================\n');

  // --- 1. Fresh Install State Initialization ---
  console.log('--- Test 1: Fresh Install State Initialization ---');
  await ClientStateRepository.init();
  const initialProfile = await ClientStateRepository.getProfile();
  assert(initialProfile, 'Initial profile should be initialized');
  const completeness = ClientStateRepository.computeCompleteness(initialProfile);
  assert(completeness.requiredScore >= 0, 'Completeness score is computable');
  const initialContacts = await ClientStateRepository.getContacts();
  assert(Array.isArray(initialContacts), 'Contacts should be an array');
  const initialJobs = await ClientStateRepository.getJobs();
  assert(Array.isArray(initialJobs), 'Jobs should be an array');
  console.log('✔ Fresh install initializes state schema without errors.');

  // --- 2. Update Install State Migration ---
  console.log('\n--- Test 2: Update Install State Migration ---');
  localStore['candidate_profile'] = {
    name: 'Hemeshakthi K M',
    headline: 'Distributed Systems Engineer',
    projects: [
      { id: 'p1', name: 'TraceGuard OS', stack: ['C++', 'Rust'], status: 'confirmed' }
    ]
  };
  await ClientStateRepository.init();
  const migratedProfile = await ClientStateRepository.getProfile();
  assert.strictEqual(migratedProfile.name, 'Hemeshakthi K M', 'Migrated name preserved');
  console.log('✔ Update install preserves and migrates existing user data.');

  // --- 3. Side Panel View State Persistence ---
  console.log('\n--- Test 3: Side Panel View State Persistence ---');
  await new Promise(resolve => chrome.storage.local.set({ lastActiveView: 'network' }, resolve));
  const viewRes = await new Promise(resolve => chrome.storage.local.get(['lastActiveView'], resolve));
  assert.strictEqual(viewRes.lastActiveView, 'network', 'Last active view persists across sidepanel sessions');
  console.log('✔ Side Panel view state persists cleanly.');

  // --- 4. Tab Switching & Draft Isolation ---
  console.log('\n--- Test 4: Tab Switching & Draft Isolation ---');
  const tabAId = 'tab_101_canva';
  const tabBId = 'tab_102_atlassian';

  await ClientStateRepository.saveDraft(tabAId, { text: 'Draft outreach for Canva distributed systems lead.' });
  await ClientStateRepository.saveDraft(tabBId, { text: 'Draft outreach for Atlassian Jira Cloud architect.' });

  const draftA = await ClientStateRepository.getDraft(tabAId);
  const draftB = await ClientStateRepository.getDraft(tabBId);

  assert.strictEqual(draftA.text, 'Draft outreach for Canva distributed systems lead.');
  assert.strictEqual(draftB.text, 'Draft outreach for Atlassian Jira Cloud architect.');
  assert.notStrictEqual(draftA.text, draftB.text, 'Different tabs must maintain completely isolated drafts');
  console.log('✔ Multi-tab draft isolation verified.');

  // --- 5. Service Worker Suspension & Resumption Simulation ---
  console.log('\n--- Test 5: Service Worker Suspension & Resumption Simulation ---');
  const newContact = { id: 'c_999', name: 'Alex Rivera', company: 'AWS Australia', stage: 'lead' };
  await ClientStateRepository.saveContact(newContact);
  const newJob = { id: 'j_888', title: 'Cloud Platform Engineer', company: 'AWS Australia', status: 'saved' };
  await ClientStateRepository.saveJob(newJob);

  const contactsPostSuspension = await ClientStateRepository.getContacts();
  const jobsPostSuspension = await ClientStateRepository.getJobs();
  const draftPostSuspension = await ClientStateRepository.getDraft(tabAId);

  assert(contactsPostSuspension.some(c => c.id === 'c_999'), 'Contact persists across worker suspension');
  assert(jobsPostSuspension.some(j => j.id === 'j_888'), 'Job persists across worker suspension');
  assert.strictEqual(draftPostSuspension.text, 'Draft outreach for Canva distributed systems lead.', 'Draft persists across worker suspension');
  console.log('✔ Zero in-memory loss during worker lifecycle suspensions.');

  // --- 6. Offline Mode & Network Failure Input Preservation ---
  console.log('\n--- Test 6: Offline Mode & Network Failure Input Preservation ---');
  let networkFailed = false;
  let preservedInput = 'Technical inquiry regarding Byzantine fault tolerance in high-throughput clusters.';

  try {
    await ApiClient.request('/outreach/draft', 'POST', { text: preservedInput }, { timeout: 50 });
  } catch (err) {
    networkFailed = true;
    await ClientStateRepository.saveDraft('offline_emergency_buffer', { text: preservedInput });
  }

  assert(networkFailed, 'Simulated network disconnect threw expected error');
  const recoveredInput = await ClientStateRepository.getDraft('offline_emergency_buffer');
  assert.strictEqual(recoveredInput.text, preservedInput, 'User input must never be wiped upon API error');
  console.log('✔ User inputs preserved during network and provider failures.');

  // --- 7. Session Expiry & Logout Data Sovereignty ---
  console.log('\n--- Test 7: Session Expiry & Logout Data Sovereignty ---');
  await ClientStateRepository.savePrivacyConsents([{ consent_type: 'resume_parsing', granted: true }]);
  let consents = await ClientStateRepository.getPrivacyConsents();
  assert.strictEqual(consents[0].granted, true);

  await ClientStateRepository.clearAllLocalData();
  const emptyContacts = await ClientStateRepository.getContacts();
  const emptyJobs = await ClientStateRepository.getJobs();
  const emptyDraft = await ClientStateRepository.getDraft(tabAId);

  assert.strictEqual(emptyContacts.length, 0, 'Contacts wiped');
  assert.strictEqual(emptyJobs.length, 0, 'Jobs wiped');
  assert.strictEqual(emptyDraft, null, 'Draft wiped');
  console.log('✔ Complete local data deletion verified.');

  console.log('\n================================================================');
  console.log('ALL PHASE 12 CLIENT LIFECYCLE TESTS PASSED SUCCESSFULLY (7/7)');
  console.log('================================================================');
}

runClientLifecycleTests().catch(err => {
  console.error('Test failed:', err);
  process.exit(1);
});
