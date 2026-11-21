-- ==============================================================================
-- Migration 009: Phase 9 - Reply Copilot, Relationship Memory & Outreach Pipeline
-- Schema updates for persistent relationship memory, reply intent classification,
-- durable reminders with timezone support, weekly progress goals, and full lifecycle pipeline.
-- ==============================================================================

-- 1. Extend Contacts Table for Relationship Memory
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS email TEXT;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS topics_discussed JSONB DEFAULT '[]'::jsonb;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS recipient_requests JSONB DEFAULT '[]'::jsonb;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS candidate_commitments JSONB DEFAULT '[]'::jsonb;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS recipient_commitments JSONB DEFAULT '[]'::jsonb;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS pending_actor TEXT DEFAULT 'candidate';
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS next_action TEXT;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS next_action_due TIMESTAMPTZ;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS last_interaction_at TIMESTAMPTZ;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS source_message_ids JSONB DEFAULT '[]'::jsonb;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS user_corrections TEXT;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS email_body_retention TEXT DEFAULT 'compact_summary';
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS weekly_goal INT DEFAULT 15;
ALTER TABLE contacts ADD COLUMN IF NOT EXISTS goal_enabled BOOLEAN DEFAULT TRUE;

CREATE INDEX IF NOT EXISTS idx_contacts_email ON contacts(email);
CREATE INDEX IF NOT EXISTS idx_contacts_stage ON contacts(stage);
CREATE INDEX IF NOT EXISTS idx_contacts_next_action_due ON contacts(next_action_due);

-- 2. Extend Outreach Records for Reply Copilot
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS reply_evidence_span TEXT;
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS reply_commitments JSONB DEFAULT '{}'::jsonb;
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS reply_urgency TEXT DEFAULT 'medium';
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS next_actor TEXT DEFAULT 'candidate';
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS reply_draft_text TEXT;
ALTER TABLE outreach_records ADD COLUMN IF NOT EXISTS reply_draft_approved BOOLEAN DEFAULT FALSE;

-- 3. Extend Reminders Table for Timezone & Lifecycle
ALTER TABLE reminders ADD COLUMN IF NOT EXISTS contact_id TEXT;
ALTER TABLE reminders ADD COLUMN IF NOT EXISTS timezone TEXT DEFAULT 'Australia/Sydney';
ALTER TABLE reminders ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'active';
ALTER TABLE reminders ADD COLUMN IF NOT EXISTS channel TEXT DEFAULT 'chrome_alarm';

CREATE INDEX IF NOT EXISTS idx_reminders_contact_id ON reminders(contact_id);
CREATE INDEX IF NOT EXISTS idx_reminders_status ON reminders(status);
