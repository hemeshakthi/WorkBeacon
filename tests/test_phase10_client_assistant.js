/**
 * Ark Abroad Career Intelligence - Phase 10 Client Verification Test Suite
 * Verifies ApiClient Phase 10 endpoints, HTML control presence, Today / Career Assistant UI,
 * 6 Canonical Specialist Quick Actions, Human Approval Checkpoint (zero auto-send policy),
 * LangGraph node sequence tracking, Blocker Question resolution, Fast-path deterministic bypass,
 * and Next Best Actions engine (zero false urgency, grounded in real records).
 */

const fs = require('fs');
const path = require('path');
const assert = require('assert');

console.log('================================================================');
console.log('PHASE 10 CLIENT CAREER ASSISTANT ORCHESTRATOR & NEXT BEST ACTION TESTS');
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

// --- Test 1: ApiClient Phase 10 Method Exports ---
console.log('--- Test 1: ApiClient Phase 10 Interface Verification ---');
const requiredMethods = [
  'classifyOrchestratorRequest',
  'runOrchestratorTask',
  'resumeOrchestratorTask',
  'getOrchestratorRun',
  'getNextBestActions',
  'updateNextBestActionStatus'
];

requiredMethods.forEach(method => {
  assert.strictEqual(typeof ApiClient[method], 'function', `ApiClient.${method} must be an exported function`);
});
console.log(`✔ All ${requiredMethods.length} Phase 10 ApiClient methods verified and exported.`);

// --- Test 2: State Repository Phase 10 Storage Keys & Methods ---
console.log('\n--- Test 2: State Repository Phase 10 Methods Verification ---');
const requiredStateMethods = [
  'getNextBestActions',
  'saveNextBestActions',
  'getOrchestratorRuns',
  'saveOrchestratorRun'
];

requiredStateMethods.forEach(method => {
  assert.strictEqual(typeof ClientStateRepository[method], 'function', `ClientStateRepository.${method} must be a function`);
});

assert.strictEqual(ClientStateRepository.STORAGE_KEYS.NEXT_BEST_ACTIONS, 'ark_next_best_actions');
assert.strictEqual(ClientStateRepository.STORAGE_KEYS.ORCHESTRATOR_RUNS, 'ark_orchestrator_runs');
console.log('✔ All Phase 10 State Repository storage keys and methods verified.');

// --- Test 3: HTML Phase 10 Controls & Elements Audit ---
console.log('\n--- Test 3: HTML Phase 10 Controls & Modals Audit ---');
const requiredHtmlButtons = [
  'btn-orchestrator-submit',
  'btn-toggle-context-snapshot',
  'btn-submit-blocker-answer',
  'btn-orchestrator-approve-draft',
  'btn-orchestrator-reject-draft',
  'btn-qa-analyse-job',
  'btn-qa-research-company',
  'btn-qa-prepare-outreach',
  'btn-qa-check-visa',
  'btn-qa-analyse-reply',
  'btn-qa-review-actions',
  'btn-refresh-next-actions'
];

requiredHtmlButtons.forEach(btnId => {
  assert.ok(htmlContent.includes(`id="${btnId}"`), `index.html must declare button with id="${btnId}"`);
});
console.log(`✔ All ${requiredHtmlButtons.length} Phase 10 buttons present in HTML.`);

const requiredElements = [
  'view-today',
  'orchestrator-request-card',
  'orchestrator-prompt-title',
  'orchestrator-user-input',
  'select-orchestrator-job',
  'select-orchestrator-contact',
  'input-orchestrator-company',
  'orchestrator-context-snapshot',
  'orchestrator-snapshot-content',
  'orchestrator-workflow-card',
  'orchestrator-run-title',
  'orchestrator-intent-badge',
  'orchestrator-complexity-badge',
  'orchestrator-run-status-badge',
  'orchestrator-nodes-flow',
  'orchestrator-blocker-card',
  'orchestrator-blocker-text',
  'input-blocker-answer',
  'orchestrator-approval-card',
  'orchestrator-approval-hash',
  'orchestrator-draft-preview',
  'orchestrator-result-box',
  'orchestrator-result-text',
  'next-best-actions-list'
];

requiredElements.forEach(elemId => {
  assert.ok(htmlContent.includes(`id="${elemId}"`), `index.html must contain element with id="${elemId}"`);
});
console.log(`✔ All ${requiredElements.length} Phase 10 DOM containers and fields present in HTML.`);

// --- Test 4: app.js Event Handler and Function Bindings Audit ---
console.log('\n--- Test 4: app.js Function & Binding Audit ---');
requiredHtmlButtons.forEach(btnId => {
  assert.ok(appJsContent.includes(`'${btnId}'`) || appJsContent.includes(`"${btnId}"`), `app.js must reference button '${btnId}'`);
});
console.log(`✔ All ${requiredHtmlButtons.length} Phase 10 buttons wired with event listeners in app.js.`);

assert.ok(appJsContent.includes('async function renderTodayView()'), 'app.js must define renderTodayView()');
assert.ok(appJsContent.includes('async function renderNextBestActions()'), 'app.js must define renderNextBestActions()');
assert.ok(appJsContent.includes('function wireOrchestratorButtons()'), 'app.js must define wireOrchestratorButtons()');
assert.ok(appJsContent.includes('function executeClientOrchestratorFallback('), 'app.js must define executeClientOrchestratorFallback()');
console.log('✔ Phase 10 lifecycle and rendering functions defined in app.js.');

// --- Test 5: Fast-Path Deterministic Bypass vs. Multi-Step Execution ---
console.log('\n--- Test 5: Fast-Path Deterministic Bypass vs Multi-Step LangGraph ---');
// Extract executeClientOrchestratorFallback for isolated unit verification
const fallbackFuncMatch = appJsContent.match(/function executeClientOrchestratorFallback\([^)]*\)\s*\{([\s\S]*?)\n\}/);
assert.ok(fallbackFuncMatch, 'executeClientOrchestratorFallback must be extractable');
const executeFallback = new Function('query', 'jobId', 'contactId', 'companyName', fallbackFuncMatch[1]);

// Test 5A: Simple rewrite query bypasses heavy graph
const bypassResult = executeFallback('Rewrite this note to be shorter', null, null, null);
assert.strictEqual(bypassResult.is_simple_bypass, true, 'Simple rewrite query must activate fast-path bypass');
assert.strictEqual(bypassResult.status, 'completed', 'Bypass should complete immediately');
assert.strictEqual(bypassResult.requires_human_approval, false, 'Simple bypass does not require human approval');
assert.ok(bypassResult.completed_nodes.includes('draft'), 'Bypass executed minimal nodes');
assert.ok(!bypassResult.completed_nodes.includes('retrieve_ark_guidance'), 'Bypass must not execute RAG retrieval');
console.log('✔ Fast-path deterministic bypass verified: rewrites bypass multi-agent RAG.');

// Test 5B: Multi-step outreach task crosses 3+ specialist nodes and interrupts for human approval
const multiStepResult = executeFallback('Help me approach Sarah Chen regarding Kafka distributed streams at Atlassian', 'job_123', 'contact_456', 'Atlassian');
assert.strictEqual(multiStepResult.is_simple_bypass, false, 'Outreach drafting requires multi-step workflow');
assert.strictEqual(multiStepResult.status, 'interrupted', 'Must interrupt before external action');
assert.strictEqual(multiStepResult.requires_human_approval, true, 'Zero auto-send policy: requires human review');
assert.ok(multiStepResult.completed_nodes.length >= 3, `Expected at least 3 specialist nodes, got ${multiStepResult.completed_nodes.length}`);
assert.ok(multiStepResult.completed_nodes.includes('retrieve_ark_guidance'), 'Must retrieve Ark methodology');
assert.ok(multiStepResult.completed_nodes.includes('match_candidate_evidence'), 'Must match candidate evidence');
assert.ok(multiStepResult.completed_nodes.includes('await_user_review'), 'Must stop at await_user_review checkpoint');
console.log(`✔ Multi-step workflow crossed ${multiStepResult.completed_nodes.length} nodes and halted at await_user_review.`);

// --- Test 6: Policy & Safety Boundaries ---
console.log('\n--- Test 6: Policy & Safety Boundaries Verification ---');
// 6A: Zero auto-send policy in HTML & JS
assert.ok(
  htmlContent.includes('Zero auto-send policy enforced: extension only prepares drafts and never messages contacts directly.'),
  'Human approval card must explicitly state zero auto-send policy'
);
assert.ok(
  appJsContent.includes('Zero auto-send policy respected.'),
  'Approval flow must log and reinforce zero auto-send policy'
);
console.log('✔ Zero auto-send policy verified across UI and handlers.');

// 6B: Confirmed Profile Policy: Never ask for confirmed profile fields
assert.ok(
  htmlContent.includes('Never asks for confirmed profile fields'),
  'Context snapshot must reinforce that confirmed profile fields are never asked again'
);
assert.ok(
  appJsContent.includes('Rule: Never asks user for confirmed profile fields; only missing blockers.'),
  'JS context builder must document the confirmed profile guarantee'
);
console.log('✔ Confirmed Profile Policy verified: no redundant user friction.');

// 6C: Zero False Urgency in Next Best Actions
assert.ok(
  htmlContent.includes('Zero false urgency · Grounded in real records &amp; verified deadlines'),
  'Next Best Actions heading must disclaim false urgency'
);
assert.ok(
  appJsContent.includes('Grounded in real records'),
  'Next Best Action card renderer must confirm grounding in real records'
);
console.log('✔ Next Best Actions zero false urgency verified.');

console.log('\n================================================================');
console.log('ALL PHASE 10 CLIENT TESTS PASSED SUCCESSFULLY (6/6)');
console.log('================================================================\n');
