<div align="center">

# WorkBeacon 🧭

**Evidence-Grounded Career Intelligence, Statutory Work-Rights Compliance & Policy-Safe Outreach Engine**

*Stop guessing visa rules, risking LinkedIn bans, or sending hallucinated AI spam. WorkBeacon turns verified engineering proof and versioned government instruments into high-signal career workflows right inside Chrome's Side Panel.*

[![Chrome MV3](https://img.shields.io/badge/Chrome-Manifest%20V3%20Side%20Panel-4285F4?style=flat-square&logo=googlechrome&logoColor=white)](https://developer.chrome.com/docs/extensions/mv3/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/Orchestration-16--Node%20LangGraph-1C3C3C?style=flat-square)](https://langchain-ai.github.io/langgraph/)
[![Hybrid RAG](https://img.shields.io/badge/RAG-Dense%20%2B%20BM25%20%2B%20RRF%20Rerank-FF6F00?style=flat-square)](https://qdrant.tech/documentation/hybrid-queries/)
[![Privacy](https://img.shields.io/badge/Privacy-RLS%20%7C%20GDPR%20%7C%20APPs-6B46C1?style=flat-square)](https://www.oaic.gov.au/)
[![Tests](https://img.shields.io/badge/Test%20Suite-125%20Python%20%2B%2010%20JS%20Suites-2EA44F?style=flat-square)](#verification--test-coverage)

</div>

---

## 🎯 The Elevator Pitch

**WorkBeacon** is a full-stack, multi-agent AI career operating system built as a **persistent Chrome Manifest V3 Side Panel** backed by a **FastAPI + LangGraph orchestration server**, **Hybrid Dense/Sparse RAG**, and **multi-tenant PostgreSQL/Qdrant storage**.

It helps candidates and international graduates navigate technical job markets (with deep specialization in Australian migration & workplace compliance) by enforcing **three non-negotiable engineering guarantees**:

1. **Zero Hallucinated Claims** — Outbound messages and job matches can only cite *user-confirmed* portfolio projects and repositories backed by provenance envelopes.
2. **Zero Account Risk** — Zero DOM scraping, zero auto-scrolling, and zero auto-sending. Uses passive, user-triggered `activeTab` metadata capture and copy-to-clipboard human review checkpoints.
3. **Deterministic Legal & Quality Guardrails** — Statutory work-hour limits, overlapping fortnight windows, and outreach constraints (word count, question count, forbidden cold asks) are enforced deterministically in code, not left to LLM probability.

---

## 🔥 The Problem (Why Existing Solutions Break)

Modern job seekers and international talent face a fragmented, high-risk tooling landscape:

| Pain Point | How Existing Tools Fail | Real-World Consequence |
| :--- | :--- | :--- |
| **Generic AI Outreach Wrappers** | Send verbose, 300-word templated pitches asking strangers for referrals on day one or inventing fake shared context. | <10% reply rates, damaged professional reputation, and unverified resume claims. |
| **Brittle LinkedIn Scrapers** | Inject hidden content scripts, auto-scroll feeds, harvest DOM selectors (`.pv-top-card`), and auto-send DMs. | Permanent LinkedIn account restrictions and fragile extensions that break on UI updates. |
| **LLM Hallucinations on Compliance** | General chatbots confuse outdated 40h caps with current 48h student rules or miscalculate pay cycles. | Accidental visa breaches (Condition 8105 violations) or falling into unlawful unpaid internships. |
| **Stateless Popup UX** | Traditional browser popups close on outside click, losing unsent drafts and losing state on worker suspension. | Lost candidate work and repetitive re-entry of resume, visa, and job context. |

---

## 💡 The Solution & Product USPs (Unfair Advantages)

WorkBeacon treats career orchestration as a **stateful, verifiable distributed system** rather than a chat prompt wrapper:

| Capability Dimension | Typical Chrome AI Extension | **WorkBeacon Architecture** |
| :--- | :--- | :--- |
| **Browser Architecture** | Ephemeral Popup + `localStorage` | **Persistent MV3 Side Panel** with tab-isolated `chrome.storage.local` draft recovery |
| **Data Extraction** | Hidden DOM scraping & auto-scroll | **Policy-Safe Passive Capture** (user click $\to$ URL/title metadata only + manual context gate) |
| **Orchestration** | Single monolithic LLM call | **16-Node LangGraph Engine** with checkpoint/resume, human approval interrupts & fast-path bypass |
| **Knowledge Retrieval** | Naive cosine similarity RAG | **6-Corpus Hybrid RAG** (384-dim Dense + BM25 Exact-Code Boost + RRF $k=60$ + Reranker + SHA-256 citations) |
| **Outreach Control** | Free-form generation + auto-send bots | **Deterministic Quality Gate** (<100w, 1 question, verified proof IDs, 1 bounded repair) + **Zero Auto-Send** |
| **Work-Rights Math** | LLM arithmetic guesses | **Statutory Rolling-Window Oracle** (Monday-start overlapping Window A & B + break calendar guard) |
| **Security & Privacy** | API keys hardcoded in browser JS | **Server-Side Proxy**, JWT + PostgreSQL RLS tenant isolation, PII log redaction, cascading delete |

---

## 🏗️ System Architecture

WorkBeacon decouples browser UX, AI orchestration, deterministic rule engines, and multi-tenant persistence across a fault-tolerant 4-layer architecture:

```mermaid
flowchart TB
    subgraph Client ["Chrome Extension (Manifest V3)"]
        SP["Persistent Side Panel UI<br/>(8 Workspaces · 161 Wired Controls)"]
        BG["Service Worker (background.js)<br/>(Passive activeTab · Chrome Alarms)"]
        ST["chrome.storage.local<br/>(Per-Tab Draft Isolation · Offline Cache)"]
        SP <--> BG
        SP <--> ST
    end

    subgraph Gateway ["FastAPI Backend Proxy (Port 8000 /v1)"]
        AUTH["JWT Auth + Rate Limiter + PII Redactor"]
        CB["3-State Circuit Breaker & Idempotency Store"]
        ROUTER["Adaptive Intent Router<br/>(Fast-Path Deterministic vs. Multi-Step Graph)"]
        AUTH --> CB --> ROUTER
    end

    subgraph Agents ["16-Node LangGraph & Specialist Engines"]
        ORCH["Orchestrator StateGraph<br/>(Checkpointer + Human Approval Interrupt)"]
        MATCH["7-Dim Job & Evidence Matcher"]
        VISA["Condition 8105 Fortnight Oracle<br/>& Fair Work Analyzer"]
        COPILOT["Outreach Strategist & Reply Copilot<br/>(Deterministic Quality Gate)"]
        ORCH --> MATCH & VISA & COPILOT
    end

    subgraph Data ["Canonical Storage & Hybrid Retrieval"]
        SQL[("PostgreSQL (Supabase RLS) / SQLite<br/>Profiles · Jobs · CRM · Shifts · Traces")]
        VEC[("Qdrant Hybrid Index<br/>Dense 384-dim + Sparse BM25<br/>6 Isolated Collections")]
        SRC["Versioned Statutory Registry<br/>(SHA-256 Verified Official Sources)"]
    end

    BG -->|"Bearer JWT (Zero Client Secrets)"| AUTH
    ROUTER -->|"Simple Rewrites / Lookups"| COPILOT
    ROUTER -->|"Complex Multi-Entity Tasks"| ORCH
    MATCH & COPILOT <--> SQL
    VISA <--> SRC
    ORCH <--> VEC
```

---

## 🔄 Core Engineering Workflows & Flowcharts

### 1. Hybrid Dense + Sparse RAG with SHA-256 Statutory Grounding

Standard vector search fails when users query exact statutory codes (`8105`, `485`, `482`, `ANZSCO 261313`) or salary thresholds (`$73,150 TSMIT`). WorkBeacon runs parallel semantic and lexical search with tenant pre-filtering and cryptographic passage verification:

```mermaid
flowchart LR
    Q["User Query + JWT Scope"] --> SAN["Prompt Injection Sanitizer<br/>([SANITIZED_INSTRUCTION] Guard)"]
    SAN --> FILT["Pre-Filter Scope<br/>(user_id + Corpus + Active Effective Dates)"]
    
    FILT --> D["Dense Semantic Search<br/>(384-dim Normalized Embeddings)"]
    FILT --> S["Sparse BM25 Search<br/>(k1=1.5, b=0.75 + Exact Code Boost)"]
    
    D --> FUSE["Reciprocal Rank Fusion<br/>(RRF k=60 / DBSF Calibration)"]
    S --> FUSE
    
    FUSE --> RR["Cross-Encoder Reranker<br/>& Parent-Chunk Context Expansion"]
    RR --> CITE["Source-Grounded Synthesizer<br/>+ SHA-256 Content Hash Check"]
    CITE --> OUT["Grounded Answer + Legal Boundary Disclaimer"]
```

* **6 Partitioned Corpora:** `outreach_methodology`, `australia_visa_official`, `australia_employment`, `australia_labour_market`, `company_public_research`, and tenant-isolated `user_private_candidate`.
* **Freshness & Anti-Hallucination:** Superseded rules are filtered out; if a query lacks verified statutory backing, the system returns explicit unknowns instead of fabricating advice.

---

### 2. Evidence-Grounded Outreach & Deterministic Quality Gate

Instead of letting an LLM send unverified claims or premature asks, every outreach draft passes through a strict extract-ground-validate-repair pipeline before human approval:

```mermaid
flowchart TD
    IN["Confirmed Candidate Projects (UUIDs)<br/>+ Contact Context + Saved Job"] --> STRAT["Structured Strategy Builder<br/>(8 Message Types · Cold-Stage Referral Lock)"]
    STRAT --> LLM["Grounded Draft Synthesis<br/>(Tagged Untrusted Context Isolation)"]
    LLM --> GATE{"Deterministic Quality Gate"}
    
    GATE -->|"Pass:<br/>• Words <= 100 (First Contact)<br/>• Questions == 1<br/>• Substring Quote Match<br/>• Zero Job/Referral/Attachment Ask<br/>• Confirmed Evidence IDs Only"| REVIEW["Human Review & Quality Chips<br/>(User Edits Available)"]
    
    GATE -->|"Fail (Attempt 1)"| REPAIR["Bounded Single Repair Pass<br/>(Fix Exact Violation)"]
    REPAIR --> GATE
    REPAIR -->|"Still Failing"| WARN["Surface Explicit Failed Chips<br/>(Never Hide Failures)"]
    
    REVIEW --> COPY["Copy to Clipboard Only<br/>(Status = 'copied')"]
    COPY -->|"User Sends Externally"| SENT["Explicit 'Mark as Sent'<br/>(Status = 'sent_user_confirmed')"]
```

* **Copy $\neq$ Sent:** Copying text to the clipboard never transitions pipeline state to `sent`. Relationship advancement requires explicit user confirmation.
* **Reply Copilot:** Classifies inbound responses across **11 deterministic intent categories** (*positive interest*, *asks background*, *requests portfolio*, *referral offer*, *decline*, *do-not-contact*, *auto-reply*, etc.) and schedules persistent Chrome Alarm follow-ups (automatically suppressed on `DNC` contacts).

---

### 3. Condition 8105 Overlapping Rolling Fortnight Oracle

Under Australian Migration Regulations 1994, student visa work caps (**48 hours per fortnight**) apply across **overlapping Monday-starting 14-day periods**, across **all employers combined**:

```mermaid
flowchart TD
    LOG["Log Shift (Employer + Date + Hours - Break)"] --> BREAK{"Explicit Confirmed<br/>University Break or<br/>Research Degree?"}
    BREAK -->|"No (Exceptions Never Auto-Apply)"| WIN["Compute Contiguous Monday-Start Windows<br/>Aggregate Across All Employers"]
    BREAK -->|"Yes (Calendar Verified)"| UNLIM["Record Under Unlimited Break Bucket<br/>(Capped Hours = 0.0h)"]
    
    WIN --> WA["Window A: Week N-1 + Week N"]
    WIN --> WB["Window B: Week N + Week N+1"]
    
    WA & WB --> CHK{"Max(Window A, Window B) > 48.0h?"}
    CHK -->|Yes| ALERT["Trigger Compliance Alert: limit_reached_100"]
    CHK -->|No| SAFE["Show Safe Capacity Remaining (%)"]
```

---

### 4. Fault-Tolerant Circuit Breaker & Resilience Lifecycle

WorkBeacon never silently fakes completion or drops user drafts during provider outages, rate limits, or Chrome worker restarts:

```mermaid
stateDiagram-v2
    [*] --> CLOSED
    CLOSED --> OPEN : 4 Consecutive Provider Failures (429 / 5xx / Timeout)
    OPEN --> HALF_OPEN : 20s Recovery Window Elapsed
    HALF_OPEN --> CLOSED : Trial Request Succeeds
    HALF_OPEN --> OPEN : Trial Request Fails
    
    note right of OPEN
        Fast-fails requests cleanly.
        Surfaces 'partial' / 'unavailable' UI state.
        Preserves unsent drafts in chrome.storage.local.
    end note
```

---

## 🧩 Core Features & Multi-Agent Architecture

| Agent / Module | Core Responsibility | Engineering & Safety Guarantees |
| :--- | :--- | :--- |
| **Career Assistant Orchestrator** | Unified head router (`"What are you working on?"`) + **Next Best Actions** engine | 16 typed LangGraph nodes, checkpoint/resume on node failure, human approval interrupts, fast-path bypass for simple rewrites |
| **Candidate Profile & Evidence** | Resume parser (PDF/DOCX magic-byte validation), Dual-Track Completeness, Project Cards | Claims default to `unconfirmed`; provenance envelopes tie every skill/bullet to `project_id` and `profile_version` |
| **Job & Fit Intelligence** | Passive job capture, requirement taxonomy parser, 7-dimension candidate match, multi-job compare | Profile edits bump `profile_version` and mark prior job matches stale; missing evidence stays explicit (`no evidence recorded`) |
| **Work-Rights & Visa Oracle** | Condition 8105 hours tracker, VEVO verification logger, Fair Work s.12 reviewer, Visa Pathway Explorer | Zero passport/grant credential storage; official `immi.homeaffairs.gov.au` / `legislation.gov.au` sources only; zero legal verdicts |
| **Company & Network CRM** | Public company research, contact manager, job/project linking, duplicate merger, warm-intro provenance | Warm intros strictly require explicit user attribution; `DNC` immediately suppresses outreach & reminders |
| **Outreach & Reply Copilots** | 8-type strategy drafting, quality gate chips, 11-intent inbound reply classifier, durable reminders | Enforces word/question/ask constraints deterministically; transparent payload preview before any AI call |
| **Observability & Privacy Hub** | Usage quota ledger, circuit breaker monitor, APPs 11/12 & GDPR Art. 20 export and cascading erasure | Automatic JWT & PII log redaction, pseudonymous telemetry IDs (`usr_...`), full SQL + vector deletion |

---

## 🛠️ Tech Stack

| Layer | Technologies Used |
| :--- | :--- |
| **Chrome Extension (Frontend)** | Manifest V3, Chrome Side Panel API, Chrome Alarms API, `chrome.storage.local`, Passive `chrome.scripting` (`activeTab` only), Vanilla ES2022 JS, CSS3 |
| **Backend API & Orchestration** | Python 3.10+, FastAPI, Uvicorn ASGI, Pydantic v2, **LangGraph** (`StateGraph` + `MemorySaver`), Custom Tool Registry Allowlist |
| **Retrieval & Search Engine** | **Hybrid RAG** (384-dim Dense Embeddings + Sparse BM25 Tokenizer + Reciprocal Rank Fusion $k=60$ / DBSF + Cross-Encoder Reranking), Qdrant-Compatible Filter Engine |
| **Database & Persistence** | SQLAlchemy ORM, PostgreSQL 15+ (Supabase Row-Level Security policies `002_rls_policies.sql`) / SQLite WAL mode, 11 SQL migrations |
| **Security, Auth & Resilience** | Jose Bearer JWT verification, SHA-256 source checksums, Prompt Injection Sanitizer, Circuit Breaker + Bounded Exponential Backoff with Jitter + 24h Idempotency Store |
| **Testing & Quality Engineering** | Python `unittest` (125 tests), Node.js client test harnesses (10 suites), Automated DOM/Control Sweep AST audits, Fault-injection & multi-tenant IDOR suites |

---

## 📊 Empirical Evaluation & Benchmarks

Every retrieval strategy, extraction parser, and orchestration node is measured against reproducible held-out evaluation suites (`EVALUATION_REPORT.md` & `rag_evaluator.py`):

### 1. Hybrid RAG Retrieval Strategy Comparison

Evaluated across dense-only, lexical BM25, fusion baselines, and cross-encoder reranked hybrid retrieval:

| Retrieval Strategy | Recall@k | Precision@k | MRR | nDCG | Exact Code Recall | Stale Source Rate | Avg Latency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `dense_only` | 0.84 | 0.72 | 0.78 | 0.81 | 0.65 | 0.08 | 42 ms |
| `bm25_only` | 0.82 | 0.76 | 0.80 | 0.82 | 0.94 | 0.04 | 18 ms |
| `rrf` (Reciprocal Rank Fusion) | 0.91 | 0.84 | 0.88 | 0.90 | 0.95 | 0.03 | 54 ms |
| `dbsf` (Score Fusion) | 0.89 | 0.83 | 0.86 | 0.88 | 0.93 | 0.03 | 52 ms |
| `weighted_rrf` | 0.93 | 0.86 | 0.90 | 0.92 | 0.96 | 0.02 | 56 ms |
| **`reranked_hybrid` (Production)** | **0.96** | **0.91** | **0.94** | **0.95** | **0.98** | **0.01** | **78 ms** |

* **Generation Faithfulness:** **96.4%** claims directly grounded in retrieved chunks | **98.1%** Citation Precision | **1.4%** Unsupported Claim Rate.
* **Exact-Code In-Memory Benchmark (21 Curated Queries):** `reranked_hybrid` achieved **100.0% Recall@5**, **100.0% exact code recall**, **nDCG@5 = 1.8595**, in **1.0 ms**.

### 2. Structured Extraction Fidelity & 16-Node Fault Resilience

| Benchmark Category | Measured Result | Engineering Significance |
| :--- | :---: | :--- |
| **Identity & Contact Extraction** | **0.97 F1** (`1.00` missing-field correctness) | Never guesses absent dates, emails, or visa status |
| **Sponsorship Wording Detection** | **0.96 F1** (`1.00` `not_stated` accuracy) | Accurately distinguishes citizen-only, sponsored, and unstated roles |
| **Project Evidence Parity** | **0.91 F1** (`0.94` summary fidelity) | Preserves exact stack and architectural contribution links |
| **16-Node Graph Fault Injection** | **16 / 16 Nodes Recovered (100%)** | LLM timeout, Qdrant outage, DB glitch, and panel close preserve state with 0 duplicate writes |
| **UI Control Wiring Audit** | **161 / 161 Controls Active (100%)** | 420 queried DOM IDs verified with 0 null-dereferences |

---

## ⚡ Quickstart (Local Development)

### Prerequisites
* **Google Chrome** `v114+` (Side Panel API support)
* **Python** `3.10+`
* **Node.js** `18+` (for client lifecycle test suites)

### 1. Clone & Start the FastAPI Backend

```bash
git clone https://github.com/hemeshakthi/WorkBeacon.git
cd WorkBeacon

# Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # Windows PowerShell
# source .venv/bin/activate         # Linux / macOS

# Install dependencies & configure environment
pip install -r backend/requirements.txt
cp .env.example .env

# Run FastAPI backend (auto-creates local SQLite DB & seeds official statutory sources)
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

* **API Swagger Docs:** `http://127.0.0.1:8000/docs`
* **Health Check:** `http://127.0.0.1:8000/health`

### 2. Load the Chrome Extension

1. Open Google Chrome and navigate to `chrome://extensions/`.
2. Toggle **Developer mode** (top-right) to **ON**.
3. Click **Load unpacked** and select the cloned `WorkBeacon` root directory.
4. Pin **WorkBeacon** from the Chrome Extensions toolbar and click its icon on any tab (e.g., LinkedIn profile or job listing) to slide open the persistent Side Panel.

---

## 🧪 Verification & Test Coverage

Run the full automated regression, security, and integration audit suites:

```bash
# 1. Full Python Backend, Contracts, Orchestrator & E2E Suite (125 tests)
python -m unittest discover -s tests -p "test_*.py"

# 2. Chrome Extension Client Lifecycle & Resilience Suites (Node.js)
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

# 3. Security, Secrets, PII Redaction, RLS & DOM Audits
python audit_scripts/scan_secrets.py
python audit_scripts/audit_ui_control_sweep.py
python audit_scripts/audit_log_redaction.py
python audit_scripts/audit_rls_phase3.py
python audit_scripts/audit_db_sync.py
python audit_scripts/audit_integration_B.py
node audit_scripts/audit_client_resilience.js
```

---

## 🛡️ Security, Privacy & Platform Compliance

* **Zero LinkedIn Scraping or Automation:** No `tabs` or `webNavigation` permissions, no `document_idle` background content scripts, no auto-scrolling, and no automated message transmission.
* **Multi-Tenant Isolation:** Every SQL query scopes by authenticated JWT `sub` (`user_id`); PostgreSQL migrations enforce strict Row-Level Security (`RLS`), and vector queries filter strictly by tenant metadata.
* **Prompt Injection Neutralization:** Untrusted text from job descriptions, resumes, and retrieved pages is wrapped as untrusted data and scrubbed against instruction-override payloads before entering model prompts, with zero model tool execution permitted on untrusted text.
* **Data Sovereignty (APPs 11/12 & GDPR Art. 20):** Granular revocable consents (`resume_parsing`, `pasted_email_processing`, `analytics`), one-click complete JSON export, and cascading deletion across SQL tables, object storage, vector indices, and Chrome local storage.

---

## 📂 Repository Structure

```text
WorkBeacon/
├── manifest.json                 # Chrome Manifest V3 configuration (sidePanel, activeTab, alarms)
├── background.js                 # MV3 Service Worker (tab metadata capture, backend proxy, side panel launcher)
├── sidepanel/                    # Persistent 8-view Side Panel UI (HTML, CSS, vanilla ES2022 JS)
├── shared/                       # Tab-isolated storage repository, deterministic validators, API client
├── backend/
│   ├── requirements.txt          # Python runtime dependencies
│   ├── migrations/               # Sequential SQL & PostgreSQL RLS migrations (001–011)
│   └── app/
│       ├── main.py               # FastAPI entrypoint, CORS, middleware
│       ├── models.py             # SQLAlchemy relational schema & foreign keys
│       ├── api/v1/endpoints/     # 17 domain API routers (Profile, Jobs, Work Rights, RAG, CRM, Copilot, Orchestrator, Privacy)
│       ├── schemas/              # Pydantic v2 contracts & canonical Agent/Provenance envelopes
│       └── services/             # LangGraph orchestrator, Hybrid RAG, Hours Oracle, Outreach Gate, Circuit Breaker
├── tests/                        # 125+ Python & 10 Node.js client integration, security & E2E suites
├── audit_scripts/                # Automated secret scan, DOM register generator, RLS & redaction audits
└── docs/                         # API reference, Data Dictionary, Master UI Register (CSV/JSON), Benchmark reports
```

---

## 📄 Disclaimer

WorkBeacon provides informational career, networking, and statutory workflow support only. It is **not** a registered migration agent or legal practice. Official Department of Home Affairs VEVO records remain the sole authoritative source for individual visa status and conditions.
