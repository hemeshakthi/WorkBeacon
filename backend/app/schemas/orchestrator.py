from datetime import datetime
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

class OrchestratorClassifyIn(BaseModel):
    query: str
    job_id: Optional[str] = None
    contact_id: Optional[str] = None
    company_name: Optional[str] = None

class OrchestratorClassifyOut(BaseModel):
    intent: str
    complexity: str # direct, multi_step
    readiness_passed: bool
    blocker_question: Optional[str] = None
    context_snapshot: Dict[str, Any] = Field(default_factory=dict)
    shared_entity_ids: Dict[str, Any] = Field(default_factory=dict)

class OrchestratorRunIn(BaseModel):
    query: str
    intent: Optional[str] = None
    job_id: Optional[str] = None
    contact_id: Optional[str] = None
    company_name: Optional[str] = None
    blocker_answer: Optional[str] = None
    thread_id: Optional[str] = None
    force_node_failure: Optional[str] = None # For testing failure & resumption

class OrchestratorRunOut(BaseModel):
    run_id: str
    thread_id: str
    intent: str
    complexity: str # direct, multi_step
    status: str # running, interrupted_awaiting_review, completed, failed
    current_node: Optional[str] = None
    completed_nodes: List[str] = Field(default_factory=list)
    blocker_question: Optional[str] = None
    shared_entity_ids: Dict[str, Any] = Field(default_factory=dict)
    context_snapshot: Dict[str, Any] = Field(default_factory=dict)
    tool_calls: List[Dict[str, Any]] = Field(default_factory=list)
    awaiting_approval: bool = False
    approval_payload_hash: Optional[str] = None
    draft_output: Optional[Dict[str, Any]] = None
    validation_passed: bool = True
    result_payload: Dict[str, Any] = Field(default_factory=dict)
    error_message: Optional[str] = None

class OrchestratorResumeIn(BaseModel):
    run_id: str
    decision: str = "approved" # approved, rejected
    actor: str = "user"
    edited_payload: Optional[Dict[str, Any]] = None

class NextBestActionOut(BaseModel):
    id: str
    action_type: str
    priority: int # 1 to 5
    title: str
    why_rationale: str
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[str] = None
    action_button_label: str = "View"
    target_view: str = "today"
    status: str = "active"
    freshness_timestamp: Optional[datetime] = None

    class Config:
        from_attributes = True

class NextBestActionUpdateIn(BaseModel):
    status: str # active, dismissed, completed
