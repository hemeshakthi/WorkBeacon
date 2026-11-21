/**
 * Ark Abroad Career Intelligence - Phase 7 Client Verification Test Suite
 * Verifies ApiClient Phase 7 endpoints, HTML control presence, privacy boundaries,
 * and DOM ID consistency for Company Research and Network CRM.
 */

const fs = require('fs');
const path = require('path');
const assert = require('assert');

console.log('================================================================');
console.log('PHASE 7 CLIENT COMPANY RESEARCH & NETWORK CRM TESTS');
console.log('================================================================\n');

const projectRoot = path.resolve(__dirname, '..');
const apiJsPath = path.join(projectRoot, 'shared', 'api_client.js');
const indexHtmlPath = path.join(projectRoot, 'sidepanel', 'index.html');
const appJsPath = path.join(projectRoot, 'sidepanel', 'app.js');

const { ApiClient } = require(apiJsPath);
const htmlContent = fs.readFileSync(indexHtmlPath, 'utf8');
const appJsContent = fs.readFileSync(appJsPath, 'utf8');

// --- Test 1: ApiClient Phase 7 Method Exports ---
console.log('--- Test 1: ApiClient Interface Verification ---');
const requiredMethods = [
  'startCompanyResearch',
  'getCompanyResearchTask',
  'listCompanies',
  'getCompany',
  'getCompanyByDomain',
  'listContacts',
  'getContact',
  'createContact',
  'updateContact',
  'updateContactStage',
  'researchContact',
  'getWhyThisContact',
  'linkContactJob',
  'linkContactProject',
  'addContactNote',
  'markContactReplied',
  'toggleContactDnc',
  'archiveContact',
  'recordWarmIntro',
  'mergeDuplicateContacts',
  'deleteContact',
  'exportContacts'
];

requiredMethods.forEach(method => {
  assert.strictEqual(typeof ApiClient[method], 'function', `ApiClient.${method} must be an exported function`);
});
console.log(`✔ All ${requiredMethods.length} Phase 7 ApiClient methods verified and exported.`);

// --- Test 2: HTML Phase 7 Controls and Modals ---
console.log('\n--- Test 2: HTML Phase 7 Elements & Modals Audit ---');
const requiredHtmlButtons = [
  'btn-job-research-company',
  'btn-network-research-company',
  'btn-network-merge-dialog',
  'btn-export-network',
  'btn-close-why-modal',
  'btn-close-contact-research-modal',
  'btn-confirm-merge-contacts',
  'btn-cancel-merge-contacts',
  'btn-save-warm-intro',
  'btn-cancel-warm-intro',
  'btn-start-company-research-task',
  'btn-close-company-research-modal'
];

requiredHtmlButtons.forEach(id => {
  assert(htmlContent.includes(`id="${id}"`), `HTML must contain button with id="${id}"`);
});
console.log(`✔ Verified all ${requiredHtmlButtons.length} Phase 7 buttons declared in index.html.`);

const requiredModals = [
  'contact-why-modal',
  'contact-research-modal',
  'network-merge-modal',
  'contact-warm-intro-modal',
  'network-company-research-modal',
  'job-company-progress-card'
];

requiredModals.forEach(id => {
  assert(htmlContent.includes(`id="${id}"`), `HTML must contain container with id="${id}"`);
});
console.log(`✔ Verified all ${requiredModals.length} Phase 7 modal and progress containers exist.`);

// --- Test 3: Anti-Scraping & Platform Boundaries ---
console.log('\n--- Test 3: Privacy & Anti-Scraping Boundary Audit ---');
assert(!appJsContent.includes('document.querySelector(".pv-top-card') &&
       !appJsContent.includes('document.querySelector(".artdeco-button'),
  'Forbidden LinkedIn DOM scraping selectors must not exist in app.js');

assert(htmlContent.includes('No opaque network score is calculated'),
  'Why this contact disclaimer must explicitly state no opaque score');

assert(htmlContent.includes('In accordance with Ark privacy policy, no hiring authority'),
  'Contact research safety notice must explicitly disclaim private inference');

console.log('✔ Privacy and anti-scraping boundaries verified.');

// --- Test 4: View & Helper Functions in app.js ---
console.log('\n--- Test 4: app.js Handlers & View Functions ---');
assert(appJsContent.includes('function renderWhyThisContactModal'), 'renderWhyThisContactModal must be declared');
assert(appJsContent.includes('function renderContactResearchModal'), 'renderContactResearchModal must be declared');
assert(appJsContent.includes('function renderCompanyReportHTML'), 'renderCompanyReportHTML must be declared');
assert(appJsContent.includes('btn-job-research-company'), 'btn-job-research-company handler must be present');
assert(appJsContent.includes('btn-start-company-research-task'), 'btn-start-company-research-task handler must be present');
assert(appJsContent.includes('btn-confirm-merge-contacts'), 'btn-confirm-merge-contacts handler must be present');
console.log('✔ All Phase 7 view functions and event handlers verified in app.js.');

console.log('\n================================================================');
console.log('ALL PHASE 7 CLIENT TESTS PASSED SUCCESSFULLY');
console.log('================================================================');
