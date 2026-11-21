-- ============================================================================
-- Migration 011: Phase 11 - Evaluation, Security, Privacy, Observability & Reliability
-- ============================================================================

-- 1. Audit Traces: Structured, Redacted, Pseudonymous Observability Logs
CREATE TABLE IF NOT EXISTS audit_traces (
    id VARCHAR(64) PRIMARY KEY,
    user_id_hash VARCHAR(64) NOT NULL,
    trace_id VARCHAR(64) NOT NULL,
    route VARCHAR(128) NOT NULL,
    agent_node VARCHAR(64),
    model_version VARCHAR(64),
    prompt_version VARCHAR(32),
    corpus_version VARCHAR(32),
    source_ids JSON,
    latency_ms INTEGER NOT NULL DEFAULT 0,
    prompt_tokens INTEGER NOT NULL DEFAULT 0,
    completion_tokens INTEGER NOT NULL DEFAULT 0,
    estimated_cost_usd REAL NOT NULL DEFAULT 0.0,
    validation_result VARCHAR(32),
    error_category VARCHAR(64),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_audit_traces_trace_id ON audit_traces(trace_id);
CREATE INDEX IF NOT EXISTS idx_audit_traces_user_hash ON audit_traces(user_id_hash);
CREATE INDEX IF NOT EXISTS idx_audit_traces_created_at ON audit_traces(created_at);

-- 2. Privacy Consents: Granular, Revocable Consent Records (GDPR & APPs)
CREATE TABLE IF NOT EXISTS privacy_consents (
    id VARCHAR(64) PRIMARY KEY,
    user_id VARCHAR(64) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    consent_type VARCHAR(64) NOT NULL,
    granted BOOLEAN NOT NULL DEFAULT FALSE,
    granted_at TIMESTAMP WITH TIME ZONE,
    revoked_at TIMESTAMP WITH TIME ZONE,
    ip_hash VARCHAR(64),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_user_consent UNIQUE (user_id, consent_type)
);

CREATE INDEX IF NOT EXISTS idx_privacy_consents_user ON privacy_consents(user_id);

-- 3. User Usage Quotas: Rate Limiting & Cost Control Protections
CREATE TABLE IF NOT EXISTS user_usage_quotas (
    id VARCHAR(64) PRIMARY KEY,
    user_id VARCHAR(64) NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    daily_token_limit INTEGER NOT NULL DEFAULT 50000,
    daily_tokens_used INTEGER NOT NULL DEFAULT 0,
    monthly_budget_usd REAL NOT NULL DEFAULT 10.0,
    monthly_cost_used REAL NOT NULL DEFAULT 0.0,
    last_reset_date DATE DEFAULT CURRENT_DATE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_user_usage_quotas_user ON user_usage_quotas(user_id);

-- 4. Evaluation Benchmarks: Versioned Evaluation Test Runs
CREATE TABLE IF NOT EXISTS evaluation_benchmarks (
    id VARCHAR(64) PRIMARY KEY,
    benchmark_type VARCHAR(64) NOT NULL,
    strategy_or_model VARCHAR(64) NOT NULL,
    metrics_payload JSON NOT NULL,
    passed BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_evaluation_benchmarks_type ON evaluation_benchmarks(benchmark_type);
