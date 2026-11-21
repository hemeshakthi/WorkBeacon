/**
 * Phase 1 Test Suite: Side Panel Foundation, State Repository, and Quality Gate
 */

const fs = require('fs');
const path = require('path');
const assert = require('assert');

console.log('================================================================');
console.log('PHASE 1 VERIFICATION: SIDE PANEL, STATE REPO, AND VALIDATORS');
console.log('================================================================\n');

let passCount = 0;
let failCount = 0;

function it(desc, fn) {
  try {
    fn();
    console.log(`✓ ${desc}`);
    passCount++;
  } catch (err) {
    console.error(`✗ ${desc}`);
    console.error(`  Error: ${err.message}`);
    failCount++;
  }
}

async function itAsync(desc, fn) {
  try {
    await fn();
    console.log(`✓ ${desc}`);
    passCount++;
  } catch (err) {
    console.error(`✗ ${desc}`);
    console.error(`  Error: ${err.message}`);
    failCount++;
  }
}

(async () => {
  // --- 1. Manifest V3 & Side Panel Declaration ---
  const manifestPath = path.join(__dirname, '..', 'manifest.json');
  const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));

  it('Manifest declares sidePanel permission', () => {
    assert(manifest.permissions.includes('sidePanel'), 'manifest.json must declare sidePanel permission');
  });

  it('Manifest declares side_panel.default_path pointing to sidepanel/index.html', () => {
    assert.strictEqual(manifest.side_panel?.default_path, 'sidepanel/index.html');
  });

  it('Manifest drops broad "tabs" permission per Phase 0 audit', () => {
    assert(!manifest.permissions.includes('tabs'), 'broad "tabs" permission should be removed');
  });

  it('Manifest does not inject LinkedIn content scripts at document_idle (anti-ban compliance)', () => {
    assert(!manifest.content_scripts, 'Automatic document_idle content scripts should be removed');
  });

  it('Side Panel HTML, CSS, and App JS files exist and are populated', () => {
    const htmlPath = path.join(__dirname, '..', 'sidepanel', 'index.html');
    const cssPath = path.join(__dirname, '..', 'sidepanel', 'styles.css');
    const jsPath = path.join(__dirname, '..', 'sidepanel', 'app.js');

    assert(fs.existsSync(htmlPath), 'sidepanel/index.html must exist');
    assert(fs.existsSync(cssPath), 'sidepanel/styles.css must exist');
    assert(fs.existsSync(jsPath), 'sidepanel/app.js must exist');

    const htmlContent = fs.readFileSync(htmlPath, 'utf8');
    assert(htmlContent.includes('id="view-today"'), 'index.html must contain view-today');
    assert(htmlContent.includes('id="view-profile"'), 'index.html must contain view-profile');
    assert(htmlContent.includes('id="view-jobs"'), 'index.html must contain view-jobs');
    assert(htmlContent.includes('id="view-visa"'), 'index.html must contain view-visa');
    assert(htmlContent.includes('id="view-network"'), 'index.html must contain view-network');
    assert(htmlContent.includes('id="view-messages"'), 'index.html must contain view-messages');
    assert(htmlContent.includes('id="view-insights"'), 'index.html must contain view-insights');
    assert(htmlContent.includes('id="view-settings"'), 'index.html must contain view-settings');
  });

  // --- 2. State Repository & Legacy Migration ---
  const { ClientStateRepository } = require('../shared/state.js');

  await itAsync('ClientStateRepository initializes and runs non-destructive legacy migration', async () => {
    await ClientStateRepository.init();
    const profile = await ClientStateRepository.getProfile();
    assert.strictEqual(profile.name, 'Hemeshakthi K M');
    assert.strictEqual(profile.education.institution, 'Amrita Vishwa Vidyapeetham');
    assert.strictEqual(profile.education.cgpa, '8.59');
    assert(profile.projects.length >= 4, 'Must seed 4 canonical projects');

    const projectNames = profile.projects.map(p => p.name);
    assert(projectNames.includes('TraceGuard OS'), 'Must contain TraceGuard OS');
    assert(projectNames.includes('LedgerMesh'), 'Must contain LedgerMesh');
    assert(projectNames.includes('Investigation Knowledge Engine'), 'Must contain Investigation Knowledge Engine');
    assert(projectNames.includes('CaneIQ'), 'Must contain CaneIQ');
  });

  await itAsync('Work-rights profile contains Condition 8105 logic and fortnight shift tracking', async () => {
    const wr = await ClientStateRepository.getWorkRights();
    assert.strictEqual(wr.visaSubclass, '500');
    assert(wr.conditionCodes.includes('8105'));
    assert.strictEqual(wr.workHoursLimitFortnight, 48);
    assert(Array.isArray(wr.shifts));
  });

  await itAsync('Draft persistence saves and restores accurately across context IDs', async () => {
    const contextKey = 'ctx_atlassian_sarahchen';
    const draftPayload = {
      text: 'Hi Sarah, loved your work on Kubernetes consensus. How does your team handle partition recovery?\n\nBest,\nHemeshakthi K M',
      recipient: 'Sarah Chen',
      company: 'Atlassian',
      msgType: 'Informational first contact'
    };

    await ClientStateRepository.saveDraft(contextKey, draftPayload);
    const restored = await ClientStateRepository.getDraft(contextKey);

    assert(restored, 'Draft should be retrieved');
    assert.strictEqual(restored.text, draftPayload.text);
    assert.strictEqual(restored.recipient, 'Sarah Chen');

    // Test clear draft
    await ClientStateRepository.clearDraft(contextKey);
    const afterClear = await ClientStateRepository.getDraft(contextKey);
    assert.strictEqual(afterClear, null);
  });

  await itAsync('Contact CRM saves, lists, and advances relationship stages', async () => {
    const contact = {
      name: 'David Miller',
      headline: 'Technical Recruiter',
      company: 'Canva',
      profileUrl: 'https://linkedin.com/in/davidmiller-test'
    };

    await ClientStateRepository.saveContact(contact);
    const contacts = await ClientStateRepository.getContacts();
    const saved = contacts.find(c => c.name === 'David Miller');
    assert(saved, 'Contact must be saved');
    assert.strictEqual(saved.stage, 'Researched');

    // Advance stage
    await ClientStateRepository.updateContactStage(saved.id, 'Contacted');
    const updatedContacts = await ClientStateRepository.getContacts();
    const updated = updatedContacts.find(c => c.id === saved.id);
    assert.strictEqual(updated.stage, 'Contacted');
  });

  // --- 3. Quality Gate Validator Tests ---
  const { Validators } = require('../shared/validators.js');

  it('Validator passes valid Ark informational first-contact draft', () => {
    const goodDraft =
      "Hi Sarah,\n\nI came across your work at Atlassian and noticed your focus on distributed consensus. I am a software engineering student specializing in distributed backend systems and idempotency.\n\nGiven your team's experience, how do you typically approach concurrency and data reconciliation across service boundaries?\n\nBest,\nHemeshakthi K M";

    const res = Validators.validateOutreach(goodDraft, { isFirstContact: true });
    assert(res.passed, 'Valid draft should pass quality gate');
    assert.strictEqual(res.questionCount, 1);
    assert(res.wordCount >= 40 && res.wordCount <= 120);
    assert.strictEqual(res.issues.length, 0);
  });

  it('Validator flags first-contact draft with ZERO questions', () => {
    const noQuestionDraft =
      "Hi Sarah,\n\nI noticed your engineering work at Atlassian. A bit about me: Software engineer with experience in distributed backend platforms and retrieval systems.\n\nI'd love to connect and exchange ideas.\n\nBest,\nHemeshakthi K M";

    const res = Validators.validateOutreach(noQuestionDraft, { isFirstContact: true });
    assert(!res.passed, 'Draft with 0 questions must fail');
    assert(res.issues.some(i => i.rule === 'QUESTION_REQUIRED'));
  });

  it('Validator flags disallowed first-contact job ask', () => {
    const jobAskDraft =
      "Hi Sarah,\n\nI am exploring opportunities with your team and would really value a quick chat about any relevant openings?\n\nBest,\nHemeshakthi K M";

    const res = Validators.validateOutreach(jobAskDraft, { isFirstContact: true });
    assert(!res.passed, 'Draft with premature job ask must fail');
    assert(res.issues.some(i => i.rule === 'DISALLOWED_JOB_ASK'));
  });

  it('Validator flags mid-word quote truncation cut', () => {
    const cutDraft =
      'Hi Sarah,\n\nI enjoyed your recent post about "We cut month-end reporting latency by migrat…". How does your team plan architecture?\n\nBest,\nHemeshakthi K M';

    const res = Validators.validateOutreach(cutDraft, { isFirstContact: true });
    assert(!res.passed, 'Draft with mid-word cut must fail');
    assert(res.issues.some(i => i.rule === 'MID_WORD_TRUNCATION'));
  });

  console.log(`\n================================================================`);
  console.log(`PHASE 1 TEST SUMMARY: ${passCount} PASSED, ${failCount} FAILED`);
  console.log(`================================================================`);

  if (failCount > 0) process.exit(1);
})();
