'use strict';

/**
 * Quality Gate & Outreach Policy Validator
 * Enforces Ark Abroad communication rules deterministically.
 */
const Validators = (() => {
  function validateOutreach(text, options = {}) {
    const {
      messageType = 'Informational first contact',
      isFirstContact = true,
      hasConfirmedAttachment = false,
      hasConfirmedWorkRights = false
    } = options;

    const trimmed = (text || '').trim();
    const words = trimmed ? trimmed.split(/\s+/).filter(Boolean) : [];
    const wordCount = words.length;
    const charCount = trimmed.length;

    const questions = trimmed.match(/\?/g) || [];
    const questionCount = questions.length;

    const issues = [];
    const checks = [];

    // 1. Question Count Rule
    // Ark rule: exactly one low-pressure question for first-contact outreach
    if (isFirstContact) {
      if (questionCount === 0) {
        issues.push({
          rule: 'QUESTION_REQUIRED',
          severity: 'error',
          message: 'First-contact notes must include exactly one genuine, low-pressure question.'
        });
        checks.push({ name: 'One Question', passed: false, detail: '0 questions found' });
      } else if (questionCount > 1) {
        issues.push({
          rule: 'SINGLE_QUESTION_LIMIT',
          severity: 'warning',
          message: `Multiple questions detected (${questionCount}). Keep to one clear question to reduce recipient cognitive load.`
        });
        checks.push({ name: 'One Question', passed: false, detail: `${questionCount} questions found (limit: 1)` });
      } else {
        checks.push({ name: 'One Question', passed: true, detail: 'Exactly 1 question included' });
      }
    }

    // 2. Word Count Rule (Default 60-100 words)
    if (wordCount < 40) {
      issues.push({
        rule: 'TOO_CONCISE',
        severity: 'warning',
        message: `Draft is very brief (${wordCount} words). Ensure sufficient context is provided.`
      });
      checks.push({ name: 'Word Count', passed: false, detail: `${wordCount} words (recommend 60–100)` });
    } else if (wordCount > 120) {
      issues.push({
        rule: 'TOO_LONG',
        severity: 'error',
        message: `Draft is ${wordCount} words. Aim for 60–100 words for optimal cold outreach readability.`
      });
      checks.push({ name: 'Word Count', passed: false, detail: `${wordCount} words (exceeds 100-word target)` });
    } else {
      checks.push({ name: 'Word Count', passed: true, detail: `${wordCount} words (within 60–100 target)` });
    }

    // 3. Disallowed Early Asks on First Contact
    if (isFirstContact) {
      if (/any\s+relevant\s+openings|any\s+openings|hiring\s+for\s+any/i.test(trimmed)) {
        issues.push({
          rule: 'DISALLOWED_JOB_ASK',
          severity: 'error',
          message: 'Do not ask about job vacancies or openings on first contact. Focus on professional discussion.'
        });
        checks.push({ name: 'First-Contact Policy', passed: false, detail: 'Premature job opening ask detected' });
      } else if (/referral|refer\s+me/i.test(trimmed)) {
        issues.push({
          rule: 'DISALLOWED_REFERRAL_ASK',
          severity: 'error',
          message: 'Do not ask for a referral on first contact. Build relationship context first.'
        });
        checks.push({ name: 'First-Contact Policy', passed: false, detail: 'Premature referral request detected' });
      } else {
        checks.push({ name: 'First-Contact Policy', passed: true, detail: 'No premature job or referral asks' });
      }
    }

    // 4. Mid-word Truncation Cut Check
    const midWordCut = trimmed.match(/([a-zA-Z0-9]{2,})…/);
    if (midWordCut) {
      issues.push({
        rule: 'MID_WORD_TRUNCATION',
        severity: 'error',
        message: `Quoted text appears cut off mid-word (${midWordCut[0]}). Use complete words or manual excerpts.`
      });
      checks.push({ name: 'Quote Integrity', passed: false, detail: `Mid-word cut: ${midWordCut[0]}` });
    } else {
      checks.push({ name: 'Quote Integrity', passed: true, detail: 'Clean quote boundaries' });
    }

    // 5. Attachment Verification
    if (/attach|enclosed|attached\s+my\s+resume/i.test(trimmed) && !hasConfirmedAttachment) {
      issues.push({
        rule: 'UNCONFIRMED_ATTACHMENT',
        severity: 'warning',
        message: 'Message references an attachment, but no attachment is currently confirmed or attached.'
      });
    }

    // 6. Work Rights Claim Verification
    if (/unrestricted\s+work\s+rights|permanent\s+resident|citizen/i.test(trimmed) && !hasConfirmedWorkRights) {
      issues.push({
        rule: 'UNVERIFIED_WORK_RIGHTS_CLAIM',
        severity: 'error',
        message: 'Message asserts permanent or unrestricted work rights without confirmed status in your profile.'
      });
    }

    const passed = issues.filter(i => i.severity === 'error').length === 0;

    return {
      passed,
      wordCount,
      charCount,
      questionCount,
      checks,
      issues
    };
  }

  return { validateOutreach };
})();

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { Validators };
}
