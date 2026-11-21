-- Migration 002: Row Level Security (RLS) Policies
-- Enforces complete tenant isolation per user_id = auth.uid()

-- 1. Enable RLS on all user-owned tables
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE candidate_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE education ENABLE ROW LEVEL SECURITY;
ALTER TABLE experiences ENABLE ROW LEVEL SECURITY;
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE skill_evidence ENABLE ROW LEVEL SECURITY;
ALTER TABLE resume_files ENABLE ROW LEVEL SECURITY;
ALTER TABLE career_goals ENABLE ROW LEVEL SECURITY;
ALTER TABLE work_rights_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE work_shifts ENABLE ROW LEVEL SECURITY;
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE contacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE contact_notes ENABLE ROW LEVEL SECURITY;
ALTER TABLE outreach_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE relationship_memory ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE reminders ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_events ENABLE ROW LEVEL SECURITY;

-- 2. User Isolation Policies

-- USERS TABLE
CREATE POLICY user_read_own ON users
    FOR SELECT USING (auth_subject = auth.uid()::text OR id = auth.uid());

-- CANDIDATE PROFILES
CREATE POLICY profile_all_own ON candidate_profiles
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- EDUCATION
CREATE POLICY education_all_own ON education
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- EXPERIENCES
CREATE POLICY experiences_all_own ON experiences
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- PROJECTS
CREATE POLICY projects_all_own ON projects
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- SKILL EVIDENCE
CREATE POLICY skill_evidence_all_own ON skill_evidence
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- RESUME FILES
CREATE POLICY resume_files_all_own ON resume_files
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- CAREER GOALS
CREATE POLICY career_goals_all_own ON career_goals
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- WORK RIGHTS PROFILES
CREATE POLICY work_rights_all_own ON work_rights_profiles
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- WORK SHIFTS
CREATE POLICY work_shifts_all_own ON work_shifts
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- JOBS
CREATE POLICY jobs_all_own ON jobs
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- CONTACTS
CREATE POLICY contacts_all_own ON contacts
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- CONTACT NOTES
CREATE POLICY contact_notes_all_own ON contact_notes
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- OUTREACH RECORDS
CREATE POLICY outreach_all_own ON outreach_records
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- RELATIONSHIP MEMORY
CREATE POLICY relationship_memory_all_own ON relationship_memory
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- AGENT RUNS
CREATE POLICY agent_runs_all_own ON agent_runs
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- REMINDERS
CREATE POLICY reminders_all_own ON reminders
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- AUDIT EVENTS
CREATE POLICY audit_events_all_own ON audit_events
    FOR ALL USING (user_id = auth.uid()) WITH CHECK (user_id = auth.uid());

-- 3. Shared Public Reference Tables (Read-Only to Authenticated Users)
ALTER TABLE companies ENABLE ROW LEVEL SECURITY;
CREATE POLICY companies_read_all ON companies
    FOR SELECT TO authenticated USING (true);
CREATE POLICY companies_insert_auth ON companies
    FOR INSERT TO authenticated WITH CHECK (true);

ALTER TABLE sources ENABLE ROW LEVEL SECURITY;
CREATE POLICY sources_read_public ON sources
    FOR SELECT TO authenticated USING (access_scope = 'public');

ALTER TABLE source_chunks ENABLE ROW LEVEL SECURITY;
CREATE POLICY source_chunks_read_public ON source_chunks
    FOR SELECT TO authenticated USING (true);

ALTER TABLE visa_rules ENABLE ROW LEVEL SECURITY;
CREATE POLICY visa_rules_read_public ON visa_rules
    FOR SELECT TO authenticated USING (true);
