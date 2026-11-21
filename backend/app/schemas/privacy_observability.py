from typing import List, Dict, Any, Optional
from datetime import datetime, date
from pydantic import BaseModel, Field

# ==================== PRIVACY SCHEMAS ====================

class ConsentRecordIn(BaseModel):
    consent_type: str = Field(..., description="e.g. resume_parsing, pasted_email_processing, company_research, analytics")
    granted: bool = Field(..., description="Whether consent is given or revoked")

class ConsentRecordOut(BaseModel):
    id: str
    user_id: str
    consent_type: str
    granted: bool
    granted_at: Optional[datetime] = None
    revoked_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

class ConsentListOut(BaseModel):
    consents: List[ConsentRecordOut]

class DataExportOut(BaseModel):
    user_id: str
    exported_at: datetime
    profile: Optional[Dict[str, Any]] = None
    work_rights: Optional[Dict[str, Any]] = None
    education: List[Dict[str, Any]] = []
    experiences: List[Dict[str, Any]] = []
    projects: List[Dict[str, Any]] = []
    skill_evidences: List[Dict[str, Any]] = []
    jobs: List[Dict[str, Any]] = []
    contacts: List[Dict[str, Any]] = []
    outreach_records: List[Dict[str, Any]] = []
    reminders: List[Dict[str, Any]] = []
    workflow_runs: List[Dict[str, Any]] = []
    consents: List[Dict[str, Any]] = []

class DeleteAllDataOut(BaseModel):
    user_id: str
    status: str = "deleted"
    sql_records_purged: int
    storage_files_purged: int
    vector_chunks_purged: int
    cache_entries_cleared: int
    timestamp: datetime

# ==================== OBSERVABILITY SCHEMAS ====================

class AuditTraceCreate(BaseModel):
    user_id_hash: str
    trace_id: str
    route: str
    agent_node: Optional[str] = None
    model_version: Optional[str] = None
    prompt_version: Optional[str] = None
    corpus_version: Optional[str] = None
    source_ids: Optional[List[str]] = None
    latency_ms: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0
    validation_result: Optional[str] = None
    error_category: Optional[str] = None

class AuditTraceOut(BaseModel):
    id: str
    user_id_hash: str
    trace_id: str
    route: str
    agent_node: Optional[str] = None
    model_version: Optional[str] = None
    latency_ms: int
    estimated_cost_usd: float
    validation_result: Optional[str] = None
    error_category: Optional[str] = None
    created_at: datetime

class UsageQuotaOut(BaseModel):
    user_id: str
    daily_token_limit: int
    daily_tokens_used: int
    daily_tokens_remaining: int
    monthly_budget_usd: float
    monthly_cost_used: float
    monthly_cost_remaining: float
    is_quota_exceeded: bool
    last_reset_date: Optional[date] = None

class SystemMetricsOut(BaseModel):
    total_traces: int
    avg_latency_ms: float
    p95_latency_ms: float
    total_tokens: int
    total_cost_usd: float
    error_rate: float
    circuit_breaker_state: str # CLOSED, OPEN, HALF_OPEN
