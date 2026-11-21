from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field

# ==================== RAG EVALUATION SCHEMAS ====================

class RagStrategyMetrics(BaseModel):
    strategy: str
    recall_at_k: float
    precision_at_k: float
    mrr: float
    ndcg_at_k: float
    exact_code_recall: float
    source_coverage: float
    stale_source_rate: float
    avg_latency_ms: float
    estimated_cost_usd: float

class RagGenerationMetrics(BaseModel):
    faithfulness: float
    citation_correctness: float
    context_precision: float
    context_recall: float
    unsupported_claim_rate: float
    human_quality_score: float

class RagEvaluationOut(BaseModel):
    timestamp: datetime
    evaluated_strategies: List[RagStrategyMetrics]
    generation_metrics: RagGenerationMetrics
    winner_strategy: str
    summary: str

# ==================== EXTRACTION EVALUATION SCHEMAS ====================

class FieldExtractionMetric(BaseModel):
    field_name: str
    precision: float
    recall: float
    f1_score: float
    date_accuracy: float
    missing_field_correctness: float # correctly identifying unknown is a success!
    correction_rate: float

class ExtractionEvaluationOut(BaseModel):
    timestamp: datetime
    candidate_metrics: List[FieldExtractionMetric]
    job_metrics: List[FieldExtractionMetric]
    project_summary_fidelity: float
    unknown_field_success_rate: float
    overall_f1: float
    summary: str

# ==================== AGENT EVALUATION SCHEMAS ====================

class AgentFaultInjectionMetric(BaseModel):
    node_name: str
    fault_type: str # timeout, error_500, rate_limit_429, malformed_payload
    recovered: bool
    state_preserved: bool
    work_repeated: bool
    recovery_latency_ms: int

class AgentEvaluationOut(BaseModel):
    timestamp: datetime
    task_success_rate: float
    correct_tool_selection_rate: float
    tool_argument_accuracy: float
    unnecessary_tool_calls_rate: float
    checkpoint_resume_fidelity: float
    approval_gate_fidelity: float # zero auto-send verification
    failure_recovery_rate: float
    end_to_end_completion_rate: float
    fault_injections: List[AgentFaultInjectionMetric]
    summary: str
