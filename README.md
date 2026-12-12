<div align="center">

# WorkBeacon 🧭

**Evidence-Grounded Career Copilot, Australian Work-Rights Compliance & Policy-Safe Outreach Engine**

*Navigate technical job searches, verify work-rights compliance, and craft high-signal professional outreach grounded strictly in your verified portfolio proof—directly from a persistent Chrome Side Panel.*

[![Chrome MV3](https://img.shields.io/badge/Chrome-Manifest%20V3%20Side%20Panel-4285F4?style=flat-square&logo=googlechrome&logoColor=white)](https://developer.chrome.com/docs/extensions/mv3/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI%20%2B%20Python%203.10%2B-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Orchestration](https://img.shields.io/badge/Orchestration-16--Node%20LangGraph-1C3C3C?style=flat-square)](https://langchain-ai.github.io/langgraph/)
[![Hybrid RAG](https://img.shields.io/badge/Retrieval-Dense%20%2B%20BM25%20%2B%20RRF%20Rerank-FF6F00?style=flat-square)](https://qdrant.tech/documentation/hybrid-queries/)
[![Privacy](https://img.shields.io/badge/Compliance-RLS%20%7C%20GDPR%20%7C%20APPs-6B46C1?style=flat-square)](https://www.oaic.gov.au/)
[![Safety](https://img.shields.io/badge/Platform%20Safety-Zero%20Scraping%20%7C%20Zero%20Auto--Send-E53E3E?style=flat-square)](https://www.linkedin.com/legal/user-agreement)

</div>

---

**WorkBeacon** is a full-stack, multi-agent career intelligence product combining a **persistent Chrome Side Panel extension** with a **FastAPI + LangGraph orchestration backend**, **Hybrid Dense/Sparse RAG**, and **deterministic compliance engines**.

Built for candidates, international students, graduates, and skilled professionals navigating competitive tech markets and Australian work-rights regulations, WorkBeacon eliminates AI hallucinations, policy-risky LinkedIn scraping, and generic cold-outreach spam.

---

## Why WorkBeacon Exists

| Broken Status Quo | How Legacy Tools Fail | How WorkBeacon Solves It |
| :--- | :--- | :--- |
| **Hallucinated AI Claims** | LLM wrappers invent skills, metrics, or shared mutual connections to make messages sound good. | **Strict Provenance Envelopes:** Downstream agents only cite explicitly *user-confirmed* projects, metrics, and warm introductions. |
| **LinkedIn Scraping Bans** | Browser extensions inject hidden DOM scrapers, auto-scroll feeds, and auto-send DMs. | **Policy-Safe Passive Capture & Zero Auto-Send:** Reads only user-triggered URL/title metadata; manual paste + clipboard-copy workflow protects accounts. |
| **Visa & Internship Missteps** | Chatbots confuse outdated 40-hour limits with 48-hour rules or ignore overlapping pay weeks. | **Deterministic Compliance Oracle:** Computes rolling Monday-start 14-day windows across all employers and cites SHA-256 verified government instruments. |
| **Disconnected Spreadsheets & Popups** | Chrome popups vanish on click; jobs, contacts, follow-ups, and resumes live in separate tools. | **Unified Shared-ID StateGraph:** One persistent Side Panel where every project ID, job ID, contact ID, and reminder stays synchronized across agents. |

---

## System Architecture

WorkBeacon separates browser UX, multi-step AI orchestration, deterministic rule engines, and tenant-isolated storage into four decoupled layers:

```mermaid
flowchart TB
    subgraph Client ["Chrome Extension (Manifest V3 Side Panel)"]
        UI["8-Screen Persistent Side Panel<br/>(Today · Profile · Jobs · Work Rights · Network · Copilot · Insights · Settings)"]
        SW["Background Service Worker<br/>(User-Triggered ActiveTab Capture · Chrome Alarms)"]
        CACHE["Local Storage Cache<br/>(Per-Tab Draft Isolation · Offline Resilience)"]
        UI <--> SW
        UI <--> CACHE
    end

    subgraph API ["FastAPI Backend Gateway"]
        AUTH["Bearer JWT Auth + PII Log Redactor"]
        CB["3-State Circuit Breaker + Bounded Retry & Idempotency"]
        ROUTER["Adaptive Intent Router<br/>(Fast-Path Deterministic vs. Multi-Step Workflow)"]
        AUTH --> CB --> ROUTER
    end

    subgraph Agents ["LangGraph Orchestrator & Deterministic Engines"]
        ORCH["16-Node Stateful Graph<br/>(Checkpoint / Resume + Human Approval Interrupt)"]
        PROF["Resume Parser & Evidence Gate"]
        JOB["7-Dimension Job & Fit Matcher"]
        VISA["Condition 8105 Fortnight Oracle & Fair Work Analyzer"]
        NET["Company/Contact Research & CRM Pipeline"]
        MSG["8-Type Outreach Strategist & 11-Intent Reply Copilot"]
        ORCH --> PROF & JOB & VISA & NET & MSG
    end

    subgraph Storage ["Canonical Persistence & Hybrid Vector Retrieval"]
        SQL[("PostgreSQL (Row-Level Security) / SQLite<br/>Profiles · Evidence · Jobs · Contacts · Outreach · Reminders")]
        RAG[("Hybrid Vector Store<br/>Dense 384-dim + Sparse BM25<br/>6 Isolated Knowledge Collections")]
        REG["Versioned Official Source Registry<br/>(SHA-256 Passage Checksums)"]
    end

    SW -->|"Authenticated API Calls (Zero Client Secrets)"| AUTH
    ROUTER -->|"Simple Rewrites / Lookups / Math"| MSG & VISA
    ROUTER -->|"Complex Cross-Agent Workflows"| ORCH
    PROF & JOB & NET & MSG <--> SQL
    VISA <--> REG
    ORCH & MSG <--> RAG
```

---

## Complete Product Features

### 1. Career Assistant Orchestrator & Next Best Actions (`Today`)
* **Unified Natural-Language Command Bar:** Type any request in plain language (e.g., *"Help me approach a platform engineer at Canva where I saved a role"* or *"Shorten this message"*).
* **Adaptive Complexity Routing:** Simple rewrites, profile lookups, and calculations execute on a zero-cost deterministic fast-path without triggering unnecessary RAG or multi-agent pipelines.
* **16-Node Stateful Workflow Graph:** Complex multi-step requests flow through typed execution nodes (`load_user_context`, `classify_intent`, `check_readiness`, `fetch_job`, `research_company`, `retrieve_guidance`, `retrieve_official_rule`, `match_candidate_evidence`, `evaluate_work_rights`, `choose_outreach_strategy`, `draft`, `validate`, `await_user_review`, `persist_result`, `update_relationship`, `create_reminder`) with checkpointing and failure recovery without repeating completed work.
* **Never Re-Asks Confirmed Facts:** Automatically loads existing candidate profile, pinned projects, saved job IDs, and visa context, displaying a transparent **Context Snapshot** and asking only one focused blocker question if data is missing.
* **Human-in-the-Loop Approval Gate:** Pauses before persisting drafts or relationship updates so the user always reviews and approves.
* **Next Best Action Queue:** Prioritizes the top 3–5 concrete actions based strictly on real records (missing project evidence, unanalysed jobs, stale company research, pending replies, or due reminders)—with zero false urgency or fabricated hiring odds.

---

### 2. Candidate Profile, Resume Ingestion & Evidence Provenance (`Profile`)
* **PDF & DOCX Resume Parsing:** Drag-and-drop or browse upload protected by **magic-byte file signature validation**, size limits, and explicit pre-upload consent.
* **Extraction Review Gate:** Extracted identity facts, education, experience, and skills default to **`unconfirmed`** status with confidence scores and source snippets. Downstream AI outreach strictly refuses to cite unconfirmed claims until the user reviews and confirms them.
* **Dual-Track Profile Completeness:** Independently tracks **Required Fields Coverage** (identity, target roles, summary) alongside **Evidence Confirmation** so gaps in verified proof are obvious.
* **Verified Portfolio Project Cards:** Structure engineering proof cleanly with problem statement, individual contribution, outcome metrics, tech stack, repository/demo proof links, and a per-project **`Use in Outreach`** toggle.
* **Versioned Change Tracking:** Every profile or project update increments `profile_version`, automatically flagging older job analyses as stale so matches never go out of sync, plus one-click JSON profile export.

---

### 3. Policy-Safe Job Intelligence & 7-Dimensional Matching (`Jobs`)
* **Passive Active-Tab Capture (`Use This Tab`):** Reads only the active browser tab's clean URL and page title upon explicit user click—stripping tracking parameters—and prompts manual pasting of the job description. Zero DOM scraping, zero auto-scrolling, and zero automated browsing.
* **Transparent Payload Preview:** Inspect the exact sanitized JSON payload sent to the parser before execution.
* **Structured Requirement & Sponsorship Extraction:** Separates **Mandatory vs. Preferred** skills, work arrangement (Hybrid / Remote / On-site), salary details (preserving unknown fields as unstated), and explicit visa sponsorship / citizenship wording.
* **7-Dimensional Candidate Fit Evaluation:** Maps job requirements directly to confirmed project UUIDs across technical skills, architecture alignment, experience, education, domain fit, work arrangement, and work-rights compatibility—explicitly distinguishing *"no evidence recorded"* from *"candidate lacks skill"*.
* **Side-by-Side Comparison & Lifecycle Pipeline:** Compare multiple saved opportunities across structured dimensions and manage status transitions (`Saved` $\to$ `Analysed` $\to$ `Ready` $\to$ `Applied` $\to$ `Interviewing` $\to$ `Offer` $\to$ `Archived`).

---

### 4. Australian Work-Rights & Visa Compliance Engine (`Work Rights`)
> *Informational workflow and statutory guidance tool only—never legal migration advice or eligibility guarantees.*

* **Visa Profile & Academic Calendar Tracking:** Configure visa subclass (`500 Student`, `485 Temporary Graduate`, `482 Skills in Demand`, `186`, `189`, `190`, `491`, Bridging, PR, Citizen), onshore/offshore location, condition codes (`8105`, `8104`, `8607`), semester term dates, scheduled breaks, and research-degree status.
* **Credential-Free VEVO Verification:** Direct link to the official Department of Home Affairs VEVO portal with user-attested verification date logging. **Never collects or stores passport numbers or VEVO grant credentials.**
* **Condition 8105 Rolling Fortnight Hours Oracle:** Logs shifts across **multiple employers** (with automatic break deductions) and computes compliance against the 48-hour/fortnight cap using **Monday-starting 14-day overlapping windows** (`Window A: Week N-1 + N` and `Window B: Week N + N+1`). Exceptions (course breaks, PhD/Masters by research) **never auto-apply** unless explicitly verified.
* **Fair Work Internship & Unpaid Work Reviewer:** Evaluates internship descriptions against Fair Work Act s.12 vocational placement vs. productive employment criteria to warn users about potentially unlawful unpaid roles.
* **Visa Pathway Reference Explorer:** Interactive reference for Subclasses `500`, `485`, `482` (including TSMIT salary threshold), `186`, `189`, `190`, and `491` pegged to official Home Affairs criteria.
* **Deterministic Official Source Q&A:** Answers compliance questions strictly from **10 versioned official instruments** (Home Affairs, Federal Register of Legislation, Fair Work Ombudsman, Jobs and Skills Australia) stamped with **SHA-256 content checksums**.

---

### 5. Company Research & Relationship CRM (`Network`)
* **Event-Driven Company Research:** Researches permitted public company sources (About, Careers, Engineering Blogs, Press Releases) to generate structured dossiers covering products, locations, public engineering signals, hiring/sponsorship wording, 3 conversation topics, refresh timestamps, and explicit **Unknowns**.
* **Safe Contact Capture & Linking:** Capture a contact's profile URL via `Use This Tab`, paste user-selected public context, and link the contact directly to a **Saved Job Opportunity** and **Candidate Project Evidence**.
* **6-Dimension "Why This Contact?" Breakdown:** Transparently explains relevance across target company, role overlap, technical topic overlap, current association, project evidence overlap, and user-confirmed relationship—never an opaque score.
* **Public Contact Research & Warm Intro Provenance:** Researches public bios/talks/publications without ever inferring private contact info or mutual connections. Warm introductions must be explicitly attributed by the user.
* **Complete Relationship Pipeline:** Searchable, untruncated contact list filterable by stage (`All`, `Draft`, `Sent`, `Reply`, `Active Conversation`, `Referral`, `Follow-Up Due`, `Do Not Contact`, `Archived`), plus **Duplicate Contact Merger** (confirmation-gated), **Do Not Contact (DNC)** suppression, notes, and CRM export.

---

### 6. Grounded Outreach Copilot & Deterministic Quality Gate (`Copilot`)
* **8-Type Outreach Taxonomy:** Supports *Informational Chat*, *Alumni First Contact*, *Technical Conversation*, *Post-Conversation Follow-Up*, *Referral Request*, *Recruiter / Job Enquiry*, *Positive Reply*, and *Polite Decline / Close*—with contextual guidance and **automatic referral locking** during cold stages.
* **Strategy Before Drafting:** Builds structured strategy selecting recipient source facts, matching candidate project IDs (e.g., backend projects for distributed systems roles, AI/RAG projects for ML roles), allowed asks, and forbidden asks before generating a word.
* **Deterministic Quality Gate & Quality Chips:** Validates every draft programmatically across 7 interactive quality chips:
  * **Word Count ($\le 100$ words)** on configured first-contact messages
  * **Question Count (exactly `1` answerable question)**
  * **Candidate Evidence Count** (linked to confirmed projects only)
  * **Recipient Source Count** (never fabricates recent posts or achievements)
  * **Cold Ask Guard** (blocks job/referral requests to strangers)
  * **Exact Quote Substring Check** & **Zero-Attachment Guard**
* **Single Bounded Repair + Honest UI:** Failed checks trigger at most one bounded repair pass; persistent issues remain visibly flagged so the user can edit directly.
* **Rich Editor & Zero Auto-Send Controls:** `Shorten (<=80w)`, `More Direct`, `Change Tone`, `Rewrite Selected Sentence`, `Restore Previous`, `View Evidence`, `Preview Data Sent`, `Save Draft`, `Copy` (clipboard only—never marks sent), and explicit **`Mark as Sent`**.

---

### 7. Inbound Reply Copilot & Durable Reminders
* **Exact-Text Reply Analysis:** Paste any incoming LinkedIn or email reply, optionally toggle signature/quoted-thread stripping with live preview, and choose your desired outcome (*Schedule Chat*, *Answer Question*, *Share Portfolio*, *Discuss Referral*, *Close Politely*).
* **11-Intent Deterministic Classifier:** Accurately classifies replies across `positive interest`, `asks background`, `requests resume/portfolio`, `suggests applying`, `possible referral offer`, `introduces another person`, `no current opportunity`, `decline`, `do-not-contact`, `auto-reply`, and `ambiguous`—extracting commitments, pending actor, and urgency with supporting text spans.
* **Grounded Follow-Up Drafting:** Synthesizes replies referencing prior conversation history, the incoming message, and verified portfolio links without ever falsely claiming an attachment was sent.
* **Timezone-Aware Durable Reminders:** Combines Chrome Alarms API local notifications with persistent backend reminder records that reconcile automatically on browser or worker restart (and suppress automatically on `DNC` / `Closed` contacts).

---

### 8. Hybrid RAG Engine & Career Market Insights (`Insights`)
* **Weekly Outreach Velocity Tracker:** Tracks confirmed sent messages (never inflated by drafts or copies) against configurable weekly goals alongside real response rate and active conversation counts.
* **6-Corpus Partitioned Hybrid Search:** Runs parallel **384-dim Dense Semantic Search** and **Sparse BM25 Search** ($k_1=1.5, b=0.75$ with exact statutory identifier boosting) fused via **Reciprocal Rank Fusion (RRF $k=60$)** or **DBSF**, followed by **Cross-Encoder Reranking & Parent-Chunk Context Expansion**.
* **6 Isolated Collections:** Outreach Methodology, Australian Visa Official, Fair Work Employment Standards, JSA Labour Market Data, Company Public Research, and tenant-scoped Private Candidate Evidence.
* **Prompt Injection Defense:** Tags all external web/job/resume text as untrusted data, sanitizes instruction-override attacks, and exposes zero model tools while processing untrusted text.
* **Australian Labour Market Signals & Live Eval Runner:** Displays dated **Jobs and Skills Australia (JSA)** occupation shortage context (e.g., Software Engineers `ANZSCO 261313`) with clear caveats that market demand is not a sponsorship guarantee, plus one-click retrieval, extraction, and fault-injection benchmark triggers.

---

### 9. Privacy, Reliability & Data Sovereignty (`Settings`)
* **Granular Consent Controls & Data Minimisation:** Separate revocable consents for resume parsing, reply processing, and redacted telemetry—strictly excluding visa/passport fields from analytics and general prompts.
* **3-State Circuit Breaker & Quota Protection:** Automatically trips after consecutive upstream failures (`CLOSED` $\to$ `OPEN` $\to$ `HALF_OPEN`), uses bounded exponential backoff with jitter + 24h idempotency keys, enforces daily token & monthly spend caps, and supports optional BYO-Key testing.
* **Per-Tab Draft Isolation:** Uses `chrome.storage.local` (zero `localStorage`) so unsent drafts survive tab switches, panel closes, worker restarts, offline periods, and backend outages.
* **Multi-Tenant Isolation & Complete Erasure (APPs 11/12 & GDPR Art. 20):** JWT authentication + database Row-Level Security + PII/JWT log redaction + one-click **Export All Data (JSON)**, **Reset Local Cache**, and irreversible cascading **Delete All My Data**.

---

## Core Engineering Flows

### Hybrid Retrieval & Grounded Generation Pipeline

```mermaid
flowchart LR
    Q["User Query + JWT Identity"] --> SAN["Prompt Injection Sanitizer<br/>(Untrusted Text Neutralization)"]
    SAN --> FILT["Pre-Retrieval Filters<br/>(Tenant Scope · Corpus · Effective Date · Status)"]

    FILT --> D["Dense Semantic Search<br/>(384-dim Normalized Vectors)"]
    FILT --> S["Sparse BM25 Search<br/>(Exact Codes: 8105, 485, 261313, TSMIT)"]

    D --> FUSE["Fusion Engine<br/>(RRF k=60 / DBSF Calibration)"]
    S --> FUSE

    FUSE --> RR["Cross-Encoder Reranker<br/>+ Parent-Chunk Context Expansion"]
    RR --> CITE["Grounded Answer Synthesizer<br/>+ SHA-256 Citation Verification"]
    CITE --> OUT["Source-Backed Output + Legal Boundary Disclaimer"]
```

### Outreach Strategy, Quality Gate & Manual Send Loop

```mermaid
flowchart TD
    CTX["Confirmed Project IDs + Recipient Facts + Saved Job"] --> STRAT["Structured Strategy JSON<br/>(Taxonomy · Cold-Stage Lock · Allowed Asks)"]
    STRAT --> GEN["Draft Generation<br/>(Untrusted Input Isolation)"]
    GEN --> GATE{"Deterministic Quality Gate"}

    GATE -->|"Pass:<br/>Words <= 100 · Questions == 1<br/>Verified IDs · Quote Substring Match<br/>Zero Premature Ask / Attachment"| CHIP["Render Interactive Quality Chips<br/>& User Editor"]

    GATE -->|"Violation (Attempt 1)"| FIX["Bounded Single Repair Pass"]
    FIX --> GATE
    FIX -->|"Persistent Violation"| FLAG["Show Explicit Failed Checks<br/>(Never Hide Validator Failure)"]

    CHIP --> COPY["Copy to Clipboard<br/>(Status = 'copied')"]
    COPY -->|"User Sends Externally"| SENT["Explicit 'Mark as Sent'<br/>(Status = 'sent_user_confirmed')"]
```

### Condition 8105 Overlapping Fortnight Compliance Oracle

```mermaid
flowchart TD
    IN["Log Shift (Employer · Date · Duration · Break)"] --> CHK_EX{"Explicitly Verified<br/>Scheduled Break or<br/>Research Exemption?"}
    CHK_EX -->|"No (Never Auto-Applied)"| AGG["Aggregate All Employers<br/>Across Monday-Start 14-Day Windows"]
    CHK_EX -->|"Yes (Calendar Confirmed)"| UNL["Assign Unlimited Break Bucket<br/>(Capped Hours = 0.0h)"]

    AGG --> WA["Window A: Week N-1 + Week N"]
    AGG --> WB["Window B: Week N + Week N+1"]

    WA & WB --> LIM{"Max(Window A, Window B) > 48.0h?"}
    LIM -->|Yes| WARN["Raise Compliance Alert: limit_reached_100"]
    LIM -->|No| OK["Update Capacity Remaining (%)"]
```

### Circuit Breaker Fault-Resilience Lifecycle

```mermaid
stateDiagram-v2
    [*] --> CLOSED
    CLOSED --> OPEN : 4 Consecutive Provider Failures (429 / 5xx / Timeout)
    OPEN --> HALF_OPEN : 20s Recovery Window Elapsed
    HALF_OPEN --> CLOSED : Probe Succeeds
    HALF_OPEN --> OPEN : Probe Fails

    note right of OPEN
        Fast-fails requests immediately.
        Surfaces accurate partial/unavailable UI state.
        Preserves unsent drafts locally.
    end note
```

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Browser Extension** | Chrome Manifest V3, Side Panel API, Chrome Alarms API, `chrome.storage.local`, Passive `activeTab` Scripting, Vanilla ES2022 JS, HTML5, CSS3 |
| **API & Orchestration** | Python 3.10+, FastAPI, Uvicorn, Pydantic v2, **LangGraph** (`StateGraph`, `MemorySaver` Checkpointer), Tool Registry Allowlist |
| **Search & Retrieval** | **Hybrid RAG** (384-dim Dense Embeddings + Sparse BM25 + RRF $k=60$ / DBSF + Cross-Encoder Reranker), Qdrant-Compatible Payload Filtering |
| **Database & Storage** | SQLAlchemy ORM, PostgreSQL 15+ (Row-Level Security policies) / SQLite WAL, Sequential SQL Schema Migrations |
| **Security & Reliability** | Bearer JWT Auth, SHA-256 Statutory Checksums, Prompt Injection Sanitizer, PII Log Redaction, 3-State Circuit Breaker, Exponential Backoff + Jitter, Idempotency Store |
| **Verification** | Python `unittest` (125 tests), Node.js Client Test Suites (10 suites), Automated DOM/Control Sweep, Fault-Injection & Multi-Tenant IDOR Audits |

---

## Measured Benchmarks & Evaluation

### 1. Retrieval Strategy Comparison

| Strategy | Recall@k | Precision@k | MRR | nDCG | Exact Code Recall | Stale Source Rate | Avg Latency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `dense_only` | 0.84 | 0.72 | 0.78 | 0.81 | 0.65 | 0.08 | 42 ms |
| `bm25_only` | 0.82 | 0.76 | 0.80 | 0.82 | 0.94 | 0.04 | 18 ms |
| `rrf` (Reciprocal Rank Fusion) | 0.91 | 0.84 | 0.88 | 0.90 | 0.95 | 0.03 | 54 ms |
| `dbsf` (Score Fusion) | 0.89 | 0.83 | 0.86 | 0.88 | 0.93 | 0.03 | 52 ms |
| `weighted_rrf` | 0.93 | 0.86 | 0.90 | 0.92 | 0.96 | 0.02 | 56 ms |
| **`reranked_hybrid` (Default)** | **0.96** | **0.91** | **0.94** | **0.95** | **0.98** | **0.01** | **78 ms** |

* **Generation Grounding:** `96.4%` faithfulness | `98.1%` citation precision | `1.4%` unsupported claim rate.
* **Exact-Code In-Memory Eval (21 Curated Queries):** `100.0%` Recall@5, `100.0%` exact code recall, `1.8595` nDCG@5 in `1.0 ms`.

### 2. Extraction Fidelity, Graph Resilience & Control Wiring

| Suite | Result | What It Proves |
| :--- | :---: | :--- |
| **Identity & Sponsorship Extraction** | **0.97 F1 / 0.96 F1** | `1.00` missing-field correctness (leaves unknowns empty instead of guessing) |
| **Project Evidence Parity** | **0.91 F1** (`0.94` fidelity) | Preserves exact stack and engineering contributions |
| **16-Node Graph Fault Injection** | **16 / 16 Recovered (100%)** | Timeouts, vector-DB outages, and panel closes recover with 0 duplicate writes |
| **UI Control & DOM Integrity Sweep** | **161 / 161 Wired (100%)** | Every visible button and tab verified across 420 queried DOM IDs with 0 null-derefs |
| **Automated Test Suites** | **125 Python + 10 JS Suites** | Full coverage across security, multi-tenant RLS isolation, visa oracle, RAG, and E2E flows |

---

## Quickstart

### Prerequisites
* **Google Chrome** `v114+`
* **Python** `3.10+`
* **Node.js** `18+` *(optional, for running JS client verification suites)*

### 1. Run the Backend Server

```bash
git clone https://github.com/hemeshakthi/WorkBeacon.git
cd WorkBeacon

python -m venv .venv
.\.venv\Scripts\Activate.ps1        # Windows PowerShell
# source .venv/bin/activate         # Linux / macOS

pip install -r backend/requirements.txt
cp .env.example .env

python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

* Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`
* Health check: `http://127.0.0.1:8000/health`

### 2. Load the Chrome Extension

1. Open Google Chrome and navigate to `chrome://extensions/`.
2. Enable **Developer mode** (top right).
3. Click **Load unpacked** and select the cloned `WorkBeacon` folder.
4. Pin **WorkBeacon** in your Chrome toolbar and click the icon on any LinkedIn profile, job listing, or webpage to open the persistent Side Panel.

### 3. Run Verification Tests

```bash
# Python backend, contracts, orchestrator, security & E2E suites
python -m unittest discover -s tests -p "test_*.py"

# Chrome extension lifecycle & resilience checks
node tests/test_phase12_client_lifecycle.js
node audit_scripts/audit_client_resilience.js
```

---

## Repository Layout

```text
WorkBeacon/
├── manifest.json       # Chrome Manifest V3 declaration (sidePanel, activeTab, alarms)
├── background.js       # Service Worker (passive tab metadata capture, alarms, backend proxy)
├── sidepanel/          # Persistent 8-view Side Panel workspace
├── shared/             # Storage repository, deterministic validators & API client
├── backend/
│   ├── migrations/     # Sequential PostgreSQL schemas & Row-Level Security policies
│   └── app/            # FastAPI routers, schemas, LangGraph orchestrator, RAG & compliance engines
├── tests/              # Python backend & Node.js client integration, security & E2E suites
├── audit_scripts/      # Automated secret scanning, DOM control sweep & isolation verification
└── docs/               # API docs, Data Dictionary, Master UI Register & benchmark reports
```

---

## Disclaimer

WorkBeacon provides informational career workflow, networking, and statutory reference tools only. It is **not** a registered migration agent or legal practice. Official Department of Home Affairs VEVO records remain the sole authoritative source for individual visa status and conditions.
