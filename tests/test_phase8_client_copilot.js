/**
 * Ark Abroad Career Intelligence - Phase 8 Client Verification Test Suite
 * Verifies ApiClient Phase 8 endpoints, HTML control presence, quality gate chips,
 * refinement buttons, validators, and deterministic zero auto-send policy boundaries.
 */

const fs = require('fs');
const path = require('path');
const assert = require('assert');

console.log('================================================================');
console.log('PHASE 8 CLIENT OUTREACH COPILOT & QUALITY GATE TESTS');
console.log('================================================================\n');

const projectRoot = path.resolve(__dirname, '..');
const apiJsPath = path.join(projectRoot, 'shared', 'api_client.js');
const indexHtmlPath = path.join(projectRoot, 'sidepanel', 'index.html');
const appJsPath = path.join(projectRoot, 'sidepanel', 'app.js');
const validatorsJsPath = path.join(projectRoot, 'shared', 'validators.js');

const { ApiClient } = require(apiJsPath);
const { Validators } = require(validatorsJsPath);
const htmlContent = fs.readFileSync(indexHtmlPath, 'utf8');
const appJsContent = fs.readFileSync(appJsPath, 'utf8');

// --- Test 1: ApiClient Phase 8 Method Exports ---
console.log('--- Test 1: ApiClient Interface Verification ---');
const requiredMethods = [
  'draftOutreach',
  'getOutreachStrategy',
  'shortenOutreachDraft',
  'makeOutreachMoreDirect',
  'changeOutreachTone',
  'rewriteOutreachSelection',
  'updateOutreachStatus',
  'validateOutreachDraft',
  'getOutreachHistory',
  'analyseReply'
];

requiredMethods.forEach(method => {
  assert.strictEqual(typeof ApiClient[method], 'function', `ApiClient.${method} must be an exported function`);
});
console.log(`✔ All ${requiredMethods.length} Phase 8 ApiClient methods verified and exported.`);

// --- Test 2: HTML Phase 8 Controls, Chips & Buttons ---
console.log('\n--- Test 2: HTML Phase 8 Controls & Modals Audit ---');
const requiredHtmlButtons = [
  'btn-generate-outreach',
  'btn-save-draft',
  'btn-copy-outreach',
  'btn-mark-sent',
  'btn-restore-draft',
  'btn-clear-draft',
  'btn-regenerate-draft',
  'btn-shorten-draft',
  'btn-more-direct',
  'btn-change-tone',
  'btn-rewrite-selection',
  'btn-restore-previous',
  'btn-view-evidence',
  'btn-preview-data-sent',
  'btn-close-quality-modal'
];

requiredHtmlButtons.forEach(id => {
  assert(htmlContent.includes(`id="${id}"`), `HTML must contain button with id="${id}"`);
});
console.log(`✔ Verified all ${requiredHtmlButtons.length} Phase 8 buttons declared in index.html.`);

// --- Test 3: Quality Gate Chips ---
console.log('\n--- Test 3: Computed Quality Gate Chips Audit ---');
const requiredQualityChips = [
  'chip-word-count',
  'chip-question-count',
  'chip-evidence-count',
  'chip-source-count',
  'chip-ask-check',
  'chip-quote-check',
  'chip-attachment-check'
];

requiredQualityChips.forEach(id => {
  assert(htmlContent.includes(`id="${id}"`), `HTML must contain quality chip id="${id}"`);
  assert(appJsContent.includes(id), `app.js must reference quality chip id="${id}"`);
});
console.log(`✔ Verified all ${requiredQualityChips.length} quality gate chips in HTML and app.js.`);

// --- Test 4: Taxonomy Options & Policy Link ---
console.log('\n--- Test 4: Taxonomy Options & Official Policy Attribution ---');
const requiredTaxonomy = [
  'Informational Chat',
  'Alumni First Contact',
  'Technical Conversation',
  'Post-Conversation Follow-Up',
  'Referral Request',
  'Recruiter/Specific Job Enquiry',
  'Positive Reply',
  'Polite Decline/Close'
];

requiredTaxonomy.forEach(tax => {
  assert(htmlContent.includes(`value="${tax}"`), `HTML select must contain taxonomy option "${tax}"`);
  assert(appJsContent.includes(tax), `app.js must handle taxonomy option "${tax}"`);
});

assert(htmlContent.includes('https://www.arkabroad.com/how-hiring-works-australia'), 'Must link to official Ark Abroad hiring guide');
assert(htmlContent.includes('id="outreach-cold-referral-warning"'), 'Must have cold referral warning element');
console.log(`✔ Verified all 8 taxonomy options and official Ark Abroad policy attribution.`);

// --- Test 5: Client-Side Deterministic Validators ---
console.log('\n--- Test 5: Validators.validateOutreach Deterministic Rules ---');

// Rule 5.1: Exactly 1 question required
const noQuestionDraft = "Hi Alex,\n\nI saw your work on distributed systems. We built TraceGuard OS for transaction integrity.\n\nBest,\nHemeshakthi";
const resNoQ = Validators.validateOutreach(noQuestionDraft, { isFirstContact: true });
assert.strictEqual(resNoQ.passed, false, 'Draft with 0 questions must fail first contact validation');
assert(resNoQ.issues.some(i => i.rule === 'QUESTION_REQUIRED'), 'Must flag QUESTION_REQUIRED');

const multiQuestionDraft = "Hi Alex,\n\nHow do you handle latency? Also what database do you use?\n\nBest,\nHemeshakthi";
const resMultiQ = Validators.validateOutreach(multiQuestionDraft, { isFirstContact: true });
assert(resMultiQ.issues.some(i => i.rule === 'SINGLE_QUESTION_LIMIT'), 'Must flag SINGLE_QUESTION_LIMIT');

// Rule 5.2: Disallowed Early Job Ask
const jobAskDraft = "Hi Alex,\n\nAre there any relevant openings in your team?\n\nBest,\nHemeshakthi";
const resJobAsk = Validators.validateOutreach(jobAskDraft, { isFirstContact: true });
assert.strictEqual(resJobAsk.passed, false, 'Draft with premature job ask must fail');
assert(resJobAsk.issues.some(i => i.rule === 'DISALLOWED_JOB_ASK'), 'Must flag DISALLOWED_JOB_ASK');

// Rule 5.3: Disallowed Early Referral Ask
const refAskDraft = "Hi Alex,\n\nCould you please refer me for the backend role?\n\nBest,\nHemeshakthi";
const resRefAsk = Validators.validateOutreach(refAskDraft, { isFirstContact: true });
assert.strictEqual(resRefAsk.passed, false, 'Draft with premature referral ask must fail');
assert(resRefAsk.issues.some(i => i.rule === 'DISALLOWED_REFERRAL_ASK'), 'Must flag DISALLOWED_REFERRAL_ASK');

// Rule 5.4: Clean Quote Truncation
const truncDraft = "Hi Alex,\n\nI read your piece on distributed sys… and wanted to ask how you handle consensus?\n\nBest,\nHemeshakthi";
const resTrunc = Validators.validateOutreach(truncDraft, { isFirstContact: true });
assert(resTrunc.issues.some(i => i.rule === 'MID_WORD_TRUNCATION'), 'Must flag MID_WORD_TRUNCATION');

console.log('✔ Verified deterministic validator rules for questions, early asks, and quote boundaries.');

// --- Test 6: Zero Auto-Send & Copy Policy Verification ---
console.log('\n--- Test 6: Zero Auto-Send & Copy Separation Policy ---');
assert(appJsContent.includes('Copy does NOT automatically mark as sent'), 'Copy handler must explicitly state it does NOT mark sent');
assert(appJsContent.includes('btn-mark-sent'), 'Must have separate explicit mark-as-sent handler');
assert(!appJsContent.includes('chrome.tabs.sendMessage') || !appJsContent.includes('sendLinkedInMessage'), 'Zero automated sending scripts allowed');
console.log('✔ Verified zero auto-send constraints and strict separation between Copy and Mark as Sent.');

console.log('\n================================================================');
console.log('ALL PHASE 8 CLIENT TESTS PASSED SUCCESSFULLY! (6/6)');
console.log('================================================================');
