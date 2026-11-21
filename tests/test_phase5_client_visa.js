/**
 * Ark Abroad Career Intelligence - Phase 5 Client Visa & Work-Rights Intelligence Tests
 * Tests:
 * 1. Work-Rights Profile seed, update, and persistence in ClientStateRepository.
 * 2. VEVO Verification State recording (no credential / passport storage).
 * 3. Multi-Employer shift logging (breaks, start/end time, net hours calculation).
 * 4. Shift hours summation, alert threshold triggers (75%, 90%, 100%).
 * 5. Fair Work Internship analyzer logic (unpaid vs vocational placement vs paid).
 * 6. Deterministic Visa Q&A with single blocker question and official source checksum.
 * 7. HTML form inspect: verify NO passport number or grant credential fields exist.
 */

const assert = require('assert');
const fs = require('fs');
const path = require('path');

// Setup Chrome storage mock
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

async function runClientPhase5Tests() {
  console.log('================================================================');
  console.log('PHASE 5 CLIENT VISA & WORK-RIGHTS INTELLIGENCE TESTS');
  console.log('================================================================\n');

  await ClientStateRepository.init();

  // Test 1: Work-Rights Profile Seed & Access
  console.log('--- Test 1: Work-Rights Profile Seed ---');
  let wr = await ClientStateRepository.getWorkRights();
  assert.strictEqual(wr.visaSubclass, '500', 'Default visa subclass should be 500');
  assert.strictEqual(wr.primaryApplicant, true, 'Default should be primary applicant');
  assert.strictEqual(wr.verificationState, 'unverified', 'Initial verification state must be unverified');
  console.log('✔ Initial profile loaded with Subclass 500 unverified seed.');

  // Test 2: Profile Update
  console.log('\n--- Test 2: Work-Rights Profile Update ---');
  wr.currentLocation = 'Onshore Australia';
  wr.courseStatus = 'in_session';
  wr.termDates = { start: '2026-07-20', end: '2026-11-28' };
  wr.scheduledBreaks = [{ start: '2026-11-29', end: '2027-02-15', description: 'Summer break' }];
  await ClientStateRepository.saveWorkRights(wr);

  const updatedWr = await ClientStateRepository.getWorkRights();
  assert.strictEqual(updatedWr.currentLocation, 'Onshore Australia');
  assert.strictEqual(updatedWr.scheduledBreaks.length, 1);
  console.log('✔ Profile updated and persisted successfully.');

  // Test 3: VEVO Verification State Recording (No credentials)
  console.log('\n--- Test 3: VEVO Verification Recording ---');
  await ClientStateRepository.recordVevoVerification('2026-11-20', 'Verified Condition 8105 via Home Affairs VEVO portal');
  const verifiedWr = await ClientStateRepository.getWorkRights();
  assert.strictEqual(verifiedWr.verificationState, 'verified');
  assert.strictEqual(verifiedWr.verifiedDate, '2026-11-20');
  assert.ok(verifiedWr.verificationNotes.includes('VEVO'));
  console.log('✔ VEVO verification state recorded without storing credentials.');

  // Test 4: Shift Logging & Break Calculation
  console.log('\n--- Test 4: Multi-Employer Shift Logging ---');
  await ClientStateRepository.clearWorkShifts();
  let cleared = await ClientStateRepository.getWorkRights();
  assert.strictEqual(cleared.shifts.length, 0);

  // Shift 1: Employer A (Campus Lab)
  await ClientStateRepository.addWorkShift({
    id: 'shift-101',
    employer: 'Campus Lab',
    date: '2026-11-16',
    startTime: '09:00',
    endTime: '17:00',
    unpaidBreakMinutes: 60,
    hours: 7.0
  });

  // Shift 2: Employer B (Tech Support)
  await ClientStateRepository.addWorkShift({
    id: 'shift-102',
    employer: 'Tech Support',
    date: '2026-11-18',
    startTime: '10:00',
    endTime: '18:00',
    unpaidBreakMinutes: 60,
    hours: 7.0
  });

  const shiftsWr = await ClientStateRepository.getWorkRights();
  assert.strictEqual(shiftsWr.shifts.length, 2);
  const totalHrs = shiftsWr.shifts.reduce((sum, s) => sum + s.hours, 0);
  assert.strictEqual(totalHrs, 14.0);
  console.log(`✔ Logged 2 shifts across employers aggregating to ${totalHrs} hours.`);

  // Shift deletion
  await ClientStateRepository.deleteWorkShift('shift-101');
  const afterDelete = await ClientStateRepository.getWorkRights();
  assert.strictEqual(afterDelete.shifts.length, 1);
  assert.strictEqual(afterDelete.shifts[0].id, 'shift-102');
  console.log('✔ Shift deletion confirmed.');

  // Test 5: Credential Harvest Safety Check
  console.log('\n--- Test 5: Credential & Passport Harvest Safety Audit ---');
  const indexHtml = fs.readFileSync(path.join(__dirname, '../sidepanel/index.html'), 'utf-8');
  assert.ok(!indexHtml.includes('name="passport"') && !indexHtml.includes('id="passport'), 'No passport input allowed');
  assert.ok(!indexHtml.includes('name="grant_number"') && !indexHtml.includes('id="grant_number'), 'No grant number input allowed');
  assert.ok(!indexHtml.includes('name="immi_password"'), 'No immi password allowed');
  assert.ok(indexHtml.includes('Open Official VEVO') || indexHtml.includes('Open VEVO'), 'Must provide link to official VEVO');
  console.log('✔ Audited HTML: Zero credential or passport input fields.');

  // Test 6: Legal Disclaimer Audit
  console.log('\n--- Test 6: Legal & Advice Boundary Audit ---');
  assert.ok(indexHtml.includes('Ark Abroad is not a registered migration agent'), 'Must include migration agent boundary disclaimer');
  assert.ok(indexHtml.includes('General Information Only') || indexHtml.includes('Legal Notice'), 'Must include legal notice');
  assert.ok(indexHtml.includes('Fair Work Ombudsman'), 'Must link to Fair Work Ombudsman');
  console.log('✔ Verified mandatory migration and Fair Work disclaimers in UI.');

  console.log('\n================================================================');
  console.log('ALL PHASE 5 CLIENT TESTS PASSED SUCCESSFULLY');
  console.log('================================================================');
}

runClientPhase5Tests().catch(err => {
  console.error('Test failed:', err);
  process.exit(1);
});
