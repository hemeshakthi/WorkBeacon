# Ark Abroad Career Intelligence (v4.0.0)

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-green.svg)](https://fastapi.tiangolo.com/)
[![Chrome Extension Manifest V3](https://img.shields.io/badge/Chrome-Manifest%20V3-yellow.svg)](https://developer.chrome.com/docs/extensions/mv3/intro/)
[![Compliance](https://img.shields.io/badge/Compliance-GDPR%20%7C%20APP%2011-purple.svg)](https://www.oaic.gov.au/)
[![Anti-Scraping Policy](https://img.shields.io/badge/Platform%20Safety-Zero%20Scraping%20%7C%20Zero%20Auto--Send-red.svg)](https://www.linkedin.com/legal/user-agreement)

**Ark Abroad Career Intelligence** is a production-grade, source-grounded Chrome Side Panel extension and FastAPI backend companion engineered for candidates navigating the Australian professional employment and work-rights landscape.

Unlike brittle scraping tools or generic LLM wrappers, Ark Abroad is built strictly on **evidence-grounded candidate facts**, **deterministic Australian migration knowledge retrieval**, **transparent quality gates**, and **strict platform safety boundaries** (zero DOM scraping, zero account automation, zero auto-send).

---

## Key Capabilities

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      ARK ABROAD ARCHITECTURAL OVERVIEW                       │
├─────────────────────────────────────┬───────────────────────────────────────┤
│         CHROME EXTENSION            │            FASTAPI BACKEND            │
│       (Manifest V3 Side Panel)      │          (Port 8000 / SQLite / PG)    │
├─────────────────────────────────────┼───────────────────────────────────────┤
│  • Persistent Side Panel Workflow   │  • Unified Candidate Identity (ID 1)  │
│  • ActiveTab User-Triggered Context │  • Cautious Australian Work Rights    │
│  • 153 Active Interactive Controls  │  • Hybrid Dense + Sparse RAG Engine   │
│  • Client-Side Tab Draft Isolation  │  • Ark Outreach Copilot (8 Types)     │
│  • Multi-Employer Fortnight Tracker │  • Deterministic Quality Gate Checks  │
│  • Relationship CRM Pipeline (CRM)  │  • Reply Intent Classifier (11 Types) │
│  • Zero LocalStorage (Storage API)  │  • 3-State Resilient Circuit Breaker  │
│  • Offline & Disconnect Resilience  │  • Pseudonymous Observability Tracing │
│  • GDPR / APP 11 Data Sovereignty   │  • Complete Cascading Data Erasure    │
└─────────────────────────────────────┴───────────────────────────────────────┘
```

### 1. Unified Candidate Intelligence & Verified Proof
- Single source of truth for candidate identity facts, tertiary education, career goals, and project cards.
- **Evidence Status Boundary**: Candidate claims default to `unconfirmed`. Only `confirmed` technical evidence with verified proof links is permitted into AI outreach drafting prompts.

### 2. Australian Work-Rights & Visa Intelligence
- Versioned knowledge retrieval across Home Affairs instruments, Fair Work standards, and Jobs & Skills Australia publications.
- **Condition 8105 Fortnightly Work-Hour Tracker**: Multi-employer shift logging with calendar break detection and automated compliance verification.
- **Strict Legal Boundary**: The system explicitly provides informational workflow support, **never legal migration advice or eligibility guarantees**. VEVO remains the sole authoritative source.

### 3. User-Controlled Context Capture (Zero-Scraping)
- Operates strictly within LinkedIn User Agreements and Chrome security sandboxes.
- **`activeTab` Metadata Only**: Reads only the URL and page title upon explicit user click.
- Completely eliminates background DOM harvesting, hidden element reads, automated scrolling, auto-connecting, or unsolicited message broadcasting.

### 4. Ark Outreach Strategy & Deterministic Quality Gate
- Implements the 8-type Ark Abroad outreach taxonomy (`Informational Chat`, `Alumni First Contact`, `Technical Conversation`, etc.).
- **Deterministic Quality Gate**: Every generated draft is validated against hard rules:
  - Strict length limit: **Under 100 words** for first-contact messages.
  - Exactly **ONE** genuine, answerable technical question.
  - **Zero premature asks**: No job demands, referral requests, or unsolicited resume links to strangers.
- **Zero Auto-Send**: The extension prepares drafts and provides human review checkpoints; it never transmits messages directly.

### 5. Reply Copilot & Relationship Memory
- Deterministically classifies inbound replies across 11 canonical intents (meeting offers, requests for background, headcount freezes, polite declines, OOO auto-replies, and opt-outs).
- Advances relationship stages (`draft` ➔ `copied` ➔ `sent_user_confirmed` ➔ `replied_user_confirmed` ➔ `conversation` ➔ `referral_discussion`).
- Durable reminders scheduled via Chrome Alarms that persist across worker suspensions and browser restarts.

### 6. Privacy, Security & Observability
- **Data Minimisation & APPs / GDPR Compliance**: Complete data export and cascading purge across SQL, Qdrant vectors, and local caches.
- **Strict PII Redaction**: Hashed pseudonymous identifiers (`usr_...`); automatic masking of Bearer JWTs, passport numbers, VEVO grant IDs, and contact emails.
- **Zero Exposed Secrets**: All AI inference and vector indexing are strictly encapsulated behind the FastAPI backend proxy; no API keys or direct LLM calls exist in client JS.

---

## Quick Start

### 1. Prerequisites
- Google Chrome (v114+)
- Python 3.10+
- Node.js 18+

### 2. Install & Start Backend
```bash
git clone <repo-url>
cd "linkedin extention"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
API Documentation will be live at `http://localhost:8000/docs`.

### 3. Load Chrome Extension
1. Open Chrome and go to `chrome://extensions/`.
2. Enable **Developer mode** (top right).
3. Click **Load unpacked** and select the repository root folder.
4. Pin the extension and click the icon to open the Side Panel.

For complete verification instructions, see [INSTALL.md](file:///c:/Users/Shakthi%20Vyas/Downloads/linkedin%20extention/INSTALL.md).

---

## Verification & Test Results

```bash
# Python Backend Suite (118 tests across 11 modules)
python -m unittest discover -s tests -p "test_*.py"
Ran 118 tests in 7.214s ... OK (100% passing)

# Client Lifecycle & Side Panel Suite (10 suites)
node tests/test_phase1.js
node tests/test_phase4_client_context.js
node tests/test_phase5_client_visa.js
node tests/test_phase6_client_rag.js
node tests/test_phase7_client_network.js
node tests/test_phase8_client_copilot.js
node tests/test_phase9_client_pipeline.js
node tests/test_phase10_client_assistant.js
node tests/test_phase11_client_eval_security.js
node tests/test_phase12_client_lifecycle.js
All 67 client assertion suites passed.

# Security & Compliance Audits
python audit_scripts/scan_secrets.py         -> [PASS] 0 keys/direct AI calls in JS
python audit_scripts/audit_controls.py       -> [PASS] 153/153 buttons wired, 0 null-refs
python audit_scripts/audit_ui_control_sweep.py -> [PASS] Exhaustive inventory generated
python audit_scripts/audit_claim_gate.py     -> [PASS] Unconfirmed claims guarded
python audit_scripts/audit_log_redaction.py  -> [PASS] Zero PII/JWT logged
python audit_scripts/audit_rls_phase3.py     -> [PASS] Multi-tenant isolation verified
python audit_scripts/audit_db_sync.py        -> [PASS] DB round-trip consistency verified
python audit_scripts/audit_integration_B.py  -> [PASS] Phase 4-6 integration verified
node audit_scripts/audit_client_resilience.js -> [PASS] Draft isolation verified
```

---

## Documentation Index

- [Installation Guide](file:///c:/Users/Shakthi%20Vyas/Downloads/linkedin%20extention/INSTALL.md)
- [API Documentation](file:///c:/Users/Shakthi%20Vyas/Downloads/linkedin%20extention/docs/API_DOCUMENTATION.md)
- [Data Dictionary & Database Schema](file:///c:/Users/Shakthi%20Vyas/Downloads/linkedin%20extention/docs/DATA_DICTIONARY_AND_DB.md)
- [UI Control Inventory](file:///c:/Users/Shakthi%20Vyas/Downloads/linkedin%20extention/docs/UI_CONTROL_INVENTORY.md)
- [Privacy Operations & Data Deletion Guide](file:///c:/Users/Shakthi%20Vyas/Downloads/linkedin%20extention/docs/PRIVACY_DATA_DELETION_GUIDE.md)
- [Evaluation & Benchmark Report](file:///c:/Users/Shakthi%20Vyas/Downloads/linkedin%20extention/docs/EVALUATION_REPORT.md)
- [Risk Register & Known Limitations](file:///c:/Users/Shakthi%20Vyas/Downloads/linkedin%20extention/docs/RISK_REGISTER_AND_LIMITATIONS.md)
- [Loom Walkthrough Script](file:///c:/Users/Shakthi%20Vyas/Downloads/linkedin%20extention/docs/LOOM_SCRIPT.md)
- [Reviewer Handoff & Rollback Guide](file:///c:/Users/Shakthi%20Vyas/Downloads/linkedin%20extention/docs/HANDOFF.md)
