from typing import Any, Optional, Dict
from pydantic import BaseModel

class ProvenanceEnvelope(BaseModel):
    field: str
    value: Any
    source_type: str
    source_id: str
    evidence_text: str
    status: str = "user_confirmed"
    captured_at: str
    last_confirmed_at: str
    confidence: float = 1.0

class APIResponse(BaseModel):
    success: bool
    data: Optional[Any] = None
    message: Optional[str] = None
    provenance: Optional[ProvenanceEnvelope] = None

class ErrorResponse(BaseModel):
    detail: str
    error_code: Optional[str] = None
