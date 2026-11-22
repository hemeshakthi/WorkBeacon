from typing import Any, Optional, Dict, List
from enum import Enum
from pydantic import BaseModel, Field

# ==================== CROSS-PHASE SHARED CONTRACTS ====================

class AgentState(str, Enum):
    """Canonical 10-state machine used by every agent."""
    IDLE = "idle"                             # No task running. Ready
    NEEDS_INPUT = "needs_input"               # A required user field is missing. Needs setup + focused question
    NEEDS_VERIFICATION = "needs_verification" # Personal/legal/source fact is unverified. Needs verification
    QUEUED = "queued"                         # Task accepted by backend. Queued
    RUNNING = "running"                       # Actual processing stage is active. Progress with real stage
    NEEDS_REVIEW = "needs_review"             # Output produced; user decision required. Review result
    COMPLETE = "complete"                     # Operation persisted successfully. Complete
    PARTIAL = "partial"                       # Some sources/providers failed; returned data is incomplete. Partial result + failed stage
    BLOCKED = "blocked"                       # Policy, permission or missing prerequisite prevents operation. Blocked + reason
    FAILED = "failed"                         # Task could not complete. Error + retry/cancel

AGENT_STATE_UI_MAP: Dict[str, Dict[str, str]] = {
    AgentState.IDLE: {"ui_display": "Ready", "meaning": "No task running."},
    AgentState.NEEDS_INPUT: {"ui_display": "Needs setup + focused question", "meaning": "A required user field is missing."},
    AgentState.NEEDS_VERIFICATION: {"ui_display": "Needs verification", "meaning": "Personal/legal/source fact is unverified."},
    AgentState.QUEUED: {"ui_display": "Queued", "meaning": "Task accepted by backend."},
    AgentState.RUNNING: {"ui_display": "Progress with real stage", "meaning": "Actual processing stage is active."},
    AgentState.NEEDS_REVIEW: {"ui_display": "Review result", "meaning": "Output produced; user decision required."},
    AgentState.COMPLETE: {"ui_display": "Complete", "meaning": "Operation persisted successfully."},
    AgentState.PARTIAL: {"ui_display": "Partial result + failed stage", "meaning": "Some sources/providers failed; returned data is incomplete."},
    AgentState.BLOCKED: {"ui_display": "Blocked + reason", "meaning": "Policy, permission or missing prerequisite prevents operation."},
    AgentState.FAILED: {"ui_display": "Error + retry/cancel", "meaning": "Task could not complete."}
}

class ProvenanceEnvelope(BaseModel):
    """
    Canonical provenance envelope for candidate profile fields and claims.
    Must never drift across phases.
    """
    field: str
    value: Any
    source_type: str
    source_id: str
    evidence_text: str
    status: str = "user_confirmed"
    captured_at: str
    last_confirmed_at: str
    profile_version: Optional[int] = 1
    confidence: float = 1.0

class AgentSourceItem(BaseModel):
    source_id: str
    url: Optional[str] = None
    retrieved_at: str
    effective_from: Optional[str] = None

class ValidationCheck(BaseModel):
    name: str
    passed: bool
    reason: Optional[str] = None

class ValidationResult(BaseModel):
    passed: bool = True
    checks: List[ValidationCheck] = Field(default_factory=list)

class AgentOutputEnvelope(BaseModel):
    """
    Canonical output envelope returned by all AI and deterministic copilot agents.
    Guarantees shared identity, citations, assumptions, unknowns and human-in-the-loop review.
    """
    task_id: str
    agent: str
    status: str = AgentState.NEEDS_REVIEW
    summary: str
    data: Dict[str, Any] = Field(default_factory=dict)
    sources: List[AgentSourceItem] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    unknowns: List[str] = Field(default_factory=list)
    validation: ValidationResult = Field(default_factory=ValidationResult)
    next_actions: List[str] = Field(default_factory=list)
    user_approval_required: bool = True

class APIResponse(BaseModel):
    success: bool
    data: Optional[Any] = None
    message: Optional[str] = None
    provenance: Optional[ProvenanceEnvelope] = None

class ErrorResponse(BaseModel):
    detail: str
    error_code: Optional[str] = None

