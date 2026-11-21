-- ==============================================================================
-- Migration 008: Phase 8 - Outreach Strategy, Message Copilot & Quality Gate
-- Schema updates for grounded outreach strategies, deterministic quality checks,
-- bounded repair attempts, evidence lineage, and honest audit trails.
-- ==============================================================================

-- 1. Extend Outreach Records Table
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS strategy JSONB DEFAULT '{}'::jsonb;
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS quality_checks JSONB DEFAULT '[]'::jsonb;
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS evidence_claims JSONB DEFAULT '[]'::jsonb;
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS pinned_project_ids JSONB DEFAULT '[]'::jsonb;
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS prompt_version TEXT DEFAULT 'v1.0';
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS policy_version TEXT DEFAULT 'ark_outreach_policy_v1';
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS model_identity TEXT DEFAULT 'Ark FastAPI Grounded Engine';
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS repair_attempted BOOLEAN DEFAULT FALSE;
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS repair_successful BOOLEAN DEFAULT FALSE;
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS previous_draft_text TEXT;
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS channel TEXT DEFAULT 'LinkedIn';
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS word_count INT;
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS question_count INT;
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT NOW();

CREATE INDEX IF NOT EXISTS idx_outreach_records_contact_id ON outreach_records(contact_id);
CREATE INDEX IF NOT EXISTS idx_outreach_records_job_id ON outreach_records(job_id);
CREATE INDEX IF NOT EXISTS idx_outreach_records_status ON outreach_records(status);
