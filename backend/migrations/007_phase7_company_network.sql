-- ==============================================================================
-- Migration 007: Phase 7 - Company Research and Network Intelligence
-- Schema updates for source-backed employer research, async research tasks,
-- multidimensional contact intelligence, and privacy-isolated network CRM.
-- ==============================================================================

-- 1. Extend Companies Table
ALTER TABLE companies ADD COLUMN IF NOT EXISTS products JSONB DEFAULT '[]'::jsonb;
ALTER TABLE companies ADD COLUMN IF NOT EXISTS current_roles JSONB DEFAULT '[]'::jsonb;
ALTER TABLE companies ADD COLUMN IF NOT EXISTS hiring_sponsorship_language TEXT;
ALTER TABLE companies ADD COLUMN IF NOT EXISTS team_context JSONB DEFAULT '[]'::jsonb;
ALTER TABLE companies ADD COLUMN IF NOT EXISTS conversation_topics JSONB DEFAULT '[]'::jsonb;
ALTER TABLE companies ADD COLUMN IF NOT EXISTS unknowns JSONB DEFAULT '[]'::jsonb;
ALTER TABLE companies ADD COLUMN IF NOT EXISTS sources JSONB DEFAULT '[]'::jsonb;
ALTER TABLE companies ADD COLUMN IF NOT EXISTS sourced_facts JSONB DEFAULT '[]'::jsonb;
ALTER TABLE companies ADD COLUMN IF NOT EXISTS inferences JSONB DEFAULT '[]'::jsonb;
ALTER TABLE companies ADD COLUMN IF NOT EXISTS recommendations JSONB DEFAULT '[]'::jsonb;
ALTER TABLE companies ADD COLUMN IF NOT EXISTS research_status TEXT DEFAULT 'unresearched';
ALTER TABLE companies ADD COLUMN IF NOT EXISTS last_researched_at TIMESTAMPTZ;

-- 2. Create Company Research Tasks Table (Real Event-Based Background Tasks)
CREATE TABLE IF NOT EXISTS company_research_tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    company_id UUID REFERENCES companies(id) ON DELETE SET NULL,
    company_name TEXT NOT NULL,
    domain TEXT NOT NULL,
    job_id UUID REFERENCES jobs(id) ON DELETE SET NULL,
    target_role TEXT,
    location TEXT,
    status TEXT NOT NULL DEFAULT 'pending', -- pending, fetching_sources, extracting_signals, synthesizing_report, completed, failed
    progress_pct INT DEFAULT 0,
    current_step TEXT DEFAULT 'Task initiated',
    events JSONB DEFAULT '[]'::jsonb,
    result JSONB,
    error TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_company_research_tasks_user_id ON company_research_tasks(user_id);
CREATE INDEX IF NOT EXISTS idx_company_research_tasks_status ON company_research_tasks(status);

-- 3. Extend Contacts Table for Network Intelligence & Evidence Linking
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS linked_job_id UUID REFERENCES jobs(id) ON DELETE SET NULL;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS candidate_project_id UUID REFERENCES projects(id) ON DELETE SET NULL;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS user_relationship TEXT DEFAULT 'none_direct';
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS is_archived BOOLEAN DEFAULT FALSE;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS research_data JSONB DEFAULT '{}'::jsonb;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS why_this_contact JSONB DEFAULT '{}'::jsonb;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS relationship_links JSONB DEFAULT '[]'::jsonb;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS notes_history JSONB DEFAULT '[]'::jsonb;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS replied_at TIMESTAMPTZ;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS last_contacted_at TIMESTAMPTZ;

CREATE INDEX IF NOT EXISTS idx_contacts_linked_job_id ON contacts(linked_job_id);
CREATE INDEX IF NOT EXISTS idx_contacts_candidate_project_id ON contacts(candidate_project_id);
CREATE INDEX IF NOT EXISTS idx_contacts_stage ON contacts(stage);
CREATE INDEX IF NOT EXISTS idx_contacts_do_not_contact ON contacts(do_not_contact);

-- 4. Enable Row Level Security (RLS) for Company Research Tasks
ALTER TABLE company_research_tasks ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "company_research_tasks_isolation" ON company_research_tasks;
CREATE POLICY "company_research_tasks_isolation" ON company_research_tasks
    FOR ALL
    TO authenticated
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());
