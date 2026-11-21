-- Migration 001: Initial Canonical Schema for Ark Abroad Career Intelligence
-- Specification: Section 16.2

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Users (Linked to Supabase Auth.users)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    auth_subject TEXT UNIQUE NOT NULL,
    email TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    status TEXT DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'deleted'))
);

-- 2. Candidate Profiles (1:1 with user)
CREATE TABLE IF NOT EXISTS candidate_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    display_name TEXT NOT NULL,
    headline TEXT,
    summary TEXT,
    target_roles JSONB DEFAULT '[]'::jsonb,
    preferred_states JSONB DEFAULT '[]'::jsonb,
    timezone TEXT DEFAULT 'Australia/Sydney',
    communication_preferences JSONB DEFAULT '{}'::jsonb,
    version INT DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 3. Education
CREATE TABLE IF NOT EXISTS education (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    institution TEXT NOT NULL,
    qualification TEXT NOT NULL,
    field TEXT NOT NULL,
    start_date DATE,
    end_date DATE,
    grade TEXT,
    location TEXT,
    source TEXT DEFAULT 'user_entry',
    confirmed_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_education_user_id ON education(user_id);

-- 4. Experiences
CREATE TABLE IF NOT EXISTS experiences (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    organisation TEXT NOT NULL,
    title TEXT NOT NULL,
    start_date DATE,
    end_date DATE,
    location TEXT,
    employment_type TEXT,
    bullets JSONB DEFAULT '[]'::jsonb,
    skills JSONB DEFAULT '[]'::jsonb,
    source TEXT DEFAULT 'user_entry',
    confirmed_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_experiences_user_id ON experiences(user_id);

-- 5. Projects
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    one_liner TEXT NOT NULL,
    contribution TEXT NOT NULL,
    architecture TEXT,
    technologies JSONB DEFAULT '[]'::jsonb,
    proof_links JSONB DEFAULT '[]'::jsonb,
    use_in_outreach BOOLEAN DEFAULT TRUE,
    visibility TEXT DEFAULT 'private' CHECK (visibility IN ('private', 'outreach', 'public')),
    confirmed_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_projects_user_id ON projects(user_id);

-- 6. Skill Evidence
CREATE TABLE IF NOT EXISTS skill_evidence (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    skill TEXT NOT NULL,
    evidence_type TEXT NOT NULL CHECK (evidence_type IN ('project', 'experience', 'certification', 'education')),
    evidence_id UUID NOT NULL,
    supporting_text TEXT NOT NULL,
    status TEXT DEFAULT 'user_confirmed' CHECK (status IN ('self_declared', 'user_confirmed', 'verified')),
    source TEXT DEFAULT 'user_entry',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_skill_evidence_user ON skill_evidence(user_id, skill);

-- 7. Resume Files
CREATE TABLE IF NOT EXISTS resume_files (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    object_key TEXT NOT NULL,
    file_name TEXT NOT NULL,
    file_hash TEXT NOT NULL,
    file_size INT NOT NULL,
    consent BOOLEAN DEFAULT TRUE,
    retention_until TIMESTAMPTZ,
    parse_status TEXT DEFAULT 'pending' CHECK (parse_status IN ('pending', 'processing', 'parsed', 'failed')),
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_resume_files_user_id ON resume_files(user_id);

-- 8. Career Goals
CREATE TABLE IF NOT EXISTS career_goals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_family TEXT NOT NULL,
    industry TEXT,
    location TEXT,
    seniority TEXT,
    work_arrangement TEXT,
    priority INT DEFAULT 1,
    target_date DATE
);

-- 9. Work Rights Profiles (1:1 with user, sensitive fields isolated)
CREATE TABLE IF NOT EXISTS work_rights_profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    visa_subclass TEXT NOT NULL,
    visa_name TEXT NOT NULL,
    stream TEXT,
    primary_applicant BOOLEAN DEFAULT TRUE,
    condition_codes JSONB DEFAULT '[]'::jsonb,
    expiry_date DATE,
    verified_at TIMESTAMPTZ,
    verification_state TEXT DEFAULT 'unverified' CHECK (verification_state IN ('verified', 'unverified', 'needs_review')),
    course_in_session BOOLEAN DEFAULT TRUE,
    term_start_date DATE,
    term_end_date DATE,
    fortnight_hour_limit INT DEFAULT 48,
    encrypted_notes TEXT,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 10. Work Shifts (Fortnight Condition 8105 tracking)
CREATE TABLE IF NOT EXISTS work_shifts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    employer_label TEXT NOT NULL,
    shift_date DATE NOT NULL,
    hours NUMERIC(4,2) NOT NULL CHECK (hours > 0 AND hours <= 24),
    timezone TEXT DEFAULT 'Australia/Sydney',
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_work_shifts_user_date ON work_shifts(user_id, shift_date);

-- 11. Companies (Canonical Shared Directory)
CREATE TABLE IF NOT EXISTS companies (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    domain TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    industry TEXT,
    locations JSONB DEFAULT '[]'::jsonb,
    overview JSONB DEFAULT '{}'::jsonb,
    engineering_signals JSONB DEFAULT '[]'::jsonb,
    hiring_signals JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 12. Jobs (Saved Opportunities)
CREATE TABLE IF NOT EXISTS jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    company_id UUID REFERENCES companies(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    raw_text TEXT,
    parsed_requirements JSONB DEFAULT '[]'::jsonb,
    sponsorship_statement TEXT DEFAULT 'not_stated' CHECK (sponsorship_statement IN ('explicit_sponsorship_available', 'no_sponsorship_offered', 'work_rights_required', 'citizen_pr_only', 'not_stated')),
    location JSONB DEFAULT '{}'::jsonb,
    work_arrangement TEXT,
    status TEXT DEFAULT 'saved' CHECK (status IN ('saved', 'reviewing', 'applied', 'interview', 'closed', 'rejected', 'withdrawn')),
    source_url TEXT,
    posted_date DATE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_jobs_user_status ON jobs(user_id, status);

-- 13. Contacts (Outreach CRM Pipeline)
CREATE TABLE IF NOT EXISTS contacts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    company_id UUID REFERENCES companies(id) ON DELETE SET NULL,
    name TEXT NOT NULL,
    role TEXT,
    profile_url TEXT,
    stage TEXT DEFAULT 'Researched' CHECK (stage IN ('Unknown', 'Researched', 'Drafted', 'Contacted', 'Replied', 'Conversation', 'Referral', 'Closed')),
    do_not_contact BOOLEAN DEFAULT FALSE,
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_contacts_user_stage ON contacts(user_id, stage);

-- 14. Contact Notes
CREATE TABLE IF NOT EXISTS contact_notes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    contact_id UUID NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
    note_text TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 15. Outreach Records & Messages
CREATE TABLE IF NOT EXISTS outreach_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    contact_id UUID REFERENCES contacts(id) ON DELETE SET NULL,
    job_id UUID REFERENCES jobs(id) ON DELETE SET NULL,
    message_type TEXT NOT NULL,
    tone TEXT DEFAULT 'Neutral',
    draft_text TEXT NOT NULL,
    sent_at TIMESTAMPTZ,
    reply_text TEXT,
    reply_intent TEXT,
    validation_passed BOOLEAN DEFAULT TRUE,
    status TEXT DEFAULT 'drafted' CHECK (status IN ('drafted', 'sent', 'replied', 'closed')),
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_outreach_user ON outreach_records(user_id, status);

-- 16. Relationship Memory (1:1 with Contact)
CREATE TABLE IF NOT EXISTS relationship_memory (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    contact_id UUID UNIQUE NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
    topics_discussed JSONB DEFAULT '[]'::jsonb,
    recipient_requests JSONB DEFAULT '[]'::jsonb,
    candidate_commitments JSONB DEFAULT '[]'::jsonb,
    recipient_commitments JSONB DEFAULT '[]'::jsonb,
    pending_actor TEXT DEFAULT 'candidate',
    next_action TEXT,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 17. Sources (Official and Public Reference Registry)
CREATE TABLE IF NOT EXISTS sources (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    canonical_url TEXT UNIQUE NOT NULL,
    publisher TEXT NOT NULL,
    source_type TEXT NOT NULL,
    jurisdiction TEXT DEFAULT 'Commonwealth',
    published_at TIMESTAMPTZ,
    effective_from TIMESTAMPTZ,
    effective_to TIMESTAMPTZ,
    content_hash TEXT NOT NULL,
    review_status TEXT DEFAULT 'approved' CHECK (review_status IN ('unreviewed', 'approved', 'stale', 'superseded', 'rejected')),
    access_scope TEXT DEFAULT 'public' CHECK (access_scope IN ('public', 'ark_internal', 'user_private'))
);

-- 18. Source Chunks (RAG Document Store)
CREATE TABLE IF NOT EXISTS source_chunks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_id UUID NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    heading TEXT,
    chunk_text TEXT NOT NULL,
    token_count INT,
    vector_id TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 19. Visa Rules (Structured Registry)
CREATE TABLE IF NOT EXISTS visa_rules (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    source_id UUID NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    rule_code TEXT NOT NULL,
    subclass TEXT NOT NULL,
    stream TEXT,
    summary TEXT NOT NULL,
    verbatim_text TEXT NOT NULL,
    effective_from DATE,
    effective_to DATE,
    review_status TEXT DEFAULT 'approved'
);

-- 20. Agent Runs (Orchestrator Execution Audit)
CREATE TABLE IF NOT EXISTS agent_runs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    task_type TEXT NOT NULL,
    status TEXT DEFAULT 'running' CHECK (status IN ('running', 'needs_user_review', 'completed', 'failed')),
    input_snapshot JSONB DEFAULT '{}'::jsonb,
    output_payload JSONB DEFAULT '{}'::jsonb,
    model_version TEXT,
    token_cost NUMERIC(8,4) DEFAULT 0.0000,
    latency_ms INT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 21. Reminders (Follow-Up & Deadlines)
CREATE TABLE IF NOT EXISTS reminders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT,
    due_date TIMESTAMPTZ NOT NULL,
    related_entity_type TEXT,
    related_entity_id UUID,
    is_completed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_reminders_user_due ON reminders(user_id, due_date, is_completed);

-- 22. Audit Events
CREATE TABLE IF NOT EXISTS audit_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    event_type TEXT NOT NULL,
    payload JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_audit_events_user ON audit_events(user_id, created_at);
