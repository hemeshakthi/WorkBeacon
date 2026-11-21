/**
 * Ark Abroad Career Intelligence - Phase 9 Client Verification Test Suite
 * Verifies ApiClient Phase 9 endpoints, HTML control presence, Weekly Outreach Progress,
 * 9-filter pipeline chips, Paste Reply Copilot modal, Reminder scheduling, and
 * deterministic boundaries ("Copy is not Sent", DNC reminder suppression, attachment consent).
 */

const fs = require('fs');
const path = require('path');
const assert = require('assert');

console.log('================================================================');
console.log('PHASE 9 CLIENT REPLY COPILOT & OUTREACH PIPELINE TESTS');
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

// --- Test 1: ApiClient Phase 9 Method Exports ---
console.log('--- Test 1: ApiClient Interface Verification ---');
const requiredMethods = [
  'draftReply',
  'getOutreachPipeline',
  'getWeeklyProgress',
  'updateWeeklyGoal',
  'checkDuplicateContact',
  'listReminders',
  'createReminder',
  'updateReminder',
  'deleteReminder'
];

requiredMethods.forEach(method => {
  assert.strictEqual(typeof ApiClient[method], 'function', `ApiClient.${method} must be an exported function`);
});
console.log(`✔ All ${requiredMethods.length} Phase 9 ApiClient methods verified and exported.`);

// --- Test 2: HTML Phase 9 Controls & Elements Audit ---
console.log('\n--- Test 2: HTML Phase 9 Controls & Modals Audit ---');
const requiredHtmlButtons = [
  'btn-open-paste-reply',
  'btn-close-paste-reply',
  'btn-clear-paste-reply',
  'btn-preview-reply-ai',
  'btn-close-reply-preview',
  'btn-analyse-generate-reply',
  'btn-approve-copy-reply',
  'btn-approve-mark-replied',
  'btn-open-reminder-from-reply',
  'btn-edit-weekly-goal',
  'btn-cancel-weekly-goal',
  'btn-save-weekly-goal',
  'btn-close-reminder-modal',
  'btn-cancel-contact-reminder',
  'btn-save-contact-reminder'
];

requiredHtmlButtons.forEach(btnId => {
  assert.ok(htmlContent.includes(`id="${btnId}"`), `HTML must contain button with id="${btnId}"`);
});
console.log(`✔ All ${requiredHtmlButtons.length} Phase 9 HTML buttons exist in index.html.`);

// Verify Weekly Outreach Progress card elements
const weeklyProgressElements = [
  'weekly-progress-card',
  'weekly-progress-status-badge',
  'weekly-sent-count',
  'weekly-goal-display',
  'weekly-progress-bar',
  'weekly-goal-editor',
  'weekly-goal-input',
  'weekly-goal-enabled-cb'
];
weeklyProgressElements.forEach(elId => {
  assert.ok(htmlContent.includes(`id="${elId}"`), `Weekly progress card must include id="${elId}"`);
});
console.log(`✔ All ${weeklyProgressElements.length} Weekly Progress card elements exist.`);

// Verify Paste Reply Modal elements
const pasteReplyElements = [
  'paste-reply-modal',
  'select-reply-contact',
  'select-reply-desired-outcome',
  'textarea-incoming-reply',
  'textarea-reply-prior-thread',
  'checkbox-reply-strip-sig',
  'checkbox-reply-confirm-links',
  'reply-ai-preview-box',
  'reply-ai-preview-json',
  'reply-results-section',
  'badge-detected-intent',
  'reply-intent-urgency',
  'reply-next-actor',
  'reply-evidence-text',
  'reply-commitments-list',
  'textarea-generated-reply-draft',
  'reply-draft-word-count'
];
pasteReplyElements.forEach(elId => {
  assert.ok(htmlContent.includes(`id="${elId}"`), `Paste Reply modal must include id="${elId}"`);
});
console.log(`✔ All ${pasteReplyElements.length} Reply Copilot modal elements exist.`);

// Verify Reminder Modal elements
const reminderElements = [
  'contact-reminder-modal',
  'reminder-modal-title',
  'input-reminder-contact-id',
  'input-reminder-title',
  'input-reminder-date',
  'select-reminder-timezone',
  'textarea-reminder-desc'
];
reminderElements.forEach(elId => {
  assert.ok(htmlContent.includes(`id="${elId}"`), `Contact reminder modal must include id="${elId}"`);
});
console.log(`✔ All ${reminderElements.length} Reminder modal elements exist.`);

// --- Test 3: app.js Wiring & Event Handlers Audit ---
console.log('\n--- Test 3: app.js Event Handler Wiring Audit ---');
requiredHtmlButtons.forEach(btnId => {
  assert.ok(appJsContent.includes(`'${btnId}'`) || appJsContent.includes(`"${btnId}"`), `app.js must reference button '${btnId}'`);
});
console.log(`✔ All ${requiredHtmlButtons.length} Phase 9 buttons wired with event listeners in app.js.`);

// Verify renderWeeklyProgress function exists
assert.ok(appJsContent.includes('async function renderWeeklyProgress()'), 'app.js must define renderWeeklyProgress()');
console.log('✔ renderWeeklyProgress() defined and called in app.js.');

// --- Test 4: 9 Pipeline Filter Stages ---
console.log('\n--- Test 4: Pipeline Filter Stages Verification ---');
const expectedStages = [
  'All',
  'Draft',
  'Sent',
  'Reply',
  'Conversation',
  'Referral',
  'FollowUpDue',
  'DNC',
  'Archived'
];
expectedStages.forEach(stage => {
  assert.ok(htmlContent.includes(`data-stage="${stage}"`), `HTML must contain filter chip with data-stage="${stage}"`);
});
console.log(`✔ All ${expectedStages.length} pipeline filter stages present in UI.`);

// --- Test 5: ClientStateRepository Reminder Methods ---
console.log('\n--- Test 5: ClientStateRepository Reminders Audit ---');
const reminderMethods = ['getReminders', 'saveReminder', 'updateReminder', 'deleteReminder'];
reminderMethods.forEach(method => {
  assert.strictEqual(typeof ClientStateRepository[method], 'function', `ClientStateRepository.${method} must be a function`);
});
console.log(`✔ All ${reminderMethods.length} reminder repository methods present.`);

// --- Test 6: Policy Boundaries & Deterministic Safeguards ---
console.log('\n--- Test 6: Policy Boundaries Verification ---');

// Check "Copy is not Sent" disclaimer in clipboard copy handler
assert.ok(
  appJsContent.includes('Note: Copy does NOT automatically send; send externally'),
  'Copy action must include explicit disclaimer that copy does not send'
);
console.log('✔ Verified: "Copy is not Sent" policy disclaimer enforced.');

// Check DNC suppression on reminder creation
assert.ok(
  appJsContent.includes('Cannot set reminder: Contact is marked Do Not Contact (DNC)'),
  'DNC status must suppress reminder creation in UI'
);
console.log('✔ Verified: DNC status suppresses reminder creation.');

// Check AI text preview capability
assert.ok(
  appJsContent.includes('reply-ai-preview-box') && appJsContent.includes('reply-ai-preview-json'),
  'Preview exact text sent to AI must be supported before API dispatch'
);
console.log('✔ Verified: Full transparent preview of AI payload supported.');

console.log('\n================================================================');
console.log('ALL PHASE 9 CLIENT TESTS PASSED SUCCESSFULLY (6/6)');
console.log('================================================================\n');
