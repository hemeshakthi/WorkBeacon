# Ark Abroad Career Intelligence - Complete API Reference (v4.0.0)

Base URL: `http://localhost:8000/v1`  
Interactive OpenAPI UI: `http://localhost:8000/docs`  
ReDoc UI: `http://localhost:8000/redoc`

All endpoints (except `/health` and `/v1/sources/official`) require Bearer JWT authentication:
```http
Authorization: Bearer <supabase_jwt_token>
```

---

## 1. Candidate Profile & Projects (`/v1`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/me/profile` | Retrieves authenticated candidate profile, education, experiences, projects, goals, and evidence completeness score. Initializes candidate if new. |
| `PATCH` | `/me/profile` | Updates candidate display name, headline, summary, target roles, preferred states, and timezone. Increments profile version. |
| `GET` | `/projects` | Lists all projects for authenticated user. |
| `POST` | `/projects` | Creates a new verified project card with name, category, problem, outcome, contribution, stack, and `use_in_outreach` toggle. |
| `PATCH` | `/projects/{project_id}` | Updates existing project evidence card. |
| `DELETE` | `/projects/{project_id}` | Deletes project evidence card and cascade-invalidates stale match records. |
| `GET` | `/experiences` | Lists work experiences. |
| `POST` | `/experiences` | Records work experience. |
| `GET` | `/education` | Lists tertiary education entries. |
| `POST` | `/education` | Records tertiary education entry. |
| `GET` | `/goals` | Lists career goals. |
| `POST` | `/goals` | Creates or updates target role family, industry, and location preferences. |
| `GET` | `/me/export` | Complete candidate JSON data export. |

---

## 2. Jobs & Opportunities (`/v1`)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/jobs/capture` | Ingests job posting via URL/title and user-pasted text. No automated DOM scraping. |
| `GET` | `/jobs` | Lists all saved jobs for candidate. |
| `GET` | `/jobs/{job_id}` | Retrieves detailed job record and extracted requirements. |
| `POST` | `/jobs/{job_id}/analyse` | Extracts mandatory vs. preferred requirements, sponsorship statements, and fit assessment. |
| `POST` | `/jobs/{job_id}/match` | Matches candidate confirmed project evidence against job requirements and computes dimension scores. |
| `PATCH` | `/jobs/{job_id}/status` | Updates job lifecycle status (`saved`, `analysed`, `applied`, `interviewing`, `archived`). |
| `DELETE` | `/jobs/{job_id}` | Deletes saved job. |

---

## 3. Australian Work-Rights & Compliance (`/v1`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/work-rights/profile` | Retrieves work rights profile. Initializes default Subclass 500 unverified profile if new. |
| `PATCH` | `/work-rights/profile` | Updates visa subclass, stream, condition codes, course session status, and fortnight limit. |
| `POST` | `/work-rights/profile/verify-vevo` | Records user-confirmed VEVO verification status without storing passport or grant numbers. |
| `GET` | `/work-rights/shifts` | Lists all logged work shifts across employers. |
| `POST` | `/work-rights/shifts` | Logs work shift with employer, date, and hours. |
| `DELETE` | `/work-rights/shifts/{shift_id}` | Deletes logged shift. |
| `GET` | `/work-rights/calculator` | Calculates fortnightly hours used, hours remaining, and compliance status across Monday-starting fortnights. |
| `POST` | `/work-rights/internship/review` | Evaluates internship posting against Fair Work vocational placement standards and minimum award rules. |
| `GET` | `/visa/pathways` | Returns versioned statutory pathways (Subclass 485, Skills in Demand 482, Subclass 186). |
| `POST` | `/visa/query` | Answers specific work-rights inquiries with exact citations from official statutory instruments. |

---

## 4. Knowledge Ingestion & Hybrid RAG (`/v1`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/sources/official` | Lists official versioned knowledge sources (Home Affairs, Federal Register, Fair Work, ABS, Ark Guide). |
| `POST` | `/rag/query` | Executes dense + sparse (BM25) hybrid retrieval with reciprocal rank fusion (RRF) and reranking. |
| `POST` | `/rag/evaluate` | Evaluates answer faithfulness, citation accuracy, and unsupported claim rates against retrieved context chunks. |

---

## 5. Company Research & Network CRM (`/v1`)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/contacts` | Creates professional contact with name, headline, company, role, LinkedIn URL, and notes (`provenance="user_supplied"`). |
| `GET` | `/contacts` | Lists contacts with filtering by stage, company, or DNC status. |
| `GET` | `/contacts/{contact_id}` | Retrieves contact details and linked jobs/projects. |
| `PATCH` | `/contacts/{contact_id}` | Updates contact fields. |
| `PATCH` | `/contacts/{contact_id}/stage` | Transitions stage (`lead`, `contacted`, `replied`, `conversation`, `referral_discussion`, `closed`, `dnc`). |
| `POST` | `/contacts/{contact_id}/toggle-dnc` | Toggles Do Not Contact (DNC) flag, immediately suppressing outreach suggestions and reminders. |
| `POST` | `/companies/research` | Ingests or queries public research on employer products, engineering culture, and recent technical announcements. |
| `DELETE` | `/contacts/{contact_id}` | Deletes contact and cascade-deletes linked reminders. |

---

## 6. Outreach Strategy & Message Copilot (`/v1`)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/outreach/strategy` | Formulates structured outreach strategy matching recipient role, company domain, and confirmed candidate project proof. |
| `POST` | `/outreach/draft` | Generates grounded outreach draft using Ark taxonomy (8 types) and executes deterministic quality gate. |
| `POST` | `/outreach/shorten` | Shortens existing message draft while preserving genuine technical question. |
| `POST` | `/outreach/more-direct` | Tightens message tone without making premature asks. |
| `POST` | `/outreach/change-tone` | Changes draft tone (`Neutral`, `Formal`, `Casual`, `Technical`, `Direct`). |
| `POST` | `/outreach/{record_id}/status` | Updates draft lifecycle status (`draft`, `copied`, `sent_user_confirmed`). Enforces "Copy is not Sent" policy. |
| `POST` | `/outreach/validate` | Deterministic validator checking word count, question count, early ask patterns, and quote boundaries. |

---

## 7. Reply Copilot & Reminders (`/v1`)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/replies/analyse` | Classifies inbound reply into one of 11 canonical intents (`positive interest`, `asks background`, `decline`, `dnc`, etc.). |
| `POST` | `/replies/draft` | Generates grounded follow-up reply proposing concrete next steps or gracious closure. |
| `GET` | `/outreach/pipeline` | Returns comprehensive, non-truncated pipeline of all contacts, stages, and next actions. |
| `GET` | `/outreach/weekly-progress` | Aggregates weekly goals, outreach sent, replies received, and conversations started. |
| `GET` | `/reminders` | Lists durable reminders with timezone support. |
| `POST` | `/reminders` | Schedules durable follow-up reminder. Reconciled with Chrome Alarms. Suppressed if contact is DNC. |
| `PATCH` | `/reminders/{reminder_id}` | Updates reminder status (`active`, `completed`, `snoozed`, `dismissed`). |
| `DELETE` | `/reminders/{reminder_id}` | Deletes reminder. |

---

## 8. Career Assistant Orchestrator & Next Best Action (`/v1`)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/orchestrator/classify` | Classifies user intent into target workflow and determines if fast-path bypass applies. |
| `POST` | `/orchestrator/run` | Executes multi-step LangGraph workflow across 16 specialized nodes, pausing at `await_user_review`. |
| `POST` | `/orchestrator/resume` | Resumes paused workflow with user review feedback or approved edits. |
| `GET` | `/orchestrator/runs/{run_id}` | Retrieves execution state, completed nodes, and checkpoints. |
| `GET` | `/orchestrator/next-best-actions` | Returns prioritized, actionable next steps based on real candidate and pipeline state (zero false urgency). |
| `GET` | `/today/actions` | High-level summary of candidate readiness state, work-rights status, and prioritized action cards. |

---

## 9. Privacy Operations, Observability & Evaluations (`/v1`)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/privacy/consent` | Records user consent for specific data category (`resume_parsing`, `pasted_email_processing`, `company_research`, `analytics`). |
| `GET` | `/privacy/consents` | Lists active privacy consents for candidate. |
| `POST` | `/privacy/export` | Complete data sovereignty export (GDPR / Australian Privacy Principle 11). |
| `POST` | `/privacy/delete-all` | Cascading complete purge across all SQL tables, Qdrant vectors, and local caches. |
| `POST` | `/observability/trace` | Ingests execution audit trace with automated PII masking. |
| `GET` | `/observability/traces` | Lists recent pseudonymous execution traces (`usr_...`). |
| `GET` | `/observability/metrics` | Returns aggregate system latency, token consumption, and circuit breaker status. |
| `GET` | `/observability/quota` | Returns user quota, remaining tokens, and budget reset timestamp. |
| `POST` | `/evaluations/rag/benchmark` | Runs comparative 6-strategy RAG benchmark and evaluates retrieval metrics. |
| `POST` | `/evaluations/extraction/benchmark` | Evaluates extraction precision, recall, and missing-field correctness. |
| `POST` | `/evaluations/agent/benchmark` | Runs agent fault injection suite and resilience evaluation. |
