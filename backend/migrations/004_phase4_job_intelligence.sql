-- ==============================================================================
-- Migration 004: Phase 4 - User-Controlled Context Capture & Job Intelligence
-- Schema updates for structured job parser outputs, candidate matching dimensions,
-- company relationship linking, and manual contact context capture.
-- ==============================================================================

-- 1. Extend Jobs table for comprehensive structured parsing
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS parsed_data JSONB DEFAULT '{}'::jsonb;
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS source_spans JSONB DEFAULT '[]'::jsonb;
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS profile_version_used INT;
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS employment_type TEXT;
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS salary JSONB DEFAULT '{}'::jsonb;
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS closing_date DATE;
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS confidence NUMERIC(3,2) DEFAULT 1.0;
ALTER TABLE jobs ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT NOW();

-- Index for status filtering and company lookups
CREATE INDEX IF NOT EXISTS idx_jobs_company_id ON jobs(company_id);
CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at DESC);

-- 2. Extend Contacts table for manual recipient form & context capture
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS location TEXT;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS context_excerpt TEXT;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS public_work_url TEXT;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS why_contacting TEXT;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS source_url TEXT;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS provenance TEXT DEFAULT 'user_supplied';

-- Ensure foreign key from contacts to companies is indexed
CREATE INDEX IF NOT EXISTS idx_contacts_company_id ON contacts(company_id);
