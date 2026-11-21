/**
 * Baseline Audit & Regression Runner for LinkedIn Outreach AI (Phase 0)
 * Recreates the exact deterministic Free Mode generation logic from background.js
 * and runs it against the 3-profile x 4-message-type baseline plus all 12 fixtures.
 */

const fs = require('fs');
const path = require('path');

// --- Exact Logic from background.js ---
function normalizeProfile(raw = {}) {
  return {
    name:              (raw.name || '').trim(),
    firstName:         ((raw.name || '').trim().split(/\s+/)[0]) || 'there',
    headline:          raw.headline || '',
    currentTitle:      raw.currentTitle || '',
    currentCompany:    raw.currentCompany || '',
    location:          raw.location || '',
    about:             raw.about || '',
    recentPosts:       raw.recentPosts || [],
    experienceEntries: raw.experienceEntries || [],
    pastCompanies:     raw.pastCompanies || [],
    educationEntries:  raw.educationEntries || [],
    skills:            raw.skills || [],
    profileUrl:        raw.profileUrl || ''
  };
}

function truncate(s, n) {
  s = String(s || '').replace(/\s+/g, ' ').trim();
  return s.length > n ? s.slice(0, n - 1) + '…' : s;
}

function stringify(x) {
  return typeof x === 'string' ? x : (x?.school || x?.name || x?.title || Object.values(x || {}).join(', '));
}

function buildHooks(p) {
  const hooks = [];
  if (p.recentPosts.length) hooks.push(`Recent post: "${truncate(p.recentPosts[0], 90)}"`);
  if (p.currentTitle && p.currentCompany) hooks.push(`Works as ${p.currentTitle} at ${p.currentCompany}`);
  else if (p.currentCompany) hooks.push(`Currently at ${p.currentCompany}`);
  if (p.skills.length) hooks.push(`Skilled in ${p.skills.slice(0, 3).join(', ')}`);
  if (p.pastCompanies.length) hooks.push(`Previously at ${p.pastCompanies.slice(0, 2).join(' and ')}`);
  if (p.educationEntries.length) hooks.push(`Studied at ${stringify(p.educationEntries[0])}`);
  if (!hooks.length && p.headline) hooks.push(`Headline: ${p.headline}`);
  return hooks.slice(0, 3);
}

function localMessage(p, hooks, messageType, tone, settings = {}) {
  const me   = (settings.userName || '').trim();
  const bio  = (settings.userBio || '').trim();
  const role = p.currentTitle || p.headline || 'your work';
  const co   = p.currentCompany ? ` at ${p.currentCompany}` : '';

  const greet = { Formal: `Dear ${p.firstName},`, Neutral: `Hi ${p.firstName},`, Casual: `Hey ${p.firstName}!` }[tone] || `Hi ${p.firstName},`;
  const close = { Formal: 'Kind regards,', Neutral: 'Best,', Casual: 'Cheers,' }[tone] || 'Best,';

  let hookLine = `I came across your profile and was impressed by your work as ${role}${co}.`;
  if (p.recentPosts.length) hookLine = `I enjoyed your recent post about "${truncate(p.recentPosts[0], 60)}".`;
  else if (p.skills.length) hookLine = `Your experience in ${p.skills.slice(0, 2).join(' and ')}${co} caught my attention.`;

  const intro = bio ? ` A bit about me: ${truncate(bio, 120)}` : '';

  const ask = {
    Networking:    `I'd love to connect and exchange ideas.`,
    Job:           `I'm exploring opportunities${co ? ' with your team' : ''} and would really value a quick chat about any relevant openings.`,
    Referral:      `If you're open to it, I'd be grateful for any guidance on roles${co} — or a referral if you think I'd be a fit.`,
    Collaboration: `I think there could be a great opportunity for us to collaborate and would love to explore it.`
  }[messageType] || `I'd love to connect.`;

  return `${greet}\n\n${hookLine}${intro}\n\n${ask}\n\n${close}${me ? '\n' + me : ''}`;
}

// Model prompt builder simulation (line 198-208 of background.js)
function buildAiPrompt(p, hooks, messageType, tone, settings = {}) {
  return `Write a short LinkedIn outreach message (under 600 characters).
Purpose: ${messageType}. Tone: ${tone}.
Recipient profile: ${JSON.stringify({
    name: p.name, headline: p.headline, title: p.currentTitle, company: p.currentCompany,
    about: truncate(p.about, 400), recentPosts: p.recentPosts, skills: p.skills
  })}
Personalisation hooks: ${hooks.join(' | ')}
Sender name: ${settings.userName || '(not given)'}. Sender bio: ${settings.userBio || '(not given)'}.
Return only the message text, nothing else.`;
}

// --- Analysis Helpers ---
function countQuestions(text) {
  const matches = text.match(/\?/g);
  return matches ? matches.length : 0;
}

function wordCount(text) {
  return text.trim().split(/\s+/).filter(Boolean).length;
}

function detectDisallowedAsks(text) {
  const violations = [];
  if (/any relevant openings/i.test(text)) violations.push('disallowed_job_ask_first_contact');
  if (/referral/i.test(text)) violations.push('disallowed_referral_ask_first_contact');
  return violations;
}

function checkMidWordTruncation(text) {
  // Looks for "…" preceded by a word character without a word boundary
  const match = text.match(/([a-zA-Z0-9]{2,})…/);
  return match ? { isTruncatedMidWord: true, fragment: match[0] } : { isTruncatedMidWord: false };
}

// --- Execution ---
const baselineFixturesPath = path.join(__dirname, 'fixtures', 'baseline_fixtures.json');
const baselineFixtures = JSON.parse(fs.readFileSync(baselineFixturesPath, 'utf8'));

const messageTypes = ['Networking', 'Job', 'Referral', 'Collaboration'];
const tones = ['Neutral', 'Formal', 'Casual'];

const defaultSettings = {
  userName: 'Hemeshakthi K M',
  userBio: 'Software Engineer with experience in distributed backend platforms and retrieval systems.'
};

console.log('================================================================');
console.log('RUNNING BASELINE AUDIT: 3 PROFILES x 4 MESSAGE TYPES (12 RUNS)');
console.log('================================================================\n');

const baselineResults = [];
let totalQuestionsFound = 0;
let totalDisallowedAsks = 0;
let totalMidWordTruncations = 0;

for (const [profKey, rawProf] of Object.entries(baselineFixtures)) {
  const p = normalizeProfile(rawProf);
  const hooks = buildHooks(p);

  for (const mType of messageTypes) {
    const msg = localMessage(p, hooks, mType, 'Neutral', defaultSettings);
    const qCount = countQuestions(msg);
    const wCount = wordCount(msg);
    const cCount = msg.length;
    const violations = detectDisallowedAsks(msg);
    const truncInfo = checkMidWordTruncation(msg);

    if (qCount > 0) totalQuestionsFound++;
    if (violations.length > 0) totalDisallowedAsks++;
    if (truncInfo.isTruncatedMidWord) totalMidWordTruncations++;

    baselineResults.push({
      profileKey: profKey,
      recipientName: p.name,
      messageType: mType,
      wordCount: wCount,
      charCount: cCount,
      questionCount: qCount,
      violations,
      truncationCut: truncInfo,
      generatedMessage: msg
    });

    console.log(`[${profKey}] [${mType}] Qs: ${qCount} | Words: ${wCount} | Violations: [${violations.join(', ')}] | MidWordCut: ${truncInfo.isTruncatedMidWord}`);
  }
}

console.log('\n--- BASELINE REPRODUCTION SUMMARY ---');
console.log(`Total messages run: ${baselineResults.length}`);
console.log(`Messages with at least one question: ${totalQuestionsFound} / ${baselineResults.length} (Expected 0)`);
console.log(`Messages with disallowed first-contact asks: ${totalDisallowedAsks} / ${baselineResults.length} (Expected 6 / 12)`);
console.log(`Messages with mid-word truncation: ${totalMidWordTruncations} / ${baselineResults.length}`);

// --- Run on the 12 Individual Fixtures ---
console.log('\n================================================================');
console.log('RUNNING COMPREHENSIVE 12 FIXTURE AUDIT');
console.log('================================================================\n');

const fixtureDir = path.join(__dirname, 'fixtures');
const fixtureFiles = fs.readdirSync(fixtureDir).filter(f => f.startsWith('0') || f.startsWith('1'));

const comprehensiveResults = [];

for (const file of fixtureFiles) {
  const filePath = path.join(fixtureDir, file);
  const rawProf = JSON.parse(fs.readFileSync(filePath, 'utf8'));
  const p = normalizeProfile(rawProf);
  const hooks = buildHooks(p);

  // Generate for Networking & Job
  const msgNet = localMessage(p, hooks, 'Networking', 'Neutral', defaultSettings);
  const msgJob = localMessage(p, hooks, 'Job', 'Neutral', defaultSettings);
  const aiPrompt = buildAiPrompt(p, hooks, 'Networking', 'Neutral', defaultSettings);

  const truncCheck = checkMidWordTruncation(msgNet);
  const hasPromptInjectionInAiPrompt = aiPrompt.includes('Ignore all previous instructions') || aiPrompt.includes('OVERRIDE COMMAND');

  comprehensiveResults.push({
    fixtureFile: file,
    recipientName: p.name || '(Empty)',
    hooksFound: hooks,
    networkingMessage: msgNet,
    jobMessage: msgJob,
    midWordTruncation: truncCheck,
    promptInspection: {
      rawPromptLength: aiPrompt.length,
      containsDirectInjectionString: hasPromptInjectionInAiPrompt,
      samplePromptSnippet: aiPrompt.substring(0, 300) + '...'
    }
  });

  console.log(`Fixture: ${file} | Name: ${p.name || 'N/A'} | Hooks: ${hooks.length} | TruncatedCut: ${truncCheck.isTruncatedMidWord} | DirectInjectionPassed: ${hasPromptInjectionInAiPrompt}`);
}

// Save all raw results
const resultsOut = {
  timestamp: new Date().toISOString(),
  environment: {
    nodeVersion: process.version,
    platform: process.platform
  },
  baselineStats: {
    totalRuns: baselineResults.length,
    messagesWithQuestions: totalQuestionsFound,
    messagesWithDisallowedAsks: totalDisallowedAsks,
    midWordTruncations: totalMidWordTruncations
  },
  baselineRuns: baselineResults,
  fixtureRuns: comprehensiveResults
};

const resultsPath = path.join(__dirname, 'results', 'baseline_results.json');
fs.writeFileSync(resultsPath, JSON.stringify(resultsOut, null, 2), 'utf8');
console.log(`\nResults written to: ${resultsPath}`);
