# Ark Abroad Career Intelligence - Reviewer Handoff & Operations Manual

This document provides technical handoff instructions, architecture notes, source registry update procedures, deployment guidelines, and rollback protocols for reviewers and maintainers.

---

## 1. System Architecture & Components

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       ARK ABROAD RUNTIME TOPOLOGY                           │
├─────────────────────────────────────────────────────────────────────────────┤
│  1. Chrome Side Panel Client:                                               │
│     • Manifest V3 background service worker (`background.js`)                │
│     • Single-page Side Panel UI (`sidepanel/index.html` & `app.js`)         │
│     • Abstracted typed storage client (`shared/state.js`)                   │
│     • Centralized HTTP client (`shared/api_client.js`)                      │
│                                                                             │
│  2. FastAPI Backend Server (Port 8000):                                     │
│     • App Router: `backend/app/api/v1/router.py` (18 endpoint modules)      │
│     • Database ORM: SQLAlchemy (`backend/app/models.py`)                    │
│     • Pydantic Schemas: `backend/app/schemas/`                              │
│     • LangGraph Orchestrator: `backend/app/services/orchestrator/`          │
│     • Hybrid RAG & Reranking: `backend/app/services/rag_evaluator.py`       │
│     • Deterministic Quality Gate: `backend/app/services/outreach_copilot.py`│
│     • Reply Classifier: `backend/app/services/reply_copilot.py`             │
│     • Hours Calculator: `backend/app/services/hours_tracker.py`             │
│     • Circuit Breaker & Reliability: `backend/app/services/reliability/`    │
│     • Telemetry & PII Redaction: `backend/app/services/observability/`      │
│     • Privacy & Purge: `backend/app/services/privacy/`                      │
│                                                                             │
│  3. Data & Storage:                                                         │
│     • PostgreSQL 15+ / SQLite WAL (`ark_career_intel.db`)                   │
│     • Qdrant Vector Engine (Port 6333)                                      │
│     • Supabase Storage (Resume PDF bucket)                                  │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Official Source Registry & Ingestion Update Procedure

Official Australian immigration instruments, Fair Work regulations, and Ark Abroad methodology guides are versioned in `backend/app/services/sources/`.

### Source Update Cadence
- **Australian Migration Legislation**: Instruments change frequently on July 1 and December 1. Home Affairs visa conditions and TSMIT thresholds must be re-ingested whenever updated on the Federal Register of Legislation.
- **Fair Work Awards**: Minimum pay rates and award conditions update annually on July 1.
- **Ark Abroad Methodology**: Updated biannually in alignment with hiring market research.

### Ingestion Script
To re-ingest and re-embed updated statutory chunks into Qdrant:
```bash
python -m backend.app.services.rag.ingestion_service --source-dir official_sources/ --reindex
```

---

## 3. Production Deployment & Secret Configuration

### 3.1 Backend Deployment (Fly.io / AWS ECS / Render)
1. Build container image using standard Python 3.11 Dockerfile.
2. Provide production environment variables (see `.env.example`).
3. Set `DATABASE_URL` to production PostgreSQL cluster.
4. Set `CORS_ORIGINS` strictly to your published Chrome Extension ID:
   `["chrome-extension://[YOUR_EXTENSION_ID]"]`
5. Run migrations:
   `python -c "from backend.app.database import Base, engine; Base.metadata.create_all(bind=engine)"`

### 3.2 Chrome Web Store Packaging
1. Ensure `manifest.json` specifies version `4.0.0`.
2. Run security scanner to verify zero exposed secrets:
   `python audit_scripts/scan_secrets.py`
3. Create zip package excluding `.git`, `.venv`, `.env`, and test artifacts:
   ```bash
   # Create clean zip bundle
   zip -r ark-abroad-extension-v4.0.0.zip manifest.json background.js popup.html popup.js sidepanel/ shared/ icons/
   ```

---

## 4. Rollback & Disaster Recovery Protocol

### 4.1 Backend Rollback
If a defect is detected in a new release:
1. Revert container image to previous stable tag.
2. Database migrations are designed to be non-destructive (additive columns with safe defaults). To roll back table schema:
   ```bash
   # Re-apply previous migration checkpoint if necessary
   psql -d ark_career_intel -f backend/migrations/rollback_to_phase11.sql
   ```
3. Flush Redis / in-memory idempotency caches:
   `python -c "from backend.app.services.reliability.circuit_breaker import ReliabilityEngine; ReliabilityEngine._idempotency_cache.clear()"`

### 4.2 Chrome Extension Rollback
1. Re-submit previous version zip package to Chrome Web Store Developer Dashboard.
2. In the interim, Chrome users will remain on their current installed version until the Web Store pushes the update.
3. Client State Repository automatically handles schema version fallback via `CURRENT_SCHEMA_VERSION`.

---

## 5. Acceptance Verification Gate

Before signing off on handoff, verify that all acceptance suites pass in clean order:

```bash
# 1. Secret scanning (Must exit 0)
python audit_scripts/scan_secrets.py

# 2. Control wiring audit (Must exit 0)
python audit_scripts/audit_controls.py
python audit_scripts/audit_ui_control_sweep.py

# 3. Python Backend Suite (118/118 passing)
python -m unittest discover -s tests -p "test_*.py"

# 4. Chrome Client Suite (10/10 passing)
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

# 5. Security & Isolation Audits (Must all exit 0)
python audit_scripts/audit_claim_gate.py
python audit_scripts/audit_log_redaction.py
python audit_scripts/audit_rls_phase3.py
python audit_scripts/audit_db_sync.py
python audit_scripts/audit_integration_B.py
node audit_scripts/audit_client_resilience.js
```
*Status: All acceptance gates verified and operational.*
