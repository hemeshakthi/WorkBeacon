# Ark Abroad Career Intelligence - Data Dictionary & Database Architecture

This document specifies the database tables, schema models, foreign key relationships, cascade deletion constraints, and multi-tenant Row Level Security (RLS) policies.

---

## 1. Database Architecture & Multi-Tenancy

- **Database Engine**: PostgreSQL 15+ (Production / Supabase) or SQLite 3.38+ with WAL mode (Local Dev).
- **Tenant Isolation**: Every structured table has a `user_id` foreign key referencing `users.id` (`ON DELETE CASCADE`).
- **Row Level Security (RLS)**: PostgreSQL tables have `ENABLE ROW LEVEL SECURITY` with tenant-scoped policies:
  ```sql
  CREATE POLICY tenant_isolation_policy ON [table_name]
      FOR ALL
      USING (auth.uid() = user_id)
      WITH CHECK (auth.uid() = user_id);
  ```
- **Vector Storage**: Qdrant vector database indexes public statutory chunks and candidate private evidence with tenant filters (`user_id`). Private vector chunks are strictly segregated and never exposed across tenants.

---

## 2. Entity-Relationship Summary

```mermaid
erDiagram
    users ||--o| candidate_profiles : owns
    users ||--o{ projects : creates
    users ||--o{ educations : creates
    users ||--o{ experiences : creates
    users ||--o{ career_goals : creates
    users ||--o| work_rights_profiles : maintains
    work_rights_profiles ||--o{ work_shifts : logs
    users ||--o{ jobs : saves
    users ||--o{ contacts : manages
    contacts ||--o{ outreach_records : receives
    contacts ||--o{ reminders : schedules
    users ||--o{ workflow_runs : executes
    users ||--o{ privacy_consents : records
    users ||--o{ user_usage_quotas : tracks
    users ||--o{ audit_traces : logs
```

---

## 3. Data Dictionary

### 3.1 `users`
Canonical user identity synchronized with Supabase Auth.
- `id` (VARCHAR(64), PK): Unique pseudonymous user ID (`usr_...`).
- `auth_subject` (VARCHAR(128), UNIQUE): Supabase auth UUID (`sub` in JWT).
- `email` (VARCHAR(255), UNIQUE): User's primary email address.
- `created_at` (TIMESTAMP WITH TIME ZONE): Account registration timestamp.
- `updated_at` (TIMESTAMP WITH TIME ZONE): Last update timestamp.

### 3.2 `candidate_profiles`
Single canonical candidate profile for all intelligent agents.
- `id` (VARCHAR(64), PK): Profile UUID.
- `user_id` (VARCHAR(64), FK -> users.id, ON DELETE CASCADE): Owner.
- `display_name` (VARCHAR(255)): Full candidate name.
- `headline` (TEXT): Professional headline.
- `summary` (TEXT): Grounded technical summary.
- `target_roles` (JSON / ARRAY): Preferred role titles.
- `preferred_states` (JSON / ARRAY): Australian states (`NSW`, `VIC`, etc.).
- `timezone` (VARCHAR(50)): Default `Australia/Sydney`.
- `communication_preferences` (JSON): Preferred outreach tones and limits.
- `status` (VARCHAR(50)): Evidence confirmation status (`unconfirmed`, `confirmed`).
- `version` (INTEGER): Optimistic concurrency and cache invalidation version counter.

### 3.3 `projects`
Verified candidate project evidence cards.
- `id` (VARCHAR(64), PK): Project UUID.
- `user_id` (VARCHAR(64), FK -> users.id, ON DELETE CASCADE): Owner.
- `name` (VARCHAR(255)): Project name.
- `category` (VARCHAR(100)): Technical category (e.g. `Distributed Systems`, `AI`).
- `one_liner` (TEXT): Concise technical summary.
- `problem` (TEXT): Technical problem solved.
- `outcome` (TEXT): Quantified metric/impact.
- `contribution` (TEXT): Candidate's specific engineering contribution.
- `technologies` (JSON / ARRAY): Programming languages and tools.
- `proof_links` (JSON / ARRAY): URLs to repositories, publications, or pull requests.
- `use_in_outreach` (BOOLEAN): Explicit user authorization to cite in AI outreach drafts.
- `status` (VARCHAR(50)): Status (`unconfirmed`, `confirmed`).

### 3.4 `work_rights_profiles`
Australian work rights and visa conditions.
- `id` (VARCHAR(64), PK): Work rights profile UUID.
- `user_id` (VARCHAR(64), FK -> users.id, ON DELETE CASCADE): Owner.
- `visa_subclass` (VARCHAR(50)): Subclass code (`500`, `485`, `482`, `PR`, `Citizen`).
- `visa_name` (VARCHAR(255)): Descriptive visa title.
- `stream` (VARCHAR(100)): Specific visa stream.
- `condition_codes` (JSON / ARRAY): Statutory condition codes (e.g. `['8105', '8501']`).
- `course_status` (VARCHAR(50)): `in_session` or `break`.
- `fortnight_hour_limit` (INTEGER): Cap while in session (e.g. 48 hours for 8105).
- `verification_state` (VARCHAR(50)): `unverified` or `verified`.
- `verified_at` (TIMESTAMP WITH TIME ZONE): Timestamp of user-confirmed VEVO check.

### 3.5 `work_shifts`
Shift hours logged across employers for Condition 8105 compliance.
- `id` (VARCHAR(64), PK): Shift UUID.
- `work_rights_id` (VARCHAR(64), FK -> work_rights_profiles.id, ON DELETE CASCADE).
- `employer` (VARCHAR(255)): Employer label.
- `shift_date` (DATE): Date shift was performed.
- `hours` (NUMERIC(5,2)): Net hours worked (excluding unpaid breaks).

### 3.6 `jobs`
Target employment opportunities saved by candidate.
- `id` (VARCHAR(64), PK): Job UUID.
- `user_id` (VARCHAR(64), FK -> users.id, ON DELETE CASCADE): Owner.
- `title` (VARCHAR(255)): Position title.
- `company_name` (VARCHAR(255)): Employer name.
- `location` (VARCHAR(255)): Role location.
- `source_url` (TEXT): Active tab URL where opportunity was found.
- `raw_text` (TEXT): User-pasted job description text.
- `parsed_requirements` (JSON): Extracted mandatory vs. preferred requirements.
- `sponsorship_statement` (VARCHAR(50)): `yes`, `no`, or `not_stated`.
- `status` (VARCHAR(50)): `saved`, `analysed`, `applied`, `interviewing`, `archived`.

### 3.7 `contacts`
Professional relationship CRM records.
- `id` (VARCHAR(64), PK): Contact UUID.
- `user_id` (VARCHAR(64), FK -> users.id, ON DELETE CASCADE): Owner.
- `name` (VARCHAR(255)): Contact name.
- `headline` (VARCHAR(255)): Current professional headline.
- `company` (VARCHAR(255)): Current employer.
- `role` (VARCHAR(255)): Functional role.
- `linkedin_url` (TEXT): LinkedIn profile URL.
- `notes` (TEXT): Manually pasted professional context.
- `provenance` (VARCHAR(50)): `user_supplied` (no DOM scraping).
- `stage` (VARCHAR(50)): `lead`, `contacted`, `replied`, `conversation`, `referral_discussion`, `closed`, `dnc`.
- `do_not_contact` (BOOLEAN): Flag that suppresses all outreach suggestions and reminders.

### 3.8 `outreach_records`
Structured messages prepared by Ark Message Copilot.
- `id` (VARCHAR(64), PK): Record UUID.
- `user_id` (VARCHAR(64), FK -> users.id, ON DELETE CASCADE): Author.
- `contact_id` (VARCHAR(64), FK -> contacts.id, ON DELETE CASCADE): Recipient.
- `job_id` (VARCHAR(64), FK -> jobs.id, ON DELETE SET NULL): Associated job opportunity.
- `message_type` (VARCHAR(100)): One of 8 Ark taxonomy types.
- `tone` (VARCHAR(50)): Selected tone (`Neutral`, `Formal`, `Casual`, etc.).
- `draft_text` (TEXT): Generated message body text.
- `quality_checks` (JSON): Results of 7 deterministic Ark gate checks.
- `status` (VARCHAR(50)): `draft`, `copied`, `sent_user_confirmed`.
- `sent_at` (TIMESTAMP WITH TIME ZONE): Timestamp of user-confirmed sending.

### 3.9 `reminders`
Durable follow-up reminders.
- `id` (VARCHAR(64), PK): Reminder UUID.
- `user_id` (VARCHAR(64), FK -> users.id, ON DELETE CASCADE): Owner.
- `contact_id` (VARCHAR(64), FK -> contacts.id, ON DELETE CASCADE): Related contact.
- `title` (VARCHAR(255)): Reminder title.
- `due_date` (TIMESTAMP WITH TIME ZONE): Deadline timestamp.
- `status` (VARCHAR(50)): `active`, `completed`, `snoozed`, `dismissed`.

### 3.10 `privacy_consents`
User consent tracking conforming to GDPR and Australian Privacy Principles.
- `id` (VARCHAR(64), PK): Consent UUID.
- `user_id` (VARCHAR(64), FK -> users.id, ON DELETE CASCADE): User.
- `consent_type` (VARCHAR(100)): Category (`resume_parsing`, `pasted_email_processing`, `company_research`, `analytics`).
- `granted` (BOOLEAN): Active consent status.
- `granted_at` (TIMESTAMP WITH TIME ZONE): Consent timestamp.
- `revoked_at` (TIMESTAMP WITH TIME ZONE): Revocation timestamp.

### 3.11 `audit_traces`
Execution audit logs with strict PII redaction.
- `id` (VARCHAR(64), PK): Trace UUID.
- `trace_id` (VARCHAR(64), INDEX): Correlation trace identifier.
- `pseudonymous_user_id` (VARCHAR(64)): Hashed user ID (`usr_...`).
- `route` (VARCHAR(100)): Executed agent or endpoint route.
- `model_version` (VARCHAR(100)): Model identifier.
- `latency_ms` (INTEGER): Request duration in milliseconds.
- `tokens_used` (INTEGER): Consumed token count.
- `cost_estimate_usd` (NUMERIC(8,6)): Estimated inference cost.
- `validation_passed` (BOOLEAN): Gate validation outcome.
