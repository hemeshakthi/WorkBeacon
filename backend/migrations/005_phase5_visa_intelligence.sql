-- ==============================================================================
-- Migration 005: Phase 5 - Australian Visa & Work-Rights Intelligence
-- Official source registry, visa rule metadata, student shift fortnight tracking,
-- and work rights profile enhancements.
-- ==============================================================================

-- 1. Extend work_rights_profiles
ALTER TABLE work_rights_profiles ADD COLUMN IF NOT EXISTS current_location TEXT DEFAULT 'onshore';
ALTER TABLE work_rights_profiles ADD COLUMN IF NOT EXISTS course_status TEXT DEFAULT 'in_session';
ALTER TABLE work_rights_profiles ADD COLUMN IF NOT EXISTS scheduled_breaks JSONB DEFAULT '[]'::jsonb;
ALTER TABLE work_rights_profiles ADD COLUMN IF NOT EXISTS verification_date DATE;
ALTER TABLE work_rights_profiles ADD COLUMN IF NOT EXISTS is_research_degree BOOLEAN DEFAULT FALSE;
ALTER TABLE work_rights_profiles ADD COLUMN IF NOT EXISTS mandatory_placement BOOLEAN DEFAULT FALSE;

-- 2. Extend work_shifts
ALTER TABLE work_shifts ADD COLUMN IF NOT EXISTS start_time TEXT;
ALTER TABLE work_shifts ADD COLUMN IF NOT EXISTS end_time TEXT;
ALTER TABLE work_shifts ADD COLUMN IF NOT EXISTS unpaid_break_minutes INT DEFAULT 0;

-- 3. Extend sources with exact passages and version supersession
ALTER TABLE sources ADD COLUMN IF NOT EXISTS subclass_or_condition TEXT;
ALTER TABLE sources ADD COLUMN IF NOT EXISTS raw_snapshot TEXT;
ALTER TABLE sources ADD COLUMN IF NOT EXISTS exact_passage TEXT;
ALTER TABLE sources ADD COLUMN IF NOT EXISTS supersedes_version TEXT;
ALTER TABLE sources ADD COLUMN IF NOT EXISTS retrieved_at TIMESTAMPTZ DEFAULT NOW();

CREATE INDEX IF NOT EXISTS idx_sources_subclass ON sources(subclass_or_condition);
CREATE INDEX IF NOT EXISTS idx_visa_rules_subclass ON visa_rules(subclass);
CREATE INDEX IF NOT EXISTS idx_visa_rules_rule_code ON visa_rules(rule_code);
