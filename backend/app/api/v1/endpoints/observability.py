from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from backend.app.database import get_db
from backend.app.dependencies import get_current_user_id
from backend.app.schemas.privacy_observability import (
    AuditTraceCreate, AuditTraceOut, UsageQuotaOut, SystemMetricsOut
)
from backend.app.services.observability.telemetry_service import TelemetryService

router = APIRouter()

@router.post("/trace", response_model=AuditTraceOut)
def record_trace(
    payload: AuditTraceCreate,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """Logs an authenticated, PII-redacted, pseudonymous trace event."""
    trace = TelemetryService.record_trace(
        db=db,
        user_id=user_id,
        trace_id=payload.trace_id,
        route=payload.route,
        agent_node=payload.agent_node,
        model_version=payload.model_version,
        prompt_version=payload.prompt_version,
        corpus_version=payload.corpus_version,
        source_ids=payload.source_ids,
        latency_ms=payload.latency_ms,
        prompt_tokens=payload.prompt_tokens,
        completion_tokens=payload.completion_tokens,
        estimated_cost_usd=payload.estimated_cost_usd,
        validation_result=payload.validation_result,
        error_category=payload.error_category
    )
    return trace

@router.get("/traces", response_model=List[AuditTraceOut])
def get_recent_traces(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """Retrieves recent pseudonymous trace events."""
    return TelemetryService.get_recent_traces(db=db, limit=limit)

@router.get("/metrics", response_model=SystemMetricsOut)
def get_system_metrics(
    db: Session = Depends(get_db)
):
    """Retrieves aggregated observability metrics (latency p95, cost, error rates, circuit breaker state)."""
    return TelemetryService.get_system_metrics(db=db)

@router.get("/quota", response_model=UsageQuotaOut)
def get_user_quota(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """Checks daily token limit, monthly budget, and quota exhaustion for current user."""
    return TelemetryService.check_user_quota(db=db, user_id=user_id)
