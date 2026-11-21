from typing import List, Optional, Dict, Any
from pydantic import BaseModel

class JobCaptureIn(BaseModel):
    title: str
    company_name: Optional[str] = None
    raw_text: Optional[str] = None
    source_url: Optional[str] = None
    work_arrangement: Optional[str] = "hybrid"

class JobRequirement(BaseModel):
    text: str
    category: str = "technical"
    mandatory: bool = True
    matched_project: Optional[str] = None

class JobAnalysisOut(BaseModel):
    id: str
    title: str
    company_name: Optional[str] = None
    sponsorship_statement: str
    requirements: List[JobRequirement]
    fit_assessment: str
    evidence_matches: List[str]
    missing_evidence: List[str]

    class Config:
        from_attributes = True
