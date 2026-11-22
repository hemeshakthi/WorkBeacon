'use strict';

/**
 * Client State Repository Interface
 * Abstracts chrome.storage.local behind a strongly typed, versioned interface.
 * Allows seamless drop-in of FastAPI/Supabase remote synchronization in later phases.
 */

const ClientStateRepository = (() => {
  const STORAGE_KEYS = {
    SCHEMA_VERSION:      'ark_schema_version',
    CANDIDATE_PROFILE:   'ark_candidate_profile',
    WORK_RIGHTS_PROFILE: 'ark_work_rights_profile',
    DRAFTS:              'ark_drafts',
    CONTACTS:            'ark_contacts',
    JOBS:                'ark_jobs',
    REMINDERS:           'ark_reminders',
    NEXT_BEST_ACTIONS:   'ark_next_best_actions',
    ORCHESTRATOR_RUNS:   'ark_orchestrator_runs',
    PRIVACY_CONSENTS:    'ark_privacy_consents',
    USAGE_QUOTA:         'ark_usage_quota',
    SETTINGS:            'ark_settings',
    LEGACY_BACKUP:       'legacy_v3_backup'
  };

  const CURRENT_SCHEMA_VERSION = 2;

  // Canonical Seed Profile for Hemeshakthi K M (Phase 3 Candidate Intelligence)
  const DEFAULT_CANDIDATE_SEED = {
    name: 'Hemeshakthi K M',
    headline: 'Software Engineer | Distributed Systems & Backend | Full-Stack Applications',
    status: 'unconfirmed',
    version: 1,
    education: {
      institution: 'Amrita Vishwa Vidyapeetham',
      degree: 'B.Tech CSE – Artificial Intelligence',
      years: '2024–2028',
      cgpa: '8.59',
      location: 'Kollam, India',
      status: 'unconfirmed'
    },
    summary: 'Computer Science student specializing in distributed backend architectures, transaction integrity, and evidence-grounded AI retrieval systems.',
    targetRoles: ['Backend Engineer', 'Distributed Systems Engineer', 'Applied AI Engineer'],
    targetLocations: ['Sydney, NSW', 'Melbourne, VIC', 'Brisbane, QLD'],
    languages: ['Java', 'Go', 'Python', 'C++', 'JavaScript', 'TypeScript', 'SQL', 'Bash'],
    skills: [
      { name: 'Python / FastAPI', evidence: 'TraceGuard OS, N-ERGY workflows', status: 'unconfirmed' },
      { name: 'Distributed Systems & Kafka', evidence: 'LedgerMesh transactional outbox', status: 'unconfirmed' },
      { name: 'PostgreSQL & SQL', evidence: 'TraceGuard, LedgerMesh schemas', status: 'unconfirmed' },
      { name: 'Qdrant & Hybrid RAG', evidence: 'N-ERGY retrieval pipelines', status: 'unconfirmed' },
      { name: 'Java & Spring Boot', evidence: 'LedgerMesh settlement engine', status: 'unconfirmed' },
      { name: 'AWS & Cloud Infrastructure', evidence: 'N-ERGY EC2 workflows', status: 'unconfirmed' },
      { name: 'Embedded Linux & STM32', evidence: 'Asyncronix telemetry pipelines', status: 'unconfirmed' }
    ],
    projects: [
      {
        id: 'traceguard-os',
        name: 'TraceGuard OS',
        category: 'Transaction Integrity & Forensic Investigation Platform',
        stack: ['Python', 'FastAPI', 'SQLAlchemy', 'PostgreSQL', 'React', 'TypeScript', 'WebSockets', 'LLM Tool Calling'],
        oneLiner: 'Forensic event reconstruction resolving payment identity anomalies and webhook race conditions.',
        problem: 'Stale or misattributed payment metadata caused by retries and out-of-order webhooks.',
        outcome: 'Interactive lineage and evidence correction with deterministic replay tools.',
        contributionBullets: [
          'Engineered temporal validation and point-in-time event replay engine to isolate out-of-order webhook metadata.',
          'Integrated LLM forensic agent with structured tool calling for root cause identification across payment event sequences.'
        ],
        architecture: 'Event ingestion pipeline -> Temporal validation engine -> Forensic agent with tool calling -> Interactive lineage UI.',
        dataFlow: 'Incoming webhooks are timestamped and queued; temporal analyzer checks state transitions against ledger; anomalous sequences trigger automated tool replay.',
        tradeOffs: 'Optimistic event processing with deterministic replay chosen over blocking distributed locks to maintain ingestion throughput.',
        proofLinks: ['https://github.com/hemeshakthi/traceguard-os'],
        useInOutreach: true,
        status: 'unconfirmed'
      },
      {
        id: 'ledgermesh',
        name: 'LedgerMesh',
        category: 'Distributed Idempotent Settlement Engine',
        stack: ['Java', 'Spring Boot', 'Kafka', 'gRPC', 'Redis', 'PostgreSQL', 'Kubernetes', 'OpenTelemetry'],
        oneLiner: 'High-throughput cross-service financial transaction coordinator with Saga pattern.',
        problem: 'Duplicate requests, crashes, and out-of-order events causing settlement inconsistencies across distributed microservices.',
        outcome: 'Resilient transactional integrity with fencing-token locks and transactional outbox guarantees.',
        contributionBullets: [
          'Implemented transactional outbox, fencing-token distributed locks, and idempotency key filters preventing double-settlement under network partitions.',
          'Orchestrated cross-service transaction lifecycle using Kafka, gRPC, circuit breakers, and Testcontainers verification.'
        ],
        architecture: 'Kafka message broker -> Saga coordinator -> Fencing-token distributed lock -> Transactional Outbox -> PostgreSQL.',
        dataFlow: 'Settlement requests are de-duplicated via Redis idempotency keys; Saga orchestrator dispatches step events; outbox table guarantees at-least-once delivery.',
        tradeOffs: 'Saga pattern with compensating transactions chosen over two-phase commit (2PC) to prevent blocking coordinators during network partitions.',
        proofLinks: ['https://github.com/hemeshakthi/ledgermesh'],
        useInOutreach: true,
        status: 'unconfirmed'
      },
      {
        id: 'investigation-knowledge-engine',
        name: 'Investigation Knowledge Engine',
        category: 'Graph-Based Intelligence & Evidence Analysis Platform',
        stack: ['Python', 'FastAPI', 'SQLAlchemy', 'SQLite', 'NetworkX', 'React', 'TypeScript', 'LLM Tool Calling'],
        oneLiner: 'Forensic multi-entity graph traversal for contradiction detection across complex investigation records.',
        problem: 'Disjointed records (FIRs, suspects, transactions, locations) with hidden contradictions and multi-hop relationships.',
        outcome: 'Confidence scoring, contradiction discovery, and deterministic evidence graph traversal with audit logging.',
        contributionBullets: [
          'Developed path-discovery heuristics and deterministic evidence graph verification models using NetworkX and SQLAlchemy.',
          'Built role-based access control and deterministic tool calling for forensic investigation replay.'
        ],
        architecture: 'Entity ingestion -> Graph representation (NetworkX) -> Contradiction analyzer -> Deterministic investigation tools.',
        dataFlow: 'Investigation entities and timeline nodes are mapped to a directed property graph; cyclic contradiction checks flag irreconcilable alibis or transactions.',
        tradeOffs: 'In-memory NetworkX with SQLite persistence selected for sub-millisecond multi-hop path traversals on case datasets.',
        proofLinks: ['Proof link not added'],
        useInOutreach: false,
        status: 'unconfirmed'
      },
      {
        id: 'caneiq',
        name: 'CaneIQ',
        category: 'Industrial Edge AI Platform for Sugarcane Quality Assessment',
        stack: ['Computer Vision', 'NIR Spectroscopy', 'Sensor Fusion', 'TensorRT', 'MQTT', 'OPC-UA', 'NVIDIA Jetson'],
        oneLiner: 'Real-time multi-spectral crop quality assessment prototype (ISMA SugarNXT Hackathon National Winner).',
        problem: 'Manual quality grading in sugar mills causes processing delays and subjective inaccuracies.',
        outcome: 'Edge AI assessment prototype combining computer vision and NIR spectroscopy.',
        contributionBullets: [
          'Built low-latency edge inference pipeline on NVIDIA Jetson optimizing TensorRT model execution.',
          'Integrated multi-spectral NIR sensor inputs with OPC-UA and MQTT telemetry for industrial mill connectivity.'
        ],
        architecture: 'Edge sensor acquisition (OPC-UA/MQTT) -> TensorRT inference on Jetson -> Multi-spectral quality estimation.',
        dataFlow: 'NIR sensor reads spectral signatures while camera captures physical feed; TensorRT model performs edge inference; results publish via MQTT.',
        tradeOffs: 'Edge-based inference on Jetson chosen over cloud processing to ensure offline reliability in rural mill environments.',
        proofLinks: ['Proof link not added'],
        useInOutreach: false,
        status: 'unconfirmed'
      }
    ],
    experiences: [
      {
        company: 'N-ERGY',
        role: 'AI Systems & Backend Engineering Intern',
        period: 'Jul 2026 – Present (Remote)',
        location: 'Remote',
        highlights: 'AWS EC2 workflows, ingestion/preprocessing, Qdrant indexing, Python/FastAPI, query routing, embeddings/vector search, RAG, agentic structure generation with Pymatgen, hybrid retrieval, evidence-grounded planning, validation and ANN performance investigation.',
        skills: ['AWS EC2', 'FastAPI', 'Python', 'Qdrant', 'RAG', 'Pymatgen', 'Hybrid Retrieval'],
        status: 'unconfirmed'
      },
      {
        company: 'Asyncronix',
        role: 'Machine Learning & Embedded AI Intern',
        period: 'Jun – Jul 2026 (Chennai)',
        location: 'Chennai, India',
        highlights: 'MuJoCo physics modeling, Python, STM32, Radxa Embedded Linux, UART, sensor acquisition, telemetry, real-time control interfaces, integration/debugging.',
        skills: ['MuJoCo', 'Python', 'STM32', 'Radxa Embedded Linux', 'UART', 'Sensor Acquisition'],
        status: 'unconfirmed'
      },
      {
        company: 'MOXPULSE',
        role: 'Software Engineering Intern',
        period: 'Dates and location unspecified',
        location: 'Unspecified',
        highlights: 'Next.js, FastAPI, Supabase campaign context management, reconfiguration modals/reset APIs, zero-vector corruption prevention, three-tier scraping fallback, four-tier proof cascade and field-level outreach claim tracking.',
        skills: ['Next.js', 'FastAPI', 'Supabase', 'Vector Consistency', 'Proof Cascade'],
        status: 'unconfirmed'
      }
    ],
    achievements: [
      {
        title: 'National Winner (#1 of 7,000+ teams)',
        event: 'ISMA SugarNXT Hackathon 2026',
        project: 'CaneIQ',
        status: 'unconfirmed'
      }
    ]
  };

  // Canonical Seed Work-Rights Profile
  const DEFAULT_WORK_RIGHTS_SEED = {
    visaSubclass: '500',
    visaName: 'Student visa (subclass 500)',
    primaryApplicant: true,
    conditionCodes: ['8105'],
    conditionDescription: 'Work limitation: max 48 hours per fortnight while course is in session. Unlimited hours during official scheduled breaks.',
    verificationState: 'unverified', // 'verified' | 'unverified' | 'needs_review'
    verifiedDate: null,
    currentLocation: 'Onshore Australia',
    courseStatus: 'in_session', // 'in_session' | 'scheduled_break' | 'not_commenced' | 'completed' | 'research_postgraduate'
    isResearchDegree: false,
    mandatoryPlacement: false,
    officialSourceUrl: 'https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/student-500',
    courseInSession: true,
    termDates: {
      start: '2026-07-20',
      end: '2026-11-28'
    },
    scheduledBreaks: [
      { start: '2026-11-29', end: '2027-02-15', description: 'Summer break' }
    ],
    workHoursLimitFortnight: 48,
    shifts: [
      { id: 'shift-1', employer: 'Campus Lab Assistant', date: '2026-11-10', startTime: '09:00', endTime: '16:00', unpaidBreakMinutes: 60, hours: 6.0 },
      { id: 'shift-2', employer: 'Technical Support', date: '2026-11-14', startTime: '10:00', endTime: '18:00', unpaidBreakMinutes: 60, hours: 7.0 }
    ]
  };

  // --- Environment Storage Adapter ---
  function storageGet(keys) {
    if (typeof chrome !== 'undefined' && chrome.storage && chrome.storage.local) {
      return new Promise((resolve) => chrome.storage.local.get(keys, resolve));
    }
    // In-memory fallback for testing
    return Promise.resolve(globalMemoryStore);
  }

  function storageSet(items) {
    if (typeof chrome !== 'undefined' && chrome.storage && chrome.storage.local) {
      return new Promise((resolve) => chrome.storage.local.set(items, resolve));
    }
    Object.assign(globalMemoryStore, items);
    return Promise.resolve();
  }

  function storageRemove(keys) {
    if (typeof chrome !== 'undefined' && chrome.storage && chrome.storage.local) {
      return new Promise((resolve) => chrome.storage.local.remove(keys, resolve));
    }
    const keyList = Array.isArray(keys) ? keys : [keys];
    keyList.forEach(k => delete globalMemoryStore[k]);
    return Promise.resolve();
  }

  const globalMemoryStore = {};

  // --- Repository Methods ---

  async function init() {
    await migrateLegacyData();
  }

  async function migrateLegacyData() {
    const raw = await storageGet([
      'userName', 'userBio', 'userApiKey', 'resumeBase64', 'resumeFileName', 'recentContacts',
      STORAGE_KEYS.SCHEMA_VERSION, STORAGE_KEYS.CANDIDATE_PROFILE
    ]);

    // Already migrated?
    if (raw[STORAGE_KEYS.SCHEMA_VERSION] >= CURRENT_SCHEMA_VERSION && raw[STORAGE_KEYS.CANDIDATE_PROFILE]) {
      return;
    }

    // Preserve legacy backup
    const backup = {
      userName: raw.userName || null,
      userBio: raw.userBio || null,
      resumeFileName: raw.resumeFileName || null,
      recentContacts: raw.recentContacts || [],
      migratedAt: new Date().toISOString()
    };

    const profile = JSON.parse(JSON.stringify(DEFAULT_CANDIDATE_SEED));
    if (raw.userName) profile.name = raw.userName.trim();
    if (raw.userBio) profile.summary = raw.userBio.trim();

    // Migrate recent contacts to pipeline
    const migratedContacts = (raw.recentContacts || []).map((c, idx) => ({
      id: `legacy-${idx}-${Date.now()}`,
      name: c.name || 'Unknown',
      headline: c.headline || '',
      company: c.company || '',
      profileUrl: c.profileUrl || '',
      stage: 'Contacted', // Default to contacted since message was generated
      lastInteraction: c.timestamp ? new Date(c.timestamp).toISOString() : new Date().toISOString(),
      notes: 'Imported from legacy outreach cache',
      lastMessage: c.message || ''
    }));

    await storageSet({
      [STORAGE_KEYS.SCHEMA_VERSION]: CURRENT_SCHEMA_VERSION,
      [STORAGE_KEYS.CANDIDATE_PROFILE]: profile,
      [STORAGE_KEYS.WORK_RIGHTS_PROFILE]: DEFAULT_WORK_RIGHTS_SEED,
      [STORAGE_KEYS.CONTACTS]: migratedContacts,
      [STORAGE_KEYS.DRAFTS]: {},
      [STORAGE_KEYS.JOBS]: [],
      [STORAGE_KEYS.REMINDERS]: [],
      [STORAGE_KEYS.LEGACY_BACKUP]: backup
    });
  }

  async function getProfile() {
    const data = await storageGet([STORAGE_KEYS.CANDIDATE_PROFILE]);
    return data[STORAGE_KEYS.CANDIDATE_PROFILE] || DEFAULT_CANDIDATE_SEED;
  }

  async function saveProfile(profile) {
    profile.version = (profile.version || 1) + 1;
    await storageSet({ [STORAGE_KEYS.CANDIDATE_PROFILE]: profile });
    return profile;
  }

  async function updateProject(projectId, updates) {
    const profile = await getProfile();
    const projects = profile.projects || [];
    const idx = projects.findIndex(p => p.id === projectId);
    if (idx !== -1) {
      projects[idx] = { ...projects[idx], ...updates };
      profile.projects = projects;
      return await saveProfile(profile);
    }
    return profile;
  }

  async function addProject(project) {
    const profile = await getProfile();
    profile.projects = profile.projects || [];
    profile.projects.push(project);
    return await saveProfile(profile);
  }

  async function deleteProject(projectId) {
    const profile = await getProfile();
    profile.projects = (profile.projects || []).filter(p => p.id !== projectId);
    return await saveProfile(profile);
  }

  async function confirmCandidateFacts(section = 'all') {
    const profile = await getProfile();
    if (section === 'all' || section === 'contact') {
      profile.status = 'confirmed';
    }
    if (section === 'all' || section === 'education') {
      if (profile.education) profile.education.status = 'confirmed';
    }
    if (section === 'all' || section === 'projects') {
      (profile.projects || []).forEach(p => p.status = 'confirmed');
    }
    if (section === 'all' || section === 'experiences') {
      (profile.experiences || []).forEach(e => e.status = 'confirmed');
    }
    if (section === 'all' || section === 'skills') {
      (profile.skills || []).forEach(s => s.status = 'confirmed');
    }
    return await saveProfile(profile);
  }

  function computeCompleteness(profile) {
    const required = [
      Boolean(profile.name),
      Boolean(profile.headline),
      Boolean(profile.summary),
      Boolean(profile.targetRoles && profile.targetRoles.length > 0),
      Boolean(profile.targetLocations && profile.targetLocations.length > 0)
    ];
    const missing = [];
    if (!profile.name) missing.push('name');
    if (!profile.headline) missing.push('headline');
    if (!profile.summary) missing.push('summary');
    if (!profile.targetRoles || !profile.targetRoles.length) missing.push('targetRoles');
    if (!profile.targetLocations || !profile.targetLocations.length) missing.push('targetLocations');
    const reqScore = Math.round((required.filter(Boolean).length / required.length) * 100);

    const projs = profile.projects || [];
    const exps = profile.experiences || [];
    const totalItems = projs.length + exps.length + 1;
    let confirmedCount = 0;
    if (profile.education && profile.education.status === 'confirmed') confirmedCount++;
    projs.forEach(p => { if (p.status === 'confirmed') confirmedCount++; });
    exps.forEach(e => { if (e.status === 'confirmed') confirmedCount++; });
    const evScore = totalItems > 0 ? Math.round((confirmedCount / totalItems) * 100) : 0;

    return {
      requiredScore: reqScore,
      evidenceScore: evScore,
      missingRequired: missing,
      confirmedCount,
      unconfirmedCount: totalItems - confirmedCount
    };
  }

  async function getWorkRights() {
    const data = await storageGet([STORAGE_KEYS.WORK_RIGHTS_PROFILE]);
    return data[STORAGE_KEYS.WORK_RIGHTS_PROFILE] || DEFAULT_WORK_RIGHTS_SEED;
  }

  async function saveWorkRights(workRights) {
    await storageSet({ [STORAGE_KEYS.WORK_RIGHTS_PROFILE]: workRights });
    return workRights;
  }

  async function addWorkShift(shift) {
    const wr = await getWorkRights();
    wr.shifts = wr.shifts || [];
    wr.shifts.push(shift);
    await saveWorkRights(wr);
    return wr;
  }

  async function deleteWorkShift(shiftId) {
    const wr = await getWorkRights();
    wr.shifts = (wr.shifts || []).filter(s => s.id !== shiftId);
    await saveWorkRights(wr);
    return wr;
  }

  async function clearWorkShifts() {
    const wr = await getWorkRights();
    wr.shifts = [];
    await saveWorkRights(wr);
    return wr;
  }

  async function recordVevoVerification(verificationDate, notes) {
    const wr = await getWorkRights();
    wr.verificationState = 'verified';
    wr.verifiedDate = verificationDate || new Date().toISOString().split('T')[0];
    if (notes) wr.verificationNotes = notes;
    await saveWorkRights(wr);
    return wr;
  }

  async function getDraft(contextKey) {
    const data = await storageGet([STORAGE_KEYS.DRAFTS]);
    const drafts = data[STORAGE_KEYS.DRAFTS] || {};
    return drafts[contextKey] || null;
  }

  async function saveDraft(contextKey, draftData) {
    const data = await storageGet([STORAGE_KEYS.DRAFTS]);
    const drafts = data[STORAGE_KEYS.DRAFTS] || {};
    drafts[contextKey] = {
      ...draftData,
      updatedAt: new Date().toISOString()
    };
    await storageSet({ [STORAGE_KEYS.DRAFTS]: drafts });
    return drafts[contextKey];
  }

  async function clearDraft(contextKey) {
    const data = await storageGet([STORAGE_KEYS.DRAFTS]);
    const drafts = data[STORAGE_KEYS.DRAFTS] || {};
    delete drafts[contextKey];
    await storageSet({ [STORAGE_KEYS.DRAFTS]: drafts });
  }

  async function getContacts() {
    const data = await storageGet([STORAGE_KEYS.CONTACTS]);
    return data[STORAGE_KEYS.CONTACTS] || [];
  }

  async function saveContact(contact) {
    const contacts = await getContacts();
    const existingIdx = contacts.findIndex(c => c.id === contact.id || (c.profileUrl && c.profileUrl === contact.profileUrl));
    if (existingIdx >= 0) {
      contacts[existingIdx] = { ...contacts[existingIdx], ...contact, updatedAt: new Date().toISOString() };
    } else {
      contacts.unshift({
        id: contact.id || `contact-${Date.now()}`,
        stage: 'Researched',
        createdAt: new Date().toISOString(),
        ...contact
      });
    }
    await storageSet({ [STORAGE_KEYS.CONTACTS]: contacts });
    return contacts;
  }

  async function updateContactStage(contactId, stage) {
    const contacts = await getContacts();
    const contact = contacts.find(c => c.id === contactId);
    if (contact) {
      contact.stage = stage;
      contact.updatedAt = new Date().toISOString();
      await storageSet({ [STORAGE_KEYS.CONTACTS]: contacts });
    }
    return contact;
  }

  async function updateContact(contactId, updates) {
    const contacts = await getContacts();
    const idx = contacts.findIndex(c => c.id === contactId);
    if (idx >= 0) {
      contacts[idx] = { ...contacts[idx], ...updates, updatedAt: new Date().toISOString() };
      await storageSet({ [STORAGE_KEYS.CONTACTS]: contacts });
      return contacts[idx];
    }
    return null;
  }

  async function deleteContact(contactId) {
    let contacts = await getContacts();
    contacts = contacts.filter(c => c.id !== contactId);
    await storageSet({ [STORAGE_KEYS.CONTACTS]: contacts });
    return contacts;
  }

  async function clearContacts() {
    await storageSet({ [STORAGE_KEYS.CONTACTS]: [] });
  }

  async function getJobs() {
    const data = await storageGet([STORAGE_KEYS.JOBS]);
    return data[STORAGE_KEYS.JOBS] || [];
  }

  async function saveJob(job) {
    const jobs = await getJobs();
    const existingIdx = jobs.findIndex(j => j.id === job.id || (j.url && j.url === job.url));
    if (existingIdx >= 0) {
      jobs[existingIdx] = { ...jobs[existingIdx], ...job, updatedAt: new Date().toISOString() };
    } else {
      jobs.unshift({
        id: job.id || `job-${Date.now()}`,
        status: 'saved',
        createdAt: new Date().toISOString(),
        ...job
      });
    }
    await storageSet({ [STORAGE_KEYS.JOBS]: jobs });
    return jobs;
  }

  async function updateJobStatus(jobId, status) {
    const jobs = await getJobs();
    const job = jobs.find(j => j.id === jobId);
    if (job) {
      job.status = status;
      job.updatedAt = new Date().toISOString();
      await storageSet({ [STORAGE_KEYS.JOBS]: jobs });
    }
    return jobs;
  }

  async function deleteJob(jobId) {
    let jobs = await getJobs();
    jobs = jobs.filter(j => j.id !== jobId);
    await storageSet({ [STORAGE_KEYS.JOBS]: jobs });
    return jobs;
  }

  // Phase 9: Durable Reminders (survive restart, reconcile with chrome.alarms)
  async function getReminders() {
    const data = await storageGet([STORAGE_KEYS.REMINDERS]);
    return data[STORAGE_KEYS.REMINDERS] || [];
  }

  async function saveReminder(reminder) {
    const reminders = await getReminders();
    const existingIdx = reminders.findIndex(r => r.id === reminder.id);
    if (existingIdx >= 0) {
      reminders[existingIdx] = { ...reminders[existingIdx], ...reminder, updatedAt: new Date().toISOString() };
    } else {
      reminders.unshift({
        id: reminder.id || `rem-${Date.now()}`,
        status: reminder.status || 'active',
        timezone: reminder.timezone || 'Australia/Sydney',
        createdAt: new Date().toISOString(),
        ...reminder
      });
    }
    await storageSet({ [STORAGE_KEYS.REMINDERS]: reminders });
    return reminders;
  }

  async function updateReminder(reminderId, updates) {
    const reminders = await getReminders();
    const idx = reminders.findIndex(r => r.id === reminderId);
    if (idx >= 0) {
      reminders[idx] = { ...reminders[idx], ...updates, updatedAt: new Date().toISOString() };
      await storageSet({ [STORAGE_KEYS.REMINDERS]: reminders });
      return reminders[idx];
    }
    return null;
  }

  async function deleteReminder(reminderId) {
    let reminders = await getReminders();
    reminders = reminders.filter(r => r.id !== reminderId);
    await storageSet({ [STORAGE_KEYS.REMINDERS]: reminders });
    return reminders;
  }

  // Phase 10: Next Best Actions & Orchestrator Runs
  async function getNextBestActions() {
    const data = await storageGet([STORAGE_KEYS.NEXT_BEST_ACTIONS]);
    return data[STORAGE_KEYS.NEXT_BEST_ACTIONS] || [];
  }

  async function saveNextBestActions(actions) {
    await storageSet({ [STORAGE_KEYS.NEXT_BEST_ACTIONS]: actions });
    return actions;
  }

  async function getOrchestratorRuns() {
    const data = await storageGet([STORAGE_KEYS.ORCHESTRATOR_RUNS]);
    return data[STORAGE_KEYS.ORCHESTRATOR_RUNS] || [];
  }

  async function saveOrchestratorRun(run) {
    const runs = await getOrchestratorRuns();
    const idx = runs.findIndex(r => r.run_id === run.run_id || r.id === run.id);
    if (idx >= 0) {
      runs[idx] = { ...runs[idx], ...run, updated_at: new Date().toISOString() };
    } else {
      runs.unshift({ ...run, created_at: new Date().toISOString() });
    }
    await storageSet({ [STORAGE_KEYS.ORCHESTRATOR_RUNS]: runs.slice(0, 30) });
    return run;
  }

  async function getPrivacyConsents() {
    const data = await storageGet([STORAGE_KEYS.PRIVACY_CONSENTS]);
    return data[STORAGE_KEYS.PRIVACY_CONSENTS] || [
      { consent_type: 'resume_parsing', granted: true, granted_at: new Date().toISOString() },
      { consent_type: 'pasted_email_processing', granted: true, granted_at: new Date().toISOString() },
      { consent_type: 'company_research', granted: true, granted_at: new Date().toISOString() }
    ];
  }

  async function savePrivacyConsents(consents) {
    await storageSet({ [STORAGE_KEYS.PRIVACY_CONSENTS]: consents });
    return consents;
  }

  async function getUsageQuota() {
    const data = await storageGet([STORAGE_KEYS.USAGE_QUOTA]);
    return data[STORAGE_KEYS.USAGE_QUOTA] || {
      daily_token_limit: 50000,
      daily_tokens_used: 1250,
      daily_tokens_remaining: 48750,
      monthly_budget_usd: 10.0,
      monthly_cost_used: 0.12,
      monthly_cost_remaining: 9.88,
      is_quota_exceeded: false
    };
  }

  async function saveUsageQuota(quota) {
    await storageSet({ [STORAGE_KEYS.USAGE_QUOTA]: quota });
    return quota;
  }

  async function clearAllLocalData() {
    const keys = Object.values(STORAGE_KEYS);
    await storageRemove(keys);
    return true;
  }

  return {
    STORAGE_KEYS,
    init,
    migrateLegacyData,
    getProfile,
    saveProfile,
    updateProject,
    addProject,
    deleteProject,
    confirmCandidateFacts,
    computeCompleteness,
    getWorkRights,
    saveWorkRights,
    addWorkShift,
    deleteWorkShift,
    clearWorkShifts,
    recordVevoVerification,
    getDraft,
    saveDraft,
    clearDraft,
    getContacts,
    saveContact,
    updateContact,
    updateContactStage,
    deleteContact,
    clearContacts,
    getJobs,
    saveJob,
    updateJobStatus,
    deleteJob,
    getReminders,
    saveReminder,
    updateReminder,
    deleteReminder,
    getNextBestActions,
    saveNextBestActions,
    getOrchestratorRuns,
    saveOrchestratorRun,
    getPrivacyConsents,
    savePrivacyConsents,
    getUsageQuota,
    saveUsageQuota,
    clearAllLocalData
  };
})();

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { ClientStateRepository };
}
