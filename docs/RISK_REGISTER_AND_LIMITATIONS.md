# Ark Abroad Career Intelligence - Risk Register & Known Limitations

This document provides a truthful assessment of platform boundaries, operational risks, known edge cases, and deliberately deferred features.

---

## 1. Platform & Regulatory Boundaries

### 1.1 Anti-Scraping & Platform Security
- **LinkedIn Terms of Service**: Third-party automation, automated connection requests, mass messaging, and background DOM scraping are strictly prohibited.
- **Architectural Mitigation**: Ark Abroad does **not** scrape LinkedIn DOM, run hidden scripts, or automate user activity. It reads only the active tab URL and title upon an explicit user click (`activeTab`). All contact notes and job descriptions are manually pasted and verified by the candidate.

### 1.2 Migration & Legal Advice Boundary
- **Migration Act 1958 (Cth)**: Providing individual migration advice in Australia requires registration as an Australian Migration Agent (OMARA) or legal practitioner.
- **Architectural Mitigation**: The product explicitly provides **informational workflow support only**. It never guarantees visa eligibility, grants, or employer sponsorship outcomes. The Department of Home Affairs VEVO system is documented as the sole authoritative source.

### 1.3 Zero Auto-Send & Human-in-the-Loop
- To prevent accidental transmission or account compromise, the extension **never auto-sends** emails or LinkedIn InMails.
- Drafting, copying, and sending are separated into distinct user actions:
  `draft` ➔ `copied` ➔ `sent_user_confirmed`.

---

## 2. Risk Register

| Risk ID | Category | Description | Likelihood | Impact | Built-in Mitigation |
|---|---|---|---|---|---|
| **R-01** | Privacy | Leakage of candidate resume or contact PII into logs or shared vector embeddings | Low | High | SHA-256 pseudonymous identifiers (`usr_...`); automated regex redaction of Bearer JWTs, passport numbers, VEVO IDs, and emails. Private chunks isolated in Qdrant with tenant filters. |
| **R-02** | Security | Prompt injection attacks via untrusted web text or job descriptions | Medium | Medium | Server-side `ToolRegistry.sanitize_as_data` regex stripping prompt overrides; output validated strictly against Pydantic schemas. |
| **R-03** | Compliance | Candidate relies on tool for student fortnightly hour limits during semester | Medium | High | Monday-starting fortnightly calculation; multi-employer aggregation; statutory Condition 8105 disclaimers; course calendar session status prompts. |
| **R-04** | Operational | Third-party LLM API rate-limiting or provider outage | Medium | Medium | 3-state Circuit Breaker (`CLOSED` ➔ `OPEN` ➔ `HALF_OPEN`), exponential backoff with jitter, local deterministic template generation fallback. |
| **R-05** | Reliability | Browser suspension or tab crash mid-drafting | Medium | Low | Active drafts saved per-tab key in `chrome.storage.local`. Unsent drafts survive panel closures, service worker restarts, and browser restarts. |

---

## 3. Known Limitations & Edge Cases

1. **Client Browser Permissions**:
   The extension requires the `sidePanel` and `activeTab` permissions. If a candidate uses an unsupported browser (e.g. Chrome versions prior to v114), the Side Panel API will not be available.
2. **VEVO Automation Not Supported**:
   The extension does not automatically scrape VEVO by logging into candidate accounts, as this would violate Home Affairs credential security standards. Candidates manually verify their grant record in VEVO and record the outcome.
3. **Local Vector Search Dependencies**:
   While structured data runs on SQLite or PostgreSQL, full vector search requires a running Qdrant instance. If Qdrant is unavailable, the backend gracefully falls back to deterministic keyword matching and static legal instrument lookups.

---

## 4. Deliberately Deferred Features (Roadmap)

The following features were intentionally excluded from this release to maintain security, compliance, and strict human review:
- **Direct Mailbox / Gmail OAuth Sync**: Deferred until security review of Google API scopes is completed.
- **Direct LinkedIn Messaging API**: Deferred pending LinkedIn Partner API enterprise access.
- **Automated AI Visa Adjudication**: Explicitly rejected per Australian migration compliance principles.
- **Auto-Fill Application Forms**: Deferred to prevent submission of unverified candidate claims.
