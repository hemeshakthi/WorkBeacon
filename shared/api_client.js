'use strict';

/**
 * Ark Abroad Backend API Client (Phase 2 & 3)
 * Connects the Chrome Side Panel to the FastAPI / Supabase authenticated backend.
 * Supports resume uploads, extraction verification, projects, experiences, and evidence linking.
 * Falls back transparently to local state cache if backend is unreachable.
 */

const ApiClient = (() => {
  let backendBaseUrl = 'http://127.0.0.1:8000/v1';
  let cachedJwtToken = null;

  async function getAuthToken() {
    if (cachedJwtToken) return cachedJwtToken;
    return new Promise((resolve) => {
      if (typeof chrome !== 'undefined' && chrome.storage && chrome.storage.local) {
        chrome.storage.local.get(['ark_jwt_token'], (res) => {
          cachedJwtToken = res.ark_jwt_token || null;
          resolve(cachedJwtToken);
        });
      } else {
        resolve(null);
      }
    });
  }

  async function setAuthToken(token) {
    cachedJwtToken = token;
    if (typeof chrome !== 'undefined' && chrome.storage && chrome.storage.local) {
      await new Promise(r => chrome.storage.local.set({ ark_jwt_token: token }, r));
    }
  }

  async function request(endpoint, options = {}) {
    const token = await getAuthToken();
    const headers = { ...(options.headers || {}) };

    if (!options.isFormData && !headers['Content-Type']) {
      headers['Content-Type'] = 'application/json';
    }

    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 10000);

    try {
      const response = await fetch(`${backendBaseUrl}${endpoint}`, {
        ...options,
        headers,
        signal: controller.signal
      });
      clearTimeout(timeout);

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `API error (${response.status})`);
      }

      return await response.json();
    } catch (err) {
      clearTimeout(timeout);
      console.warn(`[ApiClient] Request to ${endpoint} failed or offline:`, err.message);
      throw err;
    }
  }

  // Health
  async function checkHealth() {
    try {
      const res = await fetch('http://127.0.0.1:8000/health', { method: 'GET' });
      return res.ok;
    } catch (_) {
      return false;
    }
  }

  // Profile & Completeness
  async function getProfile() {
    return request('/me/profile');
  }

  async function updateProfile(data) {
    return request('/me/profile', {
      method: 'PATCH',
      body: JSON.stringify(data)
    });
  }

  async function exportProfile() {
    return request('/me/export');
  }

  // Resume & Document Ingestion
  async function uploadResume(file, consent = true) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('consent', consent ? 'true' : 'false');

    return request('/documents/resume', {
      method: 'POST',
      body: formData,
      isFormData: true
    });
  }

  async function getExtraction(docId) {
    return request(`/documents/${docId}/extraction`);
  }

  async function confirmExtraction(docId, section = 'all', confirmedData = null) {
    return request(`/documents/${docId}/confirm`, {
      method: 'POST',
      body: JSON.stringify({ section, confirmed_data: confirmedData })
    });
  }

  async function deleteResume(docId) {
    return request(`/documents/${docId}`, {
      method: 'DELETE'
    });
  }

  // Projects
  async function listProjects() {
    return request('/projects');
  }

  async function createProject(project) {
    return request('/projects', {
      method: 'POST',
      body: JSON.stringify(project)
    });
  }

  async function updateProject(projectId, updateData) {
    return request(`/projects/${projectId}`, {
      method: 'PATCH',
      body: JSON.stringify(updateData)
    });
  }

  async function deleteProject(projectId) {
    return request(`/projects/${projectId}`, {
      method: 'DELETE'
    });
  }

  // Experiences
  async function listExperiences() {
    return request('/experiences');
  }

  async function createExperience(exp) {
    return request('/experiences', {
      method: 'POST',
      body: JSON.stringify(exp)
    });
  }

  async function updateExperience(expId, updateData) {
    return request(`/experiences/${expId}`, {
      method: 'PATCH',
      body: JSON.stringify(updateData)
    });
  }

  async function deleteExperience(expId) {
    return request(`/experiences/${expId}`, {
      method: 'DELETE'
    });
  }

  // Education
  async function listEducation() {
    return request('/education');
  }

  async function createEducation(edu) {
    return request('/education', {
      method: 'POST',
      body: JSON.stringify(edu)
    });
  }

  // Skill Evidence Mappings
  async function listSkillEvidence() {
    return request('/skills/evidence');
  }

  async function linkSkillEvidence(evidence) {
    return request('/skills/evidence', {
      method: 'POST',
      body: JSON.stringify(evidence)
    });
  }

  async function deleteSkillEvidence(evidenceId) {
    return request(`/skills/evidence/${evidenceId}`, {
      method: 'DELETE'
    });
  }

  // Career Goals
  async function listGoals() {
    return request('/goals');
  }

  async function createGoal(goal) {
    return request('/goals', {
      method: 'POST',
      body: JSON.stringify(goal)
    });
  }

  // Jobs & Opportunities (Phase 4)
  async function parseJob(rawText, sourceUrl = null) {
    return request('/jobs/parse', {
      method: 'POST',
      body: JSON.stringify({ raw_text: rawText, source_url: sourceUrl })
    });
  }

  async function captureJob(job) {
    return request('/jobs/capture', {
      method: 'POST',
      body: JSON.stringify(job)
    });
  }

  async function listJobs(status = null) {
    const query = status ? `?status=${encodeURIComponent(status)}` : '';
    return request(`/jobs${query}`);
  }

  async function getJob(jobId) {
    return request(`/jobs/${jobId}`);
  }

  async function matchJob(jobId) {
    return request(`/jobs/${jobId}/match`, {
      method: 'POST'
    });
  }

  async function updateJobStatus(jobId, status) {
    return request(`/jobs/${jobId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status })
    });
  }

  async function deleteJob(jobId) {
    return request(`/jobs/${jobId}`, {
      method: 'DELETE'
    });
  }

  async function researchCompany(domain, targetRole = 'Backend Engineer') {
    return request('/companies/research', {
      method: 'POST',
      body: JSON.stringify({ domain, target_role: targetRole })
    });
  }

  async function startCompanyResearch(payload) {
    return request('/companies/research/start', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }

  async function getCompanyResearchTask(taskId) {
    return request(`/companies/research/tasks/${taskId}`);
  }

  async function listCompanies() {
    return request('/companies');
  }

  async function getCompany(companyId) {
    return request(`/companies/${companyId}`);
  }

  async function getCompanyByDomain(domain) {
    return request(`/companies/by-domain/${encodeURIComponent(domain)}`);
  }

  // Work Rights & Visa Intelligence (Phase 5)
  async function getWorkRights() {
    return request('/work-rights/profile');
  }

  async function updateWorkRights(data) {
    return request('/work-rights/profile', {
      method: 'PATCH',
      body: JSON.stringify(data)
    });
  }

  async function verifyVevo() {
    return request('/work-rights/profile/verify-vevo', {
      method: 'POST'
    });
  }

  async function listWorkShifts() {
    return request('/work-rights/shifts');
  }

  async function logWorkShift(shift) {
    return request('/work-rights/shifts', {
      method: 'POST',
      body: JSON.stringify(shift)
    });
  }

  async function deleteWorkShift(shiftId) {
    return request(`/work-rights/shifts/${shiftId}`, {
      method: 'DELETE'
    });
  }

  async function getFortnightCalculation(dateStr = null) {
    const q = dateStr ? `?date=${encodeURIComponent(dateStr)}` : '';
    return request(`/work-rights/calculator${q}`);
  }

  async function reviewInternship(rawText) {
    return request('/work-rights/internship/review', {
      method: 'POST',
      body: JSON.stringify({ raw_text: rawText })
    });
  }

  async function listPathways() {
    return request('/visa/pathways');
  }

  async function getPathway(subclass) {
    return request(`/visa/pathways/${subclass}`);
  }

  async function queryVisaRules(question, subclass = '500', conditionCode = '8105') {
    return request('/visa/query', {
      method: 'POST',
      body: JSON.stringify({ question, subclass, condition_code: conditionCode })
    });
  }

  async function listSources(subclass = null) {
    const q = subclass ? `?subclass=${encodeURIComponent(subclass)}` : '';
    return request(`/sources${q}`);
  }

  async function getSource(sourceId) {
    return request(`/sources/${sourceId}`);
  }

  // Knowledge Ingestion & Hybrid RAG (Phase 6)
  async function searchRag(query, options = {}) {
    return request('/rag/search', {
      method: 'POST',
      body: JSON.stringify({
        query,
        collection: options.collection || 'all',
        top_k: options.top_k || 5,
        strategy: options.strategy || 'rrf',
        rerank: options.rerank !== false,
        expand_parents: options.expand_parents !== false,
        subclass_or_condition: options.subclass_or_condition || null
      })
    });
  }

  async function queryRag(query, options = {}) {
    return request('/rag/query', {
      method: 'POST',
      body: JSON.stringify({
        query,
        collection: options.collection || 'all',
        subclass_or_condition: options.subclass_or_condition || null,
        user_context: options.user_context || null,
        rerank: options.rerank !== false
      })
    });
  }

  async function listRagCollections() {
    return request('/rag/collections');
  }

  async function getRagBenchmark() {
    return request('/rag/benchmark');
  }

  async function ingestPublicCorpora(forceReload = false) {
    const q = forceReload ? '?force_reload=true' : '';
    return request(`/rag/ingest${q}`, { method: 'POST' });
  }

  async function ingestPrivateEvidence() {
    return request('/rag/ingest/private', { method: 'POST' });
  }

  // Contacts & Outreach CRM (Phase 7)
  async function listContacts(params = {}) {
    const qs = new URLSearchParams();
    if (params.search) qs.append('search', params.search);
    if (params.stage) qs.append('stage', params.stage);
    if (params.company) qs.append('company', params.company);
    if (params.include_archived !== undefined) qs.append('include_archived', params.include_archived);
    if (params.include_dnc !== undefined) qs.append('include_dnc', params.include_dnc);
    const query = qs.toString() ? `?${qs.toString()}` : '';
    return request(`/contacts${query}`);
  }

  async function getContact(contactId) {
    return request(`/contacts/${contactId}`);
  }

  async function createContact(contact) {
    return request('/contacts', {
      method: 'POST',
      body: JSON.stringify(contact)
    });
  }

  async function updateContact(contactId, data) {
    return request(`/contacts/${contactId}`, {
      method: 'PATCH',
      body: JSON.stringify(data)
    });
  }

  async function updateContactStage(contactId, stage) {
    return request(`/contacts/${contactId}/stage`, {
      method: 'PATCH',
      body: JSON.stringify({ stage })
    });
  }

  async function researchContact(contactId) {
    return request(`/contacts/${contactId}/research`, {
      method: 'POST'
    });
  }

  async function getWhyThisContact(contactId) {
    return request(`/contacts/${contactId}/why`);
  }

  async function linkContactJob(contactId, jobId) {
    return request(`/contacts/${contactId}/link-job`, {
      method: 'POST',
      body: JSON.stringify({ job_id: jobId })
    });
  }

  async function linkContactProject(contactId, projectId) {
    return request(`/contacts/${contactId}/link-project`, {
      method: 'POST',
      body: JSON.stringify({ project_id: projectId })
    });
  }

  async function addContactNote(contactId, note) {
    return request(`/contacts/${contactId}/notes`, {
      method: 'POST',
      body: JSON.stringify({ note })
    });
  }

  async function markContactReplied(contactId) {
    return request(`/contacts/${contactId}/mark-replied`, {
      method: 'POST'
    });
  }

  async function toggleContactDnc(contactId) {
    return request(`/contacts/${contactId}/toggle-dnc`, {
      method: 'POST'
    });
  }

  async function archiveContact(contactId) {
    return request(`/contacts/${contactId}/archive`, {
      method: 'POST'
    });
  }

  async function recordWarmIntro(contactId, introData) {
    return request(`/contacts/${contactId}/warm-intro`, {
      method: 'POST',
      body: JSON.stringify(introData)
    });
  }

  async function mergeDuplicateContacts(targetContactId, sourceContactId, confirmed = true) {
    return request('/contacts/merge', {
      method: 'POST',
      body: JSON.stringify({
        target_contact_id: targetContactId,
        source_contact_id: sourceContactId,
        confirmed
      })
    });
  }

  async function deleteContact(contactId) {
    return request(`/contacts/${contactId}`, {
      method: 'DELETE'
    });
  }

  async function exportContacts() {
    return request('/contacts/export/all');
  }

  async function draftOutreach(payload) {
    return request('/outreach/draft', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }

  // Phase 8: Outreach Strategy, Copilot & Quality Gate
  async function getOutreachStrategy(draftPayload) {
    return request('/outreach/strategy', {
      method: 'POST',
      body: JSON.stringify(draftPayload)
    });
  }

  async function shortenOutreachDraft(text, targetWords = 80) {
    return request('/outreach/shorten', {
      method: 'POST',
      body: JSON.stringify({ text, target_words: targetWords })
    });
  }

  async function makeOutreachMoreDirect(text) {
    return request('/outreach/more-direct', {
      method: 'POST',
      body: JSON.stringify({ text })
    });
  }

  async function changeOutreachTone(text, tone) {
    return request('/outreach/change-tone', {
      method: 'POST',
      body: JSON.stringify({ text, tone })
    });
  }

  async function rewriteOutreachSelection(fullText, selectedSentence, instructions = 'Make it punchy and concise') {
    return request('/outreach/rewrite-selection', {
      method: 'POST',
      body: JSON.stringify({
        full_text: fullText,
        selected_sentence: selectedSentence,
        instructions
      })
    });
  }

  async function updateOutreachStatus(recordId, status) {
    return request(`/outreach/${recordId}/status`, {
      method: 'POST',
      body: JSON.stringify({ status })
    });
  }

  async function validateOutreachDraft(draftPayload, text = '') {
    const query = text ? `?text=${encodeURIComponent(text)}` : '';
    return request(`/outreach/validate${query}`, {
      method: 'POST',
      body: JSON.stringify(draftPayload)
    });
  }

  async function getOutreachHistory() {
    return request('/outreach/history');
  }

  async function analyseReply(payload) {
    return request('/replies/analyse', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }

  // Phase 9: Reply Copilot, Relationship Memory & Outreach Pipeline
  async function draftReply(payload) {
    return request('/replies/draft', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }

  async function getOutreachPipeline(filterStage = 'all', search = '') {
    const qs = new URLSearchParams();
    if (filterStage) qs.append('filter_stage', filterStage);
    if (search) qs.append('search', search);
    const query = qs.toString() ? `?${qs.toString()}` : '';
    return request(`/outreach/pipeline${query}`);
  }

  async function getWeeklyProgress() {
    return request('/outreach/weekly-progress');
  }

  async function updateWeeklyGoal(weeklyGoal = 15, goalEnabled = true) {
    return request('/outreach/weekly-goal', {
      method: 'POST',
      body: JSON.stringify({ weekly_goal: weeklyGoal, goal_enabled: goalEnabled })
    });
  }

  async function checkDuplicateContact(payload) {
    return request('/contacts/check-duplicate', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }

  async function listReminders(params = {}) {
    const qs = new URLSearchParams();
    if (params.contact_id) qs.append('contact_id', params.contact_id);
    if (params.status) qs.append('status', params.status);
    if (params.include_completed !== undefined) qs.append('include_completed', params.include_completed);
    const query = qs.toString() ? `?${qs.toString()}` : '';
    return request(`/reminders${query}`);
  }

  async function createReminder(reminder) {
    return request('/reminders', {
      method: 'POST',
      body: JSON.stringify(reminder)
    });
  }

  async function updateReminder(reminderId, data) {
    return request(`/reminders/${reminderId}`, {
      method: 'PATCH',
      body: JSON.stringify(data)
    });
  }

  async function deleteReminder(reminderId) {
    return request(`/reminders/${reminderId}`, {
      method: 'DELETE'
    });
  }

  async function getTodayActions() {
    return request('/today/actions');
  }

  // Phase 10: Career Assistant Orchestrator & Next Best Actions
  async function classifyOrchestratorRequest(payload) {
    return request('/orchestrator/classify', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }

  async function runOrchestratorTask(payload) {
    return request('/orchestrator/run', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }

  async function resumeOrchestratorTask(payload) {
    return request('/orchestrator/resume', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }

  async function getOrchestratorRun(runId) {
    return request(`/orchestrator/runs/${runId}`);
  }

  async function getNextBestActions() {
    return request('/orchestrator/next-best-actions');
  }

  async function updateNextBestActionStatus(actionId, status) {
    return request(`/orchestrator/next-best-actions/${actionId}/status`, {
      method: 'POST',
      body: JSON.stringify({ status })
    });
  }

  // Phase 11: Evaluation, Privacy, Observability & Reliability
  async function recordPrivacyConsent(payload) {
    return request('/privacy/consent', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }

  async function getPrivacyConsents() {
    return request('/privacy/consents');
  }

  async function exportUserData() {
    return request('/privacy/export', {
      method: 'POST'
    });
  }

  async function deleteAllUserData() {
    return request('/privacy/delete-all', {
      method: 'POST'
    });
  }

  async function runRagBenchmark() {
    return request('/evaluations/rag/benchmark', {
      method: 'POST'
    });
  }

  async function runExtractionBenchmark() {
    return request('/evaluations/extraction/benchmark', {
      method: 'POST'
    });
  }

  async function runAgentBenchmark() {
    return request('/evaluations/agent/benchmark', {
      method: 'POST'
    });
  }

  async function recordAuditTrace(payload) {
    return request('/observability/trace', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }

  async function getSystemMetrics() {
    return request('/observability/metrics');
  }

  async function getUserQuota() {
    return request('/observability/quota');
  }

  return {
    getAuthToken,
    setAuthToken,
    checkHealth,
    getProfile,
    updateProfile,
    exportProfile,
    uploadResume,
    getExtraction,
    confirmExtraction,
    deleteResume,
    listProjects,
    createProject,
    updateProject,
    deleteProject,
    listExperiences,
    createExperience,
    updateExperience,
    deleteExperience,
    listEducation,
    createEducation,
    listSkillEvidence,
    linkSkillEvidence,
    deleteSkillEvidence,
    listGoals,
    createGoal,
    parseJob,
    captureJob,
    listJobs,
    getJob,
    matchJob,
    updateJobStatus,
    deleteJob,
    researchCompany,
    getWorkRights,
    updateWorkRights,
    verifyVevo,
    listWorkShifts,
    logWorkShift,
    deleteWorkShift,
    getFortnightCalculation,
    reviewInternship,
    listPathways,
    getPathway,
    queryVisaRules,
    listSources,
    getSource,
    searchRag,
    queryRag,
    listRagCollections,
    getRagBenchmark,
    ingestPublicCorpora,
    ingestPrivateEvidence,
    startCompanyResearch,
    getCompanyResearchTask,
    listCompanies,
    getCompany,
    getCompanyByDomain,
    listContacts,
    getContact,
    createContact,
    updateContact,
    updateContactStage,
    researchContact,
    getWhyThisContact,
    linkContactJob,
    linkContactProject,
    addContactNote,
    markContactReplied,
    toggleContactDnc,
    archiveContact,
    recordWarmIntro,
    mergeDuplicateContacts,
    deleteContact,
    exportContacts,
    draftOutreach,
    getOutreachStrategy,
    shortenOutreachDraft,
    makeOutreachMoreDirect,
    changeOutreachTone,
    rewriteOutreachSelection,
    updateOutreachStatus,
    validateOutreachDraft,
    getOutreachHistory,
    analyseReply,
    draftReply,
    getOutreachPipeline,
    getWeeklyProgress,
    updateWeeklyGoal,
    checkDuplicateContact,
    listReminders,
    createReminder,
    updateReminder,
    deleteReminder,
    getTodayActions,
    classifyOrchestratorRequest,
    runOrchestratorTask,
    resumeOrchestratorTask,
    getOrchestratorRun,
    getNextBestActions,
    updateNextBestActionStatus,
    recordPrivacyConsent,
    getPrivacyConsents,
    exportUserData,
    deleteAllUserData,
    runRagBenchmark,
    runExtractionBenchmark,
    runAgentBenchmark,
    recordAuditTrace,
    getSystemMetrics,
    getUserQuota
  };
})();

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { ApiClient };
}
