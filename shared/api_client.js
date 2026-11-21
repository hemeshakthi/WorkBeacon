'use strict';

/**
 * Ark Abroad Backend API Client (Phase 2)
 * Connects the Chrome Side Panel to the FastAPI / Supabase authenticated backend.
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
    const headers = {
      'Content-Type': 'application/json',
      ...(options.headers || {})
    };

    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 6000);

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

  // API Methods
  async function checkHealth() {
    try {
      const res = await fetch('http://127.0.0.1:8000/health', { method: 'GET' });
      return res.ok;
    } catch (_) {
      return false;
    }
  }

  async function getProfile() {
    return request('/me/profile');
  }

  async function updateProfile(data) {
    return request('/me/profile', {
      method: 'PATCH',
      body: JSON.stringify(data)
    });
  }

  async function listProjects() {
    return request('/projects');
  }

  async function createProject(project) {
    return request('/projects', {
      method: 'POST',
      body: JSON.stringify(project)
    });
  }

  async function captureJob(job) {
    return request('/jobs/capture', {
      method: 'POST',
      body: JSON.stringify(job)
    });
  }

  async function analyseJob(jobId) {
    return request(`/jobs/${jobId}/analyse`, {
      method: 'POST'
    });
  }

  async function getWorkRights() {
    return request('/work-rights/profile');
  }

  async function logWorkShift(shift) {
    return request('/work-rights/shifts', {
      method: 'POST',
      body: JSON.stringify(shift)
    });
  }

  async function listContacts() {
    return request('/contacts');
  }

  async function createContact(contact) {
    return request('/contacts', {
      method: 'POST',
      body: JSON.stringify(contact)
    });
  }

  async function updateContactStage(contactId, stage) {
    return request(`/contacts/${contactId}/stage`, {
      method: 'PATCH',
      body: JSON.stringify({ stage })
    });
  }

  async function draftOutreach(payload) {
    return request('/outreach/draft', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }

  async function analyseReply(payload) {
    return request('/replies/analyse', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
  }

  async function getTodayActions() {
    return request('/today/actions');
  }

  return {
    getAuthToken,
    setAuthToken,
    checkHealth,
    getProfile,
    updateProfile,
    listProjects,
    createProject,
    captureJob,
    analyseJob,
    getWorkRights,
    logWorkShift,
    listContacts,
    createContact,
    updateContactStage,
    draftOutreach,
    analyseReply,
    getTodayActions
  };
})();

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { ApiClient };
}
