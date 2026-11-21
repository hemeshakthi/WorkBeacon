-- ==============================================================================
-- Migration 010: Phase 10 - Career Assistant Orchestrator & Next Best Action Engine
-- Creates tables for LangGraph state checkpoints, workflow execution history,
-- human approval checkpoints, tool call provenance, and dynamic Next Best Actions.
-- ==============================================================================

-- 1. Workflow Runs & State Checkpoints Table
CREATE TABLE IF NOT EXISTS workflow_runs (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    thread_id VARCHAR(100) NOT NULL,
    intent VARCHAR(50) NOT NULL,
    complexity VARCHAR(20) DEFAULT 'multi_step',
    status VARCHAR(50) NOT NULL DEFAULT 'running', -- running, interrupted_awaiting_review, completed, failed
    current_node VARCHAR(100),
    completed_nodes JSONB DEFAULT '[]'::jsonb,
    state_snapshot JSONB DEFAULT '{}'::jsonb,
    shared_entity_ids JSONB DEFAULT '{}'::jsonb,
    tool_calls JSONB DEFAULT '[]'::jsonb,
    blocker_question VARCHAR(500),
    blocker_answer TEXT,
    approval_status VARCHAR(50), -- pending, approved, rejected
    approval_actor VARCHAR(100),
    approval_payload_hash VARCHAR(64),
    approved_at TIMESTAMPTZ,
    result_payload JSONB DEFAULT '{}'::jsonb,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_workflow_runs_user ON workflow_runs(user_id);
CREATE INDEX IF NOT EXISTS idx_workflow_runs_thread ON workflow_runs(thread_id);
CREATE INDEX IF NOT EXISTS idx_workflow_runs_status ON workflow_runs(status);

-- 2. Next Best Actions Table
CREATE TABLE IF NOT EXISTS next_best_actions (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    action_type VARCHAR(50) NOT NULL, -- missing_evidence, job_review, work_rights_recheck, pending_reply, reminder_due, interview_prep, stale_company
    priority INT NOT NULL DEFAULT 3, -- 1 (highest) to 5 (lowest)
    title VARCHAR(255) NOT NULL,
    why_rationale TEXT NOT NULL,
    related_entity_type VARCHAR(50), -- job, contact, visa, profile, company
    related_entity_id VARCHAR(36),
    action_button_label VARCHAR(100) DEFAULT 'View',
    target_view VARCHAR(50) DEFAULT 'today', -- today, jobs, network, visa, profile, messages
    status VARCHAR(50) NOT NULL DEFAULT 'active', -- active, dismissed, completed
    freshness_timestamp TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_next_best_actions_user_status ON next_best_actions(user_id, status);
CREATE INDEX IF NOT EXISTS idx_next_best_actions_priority ON next_best_actions(priority);
