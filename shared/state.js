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
    SETTINGS:            'ark_settings',
    LEGACY_BACKUP:       'legacy_v3_backup'
  };

  const CURRENT_SCHEMA_VERSION = 2;

  // Canonical Seed Profile for Hemeshakthi K M
  const DEFAULT_CANDIDATE_SEED = {
    name: 'Hemeshakthi K M',
    headline: 'Software Engineer | Distributed Systems & Backend | Full-Stack Applications',
    education: {
      institution: 'Amrita Vishwa Vidyapeetham',
      degree: 'B.Tech CSE – Artificial Intelligence',
      years: '2024–2028',
      cgpa: '8.59',
      location: 'Kollam / Chennai'
    },
    summary: 'Computer Science student specializing in distributed backend architectures, transaction integrity, and evidence-grounded AI retrieval systems.',
    targetRoles: ['Backend Engineer', 'Distributed Systems Engineer', 'Applied AI Engineer'],
    targetLocations: ['Sydney, NSW', 'Melbourne, VIC', 'Brisbane, QLD'],
    languages: ['Java', 'Go', 'Python', 'C++', 'JavaScript', 'TypeScript', 'SQL', 'Bash'],
    skills: [
      { name: 'Python / FastAPI', evidence: 'TraceGuard OS, N-ERGY workflows' },
      { name: 'Distributed Systems & Kafka', evidence: 'LedgerMesh transactional outbox' },
      { name: 'PostgreSQL & SQL', evidence: 'TraceGuard, LedgerMesh schemas' },
      { name: 'Qdrant & Hybrid RAG', evidence: 'N-ERGY retrieval pipelines' },
      { name: 'Java & Spring Boot', evidence: 'LedgerMesh settlement engine' },
      { name: 'AWS & Cloud Infrastructure', evidence: 'N-ERGY EC2 workflows' }
    ],
    projects: [
      {
        id: 'traceguard-os',
        name: 'TraceGuard OS',
        category: 'Transaction Integrity & Forensic Investigation Platform',
        stack: ['Python', 'FastAPI', 'SQLAlchemy', 'PostgreSQL', 'React', 'TypeScript', 'WebSockets', 'LLM Tool Calling'],
        oneLiner: 'Forensic event reconstruction resolving payment identity anomalies and webhook race conditions.',
        contribution: 'Engineered temporal validation and point-in-time event replay engine to isolate out-of-order webhook metadata.',
        proofLinks: ['https://github.com/hemeshakthi/traceguard-os'],
        useInOutreach: true
      },
      {
        id: 'ledgermesh',
        name: 'LedgerMesh',
        category: 'Distributed Idempotent Settlement Engine',
        stack: ['Java', 'Spring Boot', 'Kafka', 'gRPC', 'Redis', 'PostgreSQL', 'Kubernetes', 'OpenTelemetry'],
        oneLiner: 'High-throughput cross-service financial transaction coordinator with Saga pattern.',
        contribution: 'Implemented transactional outbox, fencing-token distributed locks, and idempotency key filters preventing double-settlement under network partitions.',
        proofLinks: ['https://github.com/hemeshakthi/ledgermesh'],
        useInOutreach: true
      },
      {
        id: 'investigation-knowledge-engine',
        name: 'Investigation Knowledge Engine',
        category: 'Graph-Based Intelligence & Evidence Analysis Platform',
        stack: ['Python', 'FastAPI', 'SQLAlchemy', 'SQLite', 'NetworkX', 'React', 'TypeScript', 'LLM Tool Calling'],
        oneLiner: 'Forensic multi-entity graph traversal for contradiction detection across complex investigation records.',
        contribution: 'Developed path-discovery heuristics and deterministic evidence graph verification models.',
        proofLinks: ['https://github.com/hemeshakthi/investigation-knowledge-engine'],
        useInOutreach: false
      },
      {
        id: 'caneiq',
        name: 'CaneIQ',
        category: 'Industrial Edge AI Platform for Sugarcane Quality Assessment',
        stack: ['Computer Vision', 'NIR Spectroscopy', 'TensorRT', 'MQTT', 'OPC-UA', 'NVIDIA Jetson'],
        oneLiner: 'Real-time multi-spectral crop quality assessment prototype (ISMA SugarNXT Hackathon National Winner).',
        contribution: 'Built low-latency edge inference pipeline on NVIDIA Jetson optimizing TensorRT model execution.',
        proofLinks: ['https://github.com/hemeshakthi/caneiq'],
        useInOutreach: false
      }
    ],
    experiences: [
      {
        company: 'N-ERGY',
        role: 'AI Systems & Backend Engineering Intern',
        period: 'Jul 2026 – Present (Remote)',
        highlights: 'FastAPI microservices, Qdrant hybrid retrieval routing, AWS EC2 workflows, agentic scientific planning with Pymatgen.'
      },
      {
        company: 'Asyncronix',
        role: 'Machine Learning & Embedded AI Intern',
        period: 'Jun – Jul 2026 (Chennai)',
        highlights: 'MuJoCo physics modeling, Radxa Embedded Linux, UART telemetry pipelines, real-time control.'
      },
      {
        company: 'MOXPULSE',
        role: 'Software Engineering Intern',
        period: '2026 (Remote)',
        highlights: 'Next.js & Supabase campaign context management, zero-vector corruption prevention, 4-tier proof cascade.'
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
    officialSourceUrl: 'https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/student-500',
    courseInSession: true,
    termDates: {
      start: '2026-07-20',
      end: '2026-11-28'
    },
    workHoursLimitFortnight: 48,
    shifts: [
      { id: 'shift-1', employer: 'Campus Lab Assistant', date: '2026-11-10', hours: 14 },
      { id: 'shift-2', employer: 'Technical Support', date: '2026-11-14', hours: 12 }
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
    await storageSet({ [STORAGE_KEYS.CANDIDATE_PROFILE]: profile });
    return profile;
  }

  async function getWorkRights() {
    const data = await storageGet([STORAGE_KEYS.WORK_RIGHTS_PROFILE]);
    return data[STORAGE_KEYS.WORK_RIGHTS_PROFILE] || DEFAULT_WORK_RIGHTS_SEED;
  }

  async function saveWorkRights(workRights) {
    await storageSet({ [STORAGE_KEYS.WORK_RIGHTS_PROFILE]: workRights });
    return workRights;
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

  return {
    STORAGE_KEYS,
    init,
    migrateLegacyData,
    getProfile,
    saveProfile,
    getWorkRights,
    saveWorkRights,
    getDraft,
    saveDraft,
    clearDraft,
    getContacts,
    saveContact,
    updateContactStage,
    clearContacts,
    getJobs,
    saveJob
  };
})();

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { ClientStateRepository };
}
