# Ark Abroad Career Intelligence - Privacy & Data Deletion Guide

This document outlines the privacy design, compliance standards (GDPR and Australian Privacy Principles / APP 11), data minimization practices, and procedures for complete data export and cascading erasure.

---

## 1. Compliance Framework

Ark Abroad Career Intelligence processes candidate career facts, resume text, target job postings, and professional communications. The product complies with:
- **Australian Privacy Principles (APPs)** under the *Privacy Act 1988 (Cth)*, specifically:
  - **APP 1**: Open and transparent management of personal information.
  - **APP 3**: Collection of solicited personal information (strictly user-entered).
  - **APP 6**: Use or disclosure of personal information (never sold or used for public training).
  - **APP 11**: Security and destruction/de-identification of personal information.
- **General Data Protection Regulation (GDPR)**:
  - **Article 15**: Right of access by the data subject.
  - **Article 17**: Right to erasure ("Right to be forgotten").
  - **Article 20**: Right to data portability.

---

## 2. Data Minimization Principles

1. **Zero Automated Profile Harvesting**:
   The Chrome extension never scrapes LinkedIn DOM structures, auto-scrolls, or collects profiles in bulk. Only the active tab URL and title are read upon explicit user invocation. All notes are manually pasted by the candidate.
2. **Exclusion of High-Sensitivity Visa Credentials**:
   The system never asks for, records, or stores passport numbers, VEVO grant numbers, or Department of Home Affairs login credentials.
3. **Candidate Evidence Confirmation Boundary**:
   Unconfirmed resume claims are kept private and strictly guarded from AI outreach generation prompts. Only claims marked `confirmed` with verified proof links are cited.
4. **Redacted Telemetry & Audit Logs**:
   Execution traces never log raw resumes, full private email bodies, or API tokens. User identities are pseudonymized using SHA-256 (`usr_...`).

---

## 3. Data Subject Operations

### 3.1 Granular Consent Management
Candidates can grant or revoke consent per data category at any time:
- `resume_parsing`: Extracting profile fields from uploaded resumes.
- `pasted_email_processing`: Analyzing inbound professional replies.
- `company_research`: Querying allowed public sources for employer intelligence.
- `analytics`: Aggregated usage and latency benchmarking.

**Endpoint**:
```http
POST /v1/privacy/consent
Content-Type: application/json

{
  "consent_type": "resume_parsing",
  "granted": true
}
```

### 3.2 Data Portability & Export
Candidates can download a full, uncorrupted JSON export of their entire stored footprint.

**Endpoint**:
```http
POST /v1/privacy/export
```
**Side Panel UI**:
Navigate to **Settings** ➔ **Data Sovereignty** ➔ Click **Export All My Data (JSON)**.

---

## 4. Complete Cascading Deletion ("Delete All Data")

When a candidate requests complete deletion, the system executes a permanent, cascading purge across all storage layers:

```
┌─────────────────────────────────────────────────────────────┐
│                 CASCADE PURGE WORKFLOW                      │
├─────────────────────────────────────────────────────────────┤
│  1. PostgreSQL / SQLite:                                    │
│     DELETE FROM users WHERE id = :user_id                   │
│     Cascades automatically to:                              │
│       • candidate_profiles                                  │
│       • projects, educations, experiences, goals            │
│       • work_rights_profiles, work_shifts                   │
│       • jobs, contacts, outreach_records, reminders         │
│       • workflow_runs, privacy_consents, user_usage_quotas  │
│  2. Qdrant Vector Database:                                 │
│     Delete all private candidate vector points matching     │
│     filter: { "user_id": :user_id }                         │
│  3. Supabase Storage / File Store:                          │
│     Purge uploaded candidate resume files from bucket       │
│  4. Local Chrome Storage:                                   │
│     ClientStateRepository.clearAllLocalData()               │
│     Wipes all cache keys from chrome.storage.local          │
└─────────────────────────────────────────────────────────────┘
```

**Endpoint**:
```http
POST /v1/privacy/delete-all
```

**Response**:
```json
{
  "user_id": "usr_candidate_id",
  "status": "deleted",
  "sql_records_purged": 24,
  "storage_files_purged": 1,
  "vector_chunks_purged": 8,
  "cache_entries_cleared": 12,
  "timestamp": "2026-11-22T04:12:00Z"
}
```

---

## 5. Verification SQL Query
To verify that zero orphaned records remain after deletion:
```sql
SELECT 
    (SELECT COUNT(*) FROM candidate_profiles WHERE user_id = :user_id) AS profiles,
    (SELECT COUNT(*) FROM projects WHERE user_id = :user_id) AS projects,
    (SELECT COUNT(*) FROM contacts WHERE user_id = :user_id) AS contacts,
    (SELECT COUNT(*) FROM jobs WHERE user_id = :user_id) AS jobs,
    (SELECT COUNT(*) FROM outreach_records WHERE user_id = :user_id) AS outreach,
    (SELECT COUNT(*) FROM reminders WHERE user_id = :user_id) AS reminders;
```
*Expected: All counts return 0.*
