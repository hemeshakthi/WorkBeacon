from typing import List, Optional, Dict, Any
from pydantic import BaseModel

class OutreachDraftIn(BaseModel):
    recipient_name: str
    company_name: str
    message_type: str = "Informational first contact"
    tone: str = "Neutral"
    shared_context: Optional[str] = None
    target_job_id: Optional[str] = None

class ValidationCheckOut(BaseModel):
    name: str
    passed: bool
    detail: str

class OutreachDraftOut(BaseModel):
    id: Optional[str] = None
    recipient_name: str
    company_name: str
    message_type: str
    tone: str
    body_text: str
    word_count: int
    question_count: int
    validation_passed: bool
    checks: List[ValidationCheckOut]
    evidence_claims_used: List[str]

class ReplyAnalysisIn(BaseModel):
    reply_text: str
    contact_id: Optional[str] = None

class ReplyAnalysisOut(BaseModel):
    detected_intent: str
    recommended_action: str
    suggested_reply: str
    next_actor: str = "candidate"
