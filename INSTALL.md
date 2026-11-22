# Ark Abroad Career Intelligence - Clean Installation Guide

This document provides step-by-step instructions for installing and running the complete Ark Abroad Career Intelligence system (Chrome Extension + FastAPI Backend) from a clean environment.

---

## 1. Prerequisites

Ensure you have the following installed on your machine:
- **Google Chrome** (v114+ with Side Panel API support)
- **Python 3.10+** (Python 3.11 or 3.12 recommended)
- **Node.js 18+** & **npm**

---

## 2. Backend Installation & Setup

### 2.1 Navigate to the Repository Root
```bash
cd "c:\Users\Shakthi Vyas\Downloads\linkedin extention"
```

### 2.2 Create & Activate Python Virtual Environment
```bash
# Windows PowerShell
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
```

### 2.3 Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2.4 Configure Environment Variables
Copy the provided `.env.example` to `.env`:
```bash
cp .env.example .env
```
For local offline verification, the default SQLite database (`sqlite:///./ark_career_intel.db`) and mock Supabase JWT configuration in `.env.example` run out of the box without external cloud dependencies.

### 2.5 Run Database Migrations
Apply the standard SQL migrations (001 through 011):
```bash
python -c "from backend.app.database import Base, engine; Base.metadata.create_all(bind=engine)"
```

### 2.6 Start the FastAPI Backend Server
```bash
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
Verify the server is running by opening:
- Health check: `http://localhost:8000/health`
- Interactive OpenAPI Docs: `http://localhost:8000/docs`

---

## 3. Chrome Extension Installation (Side Panel)

### 3.1 Open Extensions Manager in Chrome
Open Google Chrome and navigate to:
```text
chrome://extensions/
```

### 3.2 Enable Developer Mode
Toggle the **Developer mode** switch in the top-right corner to **ON**.

### 3.3 Load Unpacked Extension
1. Click the **Load unpacked** button in the top-left.
2. Select the repository root folder:
   `C:\Users\Shakthi Vyas\Downloads\linkedin extention`
3. Verify that **Ark Abroad Career Intelligence v4.0.0** appears in your extensions list.

### 3.4 Open the Side Panel
1. Click the Extensions puzzle piece icon in Chrome's toolbar and pin **Ark Abroad Career Intelligence**.
2. Click the extension icon. The Side Panel opens persistently on the right-hand side of your browser.
3. If clicking the icon opens the popup launcher, click **Open Persistent Side Panel**.

---

## 4. Verification & Testing

### 4.1 Run Complete Backend Regression Suite
```bash
python -m unittest discover -s tests -p "test_*.py"
```
*Expected: 118+ tests passing in ~7-10 seconds.*

### 4.2 Run Complete Chrome Client Test Suites
```bash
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
```

### 4.3 Run Security & Integration Audits
```bash
python audit_scripts/scan_secrets.py
python audit_scripts/audit_controls.py
python audit_scripts/audit_ui_control_sweep.py
python audit_scripts/audit_claim_gate.py
python audit_scripts/audit_log_redaction.py
python audit_scripts/audit_rls_phase3.py
python audit_scripts/audit_db_sync.py
python audit_scripts/audit_integration_B.py
node audit_scripts/audit_client_resilience.js
```
*Expected: All audits report [AUDIT PASS] with 0 issues.*

---

## 5. Walkthrough of User Scenarios

1. **Scenario A (Candidate Setup)**:
   - Navigate to the **Profile** tab in the Side Panel.
   - Confirm identity facts and review project evidence cards.
   - Navigate to **Today** tab: observe readiness score and Next Best Actions.

2. **Scenario B (LinkedIn Professional Contact)**:
   - Open any public LinkedIn profile (e.g., `linkedin.com/in/sample`).
   - In Side Panel **Network** tab, click **Use This Tab**.
   - Notice: Only URL and title metadata are captured. Manually paste professional notes.
   - Click **Add Contact**, click **Draft Outreach**, choose **Informational Chat**, and verify the Ark quality gate passed chips (under 100 words, 1 question, no job ask).
   - Click **Copy Draft**, then manually click **Mark as Sent**.

3. **Scenario C (Australian Job & Work-Rights)**:
   - In **Jobs** tab, click **Use This Tab** or paste a job description.
   - Click **Analyse Opportunity**: view extracted mandatory vs. preferred requirements and candidate match.
   - Note the clear disclaimer: *Information and workflow support only, not formal legal migration advice.*

4. **Scenario D (Inbound Reply & Next Best Action)**:
   - In **Network / Messages** tab, click **Paste Reply**.
   - Paste inbound text (e.g., *"Happy to chat about our distributed consensus pipelines next Tuesday."*).
   - Click **Analyse Inbound Reply**: observe deterministic intent classification (`positive interest`).
   - Click **Generate Grounded Reply Draft**, create a follow-up reminder, and observe the Next Best Action updated on the **Today** screen.
