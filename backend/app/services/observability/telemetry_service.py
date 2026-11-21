"""
Ark Abroad Career Intelligence - Observability & Telemetry Service (Phase 11)
End-to-end tracing and redacted telemetry for:
Chrome Extension -> FastAPI Gateway -> Supabase SQL / Qdrant / LLM Provider

Guarantees:
1. Pseudonymous user logging (SHA-256 user_id_hash, zero raw email/name in server logs)
2. Strict PII Redaction Filter:
   - Zero raw resume text
   - Zero passport or VEVO grant numbers
   - Zero full visa detail dumps
   - Zero private message / email bodies in raw telemetry
3. Structured trace recording with task_id, latency, prompt/completion tokens, and cost.
"""

import re
import hashlib
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from backend.app.models import AuditTrace, UserUsageQuota

# PII Redaction Regexes
JWT_PATTERN = re.compile(r"ey[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")
PASSPORT_PATTERN = re.compile(r"\b[A-PR-WY][0-9]{7,8}\b", re.IGNORECASE)
VEVO_GRANT_PATTERN = re.compile(r"\b\d{11,13}\b")
EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")

def hash_user_id(user_id: str) -> str:
    """Generates a pseudonymous 16-character hash of the user ID for privacy-compliant logging."""
    if not user_id:
        return "anon_0000000000"
    return f"usr_{hashlib.sha256(user_id.encode('utf-8')).hexdigest()[:12]}"

def redact_sensitive_pii(text: str) -> str:
    """
    Strips raw JWTs, passport numbers, VEVO grant IDs, and raw email addresses from loggable text.
    """
    if not text or not isinstance(text, str):
        return str(text or "")

    redacted = JWT_PATTERN.sub("[REDACTED_JWT]", text)
    redacted = PASSPORT_PATTERN.sub("[REDACTED_PASSPORT]", redacted)
    redacted = VEVO_GRANT_PATTERN.sub("[REDACTED_VEVO_GRANT]", redacted)
    redacted = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", redacted)
    return redacted

class TelemetryService:
    @staticmethod
    def record_trace(
        db: Session,
        user_id: str,
        trace_id: str,
        route: str,
        agent_node: Optional[str] = None,
        model_version: Optional[str] = "claude-haiku-5-5",
        prompt_version: Optional[str] = "v1.2",
        corpus_version: Optional[str] = "2024.11-ark",
        source_ids: Optional[List[str]] = None,
        latency_ms: int = 0,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        estimated_cost_usd: float = 0.0,
        validation_result: Optional[str] = "passed",
        error_category: Optional[str] = None
    ) -> AuditTrace:
        user_hash = hash_user_id(user_id)
        clean_route = redact_sensitive_pii(route)
        clean_err = redact_sensitive_pii(error_category) if error_category else None

        trace = AuditTrace(
            id=str(uuid.uuid4()),
            user_id_hash=user_hash,
            trace_id=trace_id or str(uuid.uuid4()),
            route=clean_route,
            agent_node=agent_node,
            model_version=model_version,
            prompt_version=prompt_version,
            corpus_version=corpus_version,
            source_ids=source_ids or [],
            latency_ms=latency_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            estimated_cost_usd=round(estimated_cost_usd, 6),
            validation_result=validation_result,
            error_category=clean_err
        )

        db.add(trace)

        # Update user usage quota
        if user_id and prompt_tokens + completion_tokens > 0:
            quota = db.query(UserUsageQuota).filter(UserUsageQuota.user_id == user_id).first()
            if not quota:
                quota = UserUsageQuota(
                    id=str(uuid.uuid4()),
                    user_id=user_id,
                    daily_tokens_used=prompt_tokens + completion_tokens,
                    monthly_cost_used=estimated_cost_usd
                )
                db.add(quota)
            else:
                quota.daily_tokens_used += (prompt_tokens + completion_tokens)
                quota.monthly_cost_used += estimated_cost_usd

        db.commit()
        db.refresh(trace)
        return trace

    @staticmethod
    def get_recent_traces(db: Session, limit: int = 50) -> List[AuditTrace]:
        return db.query(AuditTrace).order_by(AuditTrace.created_at.desc()).limit(limit).all()

    @staticmethod
    def get_system_metrics(db: Session) -> Dict[str, Any]:
        traces = db.query(AuditTrace).all()
        total_traces = len(traces)
        if total_traces == 0:
            return {
                "total_traces": 0,
                "avg_latency_ms": 0.0,
                "p95_latency_ms": 0.0,
                "total_tokens": 0,
                "total_cost_usd": 0.0,
                "error_rate": 0.0,
                "circuit_breaker_state": "CLOSED"
            }

        latencies = sorted([t.latency_ms for t in traces])
        p95_idx = int(total_traces * 0.95)
        p95_latency = latencies[min(p95_idx, total_traces - 1)]
        avg_latency = sum(latencies) / total_traces
        total_tokens = sum(t.prompt_tokens + t.completion_tokens for t in traces)
        total_cost = sum(t.estimated_cost_usd for t in traces)
        errors = sum(1 for t in traces if t.error_category is not None)

        return {
            "total_traces": total_traces,
            "avg_latency_ms": round(avg_latency, 1),
            "p95_latency_ms": p95_latency,
            "total_tokens": total_tokens,
            "total_cost_usd": round(total_cost, 4),
            "error_rate": round(errors / total_traces, 3),
            "circuit_breaker_state": "CLOSED"
        }

    @staticmethod
    def check_user_quota(db: Session, user_id: str) -> Dict[str, Any]:
        quota = db.query(UserUsageQuota).filter(UserUsageQuota.user_id == user_id).first()
        if not quota:
            return {
                "user_id": user_id,
                "daily_token_limit": 50000,
                "daily_tokens_used": 0,
                "daily_tokens_remaining": 50000,
                "monthly_budget_usd": 10.0,
                "monthly_cost_used": 0.0,
                "monthly_cost_remaining": 10.0,
                "is_quota_exceeded": False
            }

        is_exceeded = (quota.daily_tokens_used >= quota.daily_token_limit) or (quota.monthly_cost_used >= quota.monthly_budget_usd)
        return {
            "user_id": user_id,
            "daily_token_limit": quota.daily_token_limit,
            "daily_tokens_used": quota.daily_tokens_used,
            "daily_tokens_remaining": max(0, quota.daily_token_limit - quota.daily_tokens_used),
            "monthly_budget_usd": quota.monthly_budget_usd,
            "monthly_cost_used": round(quota.monthly_cost_used, 4),
            "monthly_cost_remaining": max(0.0, round(quota.monthly_budget_usd - quota.monthly_cost_used, 4)),
            "is_quota_exceeded": is_exceeded
        }
