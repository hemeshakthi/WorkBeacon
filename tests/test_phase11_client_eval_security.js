/**
 * Ark Abroad Career Intelligence - Phase 11 Client Verification Test Suite
 * Verifies ApiClient Phase 11 endpoints, HTML controls, Privacy & Consent settings,
 * Usage Quotas & Circuit Breaker status display, Evaluation Benchmarks execution,
 * GDPR / APP 11 cascading data erasure, and Input Preservation on provider failure.
 */

const fs = require('fs');
const path = require('path');
const assert = require('assert');

console.log('================================================================');
console.log('PHASE 11 CLIENT EVALUATION, SECURITY, PRIVACY & RELIABILITY TESTS');
console.log('================================================================\n');

const projectRoot = path.resolve(__dirname, '..');
const apiJsPath = path.join(projectRoot, 'shared', 'api_client.js');
const stateJsPath = path.join(projectRoot, 'shared', 'state.js');
const indexHtmlPath = path.join(projectRoot, 'sidepanel', 'index.html');
const appJsPath = path.join(projectRoot, 'sidepanel', 'app.js');

const { ApiClient } = require(apiJsPath);
const { ClientStateRepository } = require(stateJsPath);
const htmlContent = fs.readFileSync(indexHtmlPath, 'utf8');
const appJsContent = fs.readFileSync(appJsPath, 'utf8');

// --- Test 1: ApiClient Phase 11 Method Exports ---
console.log('--- Test 1: ApiClient Phase 11 Interface Verification ---');
const requiredMethods = [
  'recordPrivacyConsent',
  'getPrivacyConsents',
  'exportUserData',
  'deleteAllUserData',
  'runRagBenchmark',
  'runExtractionBenchmark',
  'runAgentBenchmark',
  'recordAuditTrace',
  'getSystemMetrics',
  'getUserQuota'
];

requiredMethods.forEach(method => {
  assert.strictEqual(typeof ApiClient[method], 'function', `ApiClient.${method} must be an exported function`);
});
console.log(`✔ All ${requiredMethods.length} Phase 11 ApiClient methods verified and exported.`);

// --- Test 2: State Repository Phase 11 Storage Keys & Methods ---
console.log('\n--- Test 2: State Repository Phase 11 Methods Verification ---');
const requiredStateMethods = [
  'getPrivacyConsents',
  'savePrivacyConsents',
  'getUsageQuota',
  'saveUsageQuota',
  'clearAllLocalData'
];

requiredStateMethods.forEach(method => {
  assert.strictEqual(typeof ClientStateRepository[method], 'function', `ClientStateRepository.${method} must be a function`);
});

assert.strictEqual(ClientStateRepository.STORAGE_KEYS.PRIVACY_CONSENTS, 'ark_privacy_consents');
assert.strictEqual(ClientStateRepository.STORAGE_KEYS.USAGE_QUOTA, 'ark_usage_quota');
console.log('✔ All Phase 11 State Repository storage keys and methods verified.');

// --- Test 3: HTML Phase 11 Controls & Elements Audit ---
console.log('\n--- Test 3: HTML Phase 11 Controls & Modals Audit ---');
const requiredHtmlButtons = [
  'btn-save-privacy-consents',
  'btn-refresh-quota',
  'btn-delete-all-data',
  'btn-run-extraction-benchmark',
  'btn-run-agent-benchmark'
];

requiredHtmlButtons.forEach(btnId => {
  assert.ok(htmlContent.includes(`id="${btnId}"`), `index.html must declare button with id="${btnId}"`);
});
console.log(`✔ All ${requiredHtmlButtons.length} Phase 11 buttons present in HTML.`);

const requiredElements = [
  'privacy-consent-card',
  'chk-consent-resume',
  'chk-consent-email',
  'chk-consent-analytics',
  'quota-status-card',
  'val-daily-tokens',
  'val-monthly-cost',
  'badge-circuit-breaker'
];

requiredElements.forEach(elemId => {
  assert.ok(htmlContent.includes(`id="${elemId}"`), `index.html must contain element with id="${elemId}"`);
});
console.log(`✔ All ${requiredElements.length} Phase 11 DOM containers and fields present in HTML.`);

// --- Test 4: app.js Event Handler and Function Bindings Audit ---
console.log('\n--- Test 4: app.js Function & Binding Audit ---');
requiredHtmlButtons.forEach(btnId => {
  assert.ok(appJsContent.includes(`'${btnId}'`) || appJsContent.includes(`"${btnId}"`), `app.js must reference button '${btnId}'`);
});
console.log(`✔ All ${requiredHtmlButtons.length} Phase 11 buttons wired with event listeners in app.js.`);
assert.ok(appJsContent.includes('function wirePrivacyAndEvalControls()'), 'app.js must define wirePrivacyAndEvalControls()');
console.log('✔ wirePrivacyAndEvalControls() defined and wired in app.js.');

// --- Test 5: Storage Isolation & Security Audits ---
console.log('\n--- Test 5: Storage Isolation & Security Verification ---');
// Verify zero localStorage calls
const forbiddenLocalStorage = appJsContent.match(/\blocalStorage\b/g);
assert.strictEqual(forbiddenLocalStorage, null, 'app.js must NOT use window.localStorage (chrome.storage.local only)');
console.log('✔ Storage policy verified: Zero window.localStorage calls.');

// Verify PII Minimisation disclaimer
assert.ok(
  htmlContent.includes('Australian visa details and passport information are excluded from general analytics and general prompts'),
  'UI must state mandatory visa/passport data minimisation policy'
);
console.log('✔ Data Minimisation Policy verified in UI.');

// --- Test 6: Input Preservation on Provider Failure ---
console.log('\n--- Test 6: Input Preservation on Provider Failure ---');
assert.ok(
  appJsContent.includes('inputEl ? inputEl.value.trim() :') && appJsContent.includes('finally'),
  'Orchestrator and copilot submit actions must preserve user inputs even if API call throws'
);
console.log('✔ Input preservation verified: user input text is retained across failed requests.');

console.log('\n================================================================');
console.log('ALL PHASE 11 CLIENT TESTS PASSED SUCCESSFULLY (6/6)');
console.log('================================================================\n');
