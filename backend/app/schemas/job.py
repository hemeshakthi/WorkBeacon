"""
Ark Abroad Career Intelligence - Job Schemas (Phase 4)
Defines structured input and output schemas for job parsing, candidate matching,
status progression, and company linking.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, computed_field

class JobParseIn(BaseModel):
    raw_text: str
    source_url: Optional[str] = None

class JobCaptureIn(BaseModel):
    title: str
    company_name: Optional[str] = None
    raw_text: Optional[str] = None
    source_url: Optional[str] = None
    work_arrangement: Optional[str] = "hybrid"
    employment_type: Optional[str] = None
    location: Optional[str] = None
    salary: Optional[Dict[str, Any]] = None
    parsed_data: Optional[Dict[str, Any]] = None
    source_spans: Optional[List[Dict[str, Any]]] = None
    sponsorship_statement: Optional[str] = "not_stated"
    status: Optional[str] = "saved"

class JobStatusUpdate(BaseModel):
    status: str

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
    requirements: List[JobRequirement] = []
    fit_assessment: str
    evidence_matches: List[str] = []
    missing_evidence: List[str] = []

    class Config:
        from_attributes = True

class JobOut(BaseModel):
    id: str
    user_id: str
    company_id: Optional[str] = None
    title: str
    company_name: Optional[str] = None
    location: Optional[Any] = None
    work_arrangement: Optional[str] = None
    employment_type: Optional[str] = None
    status: str
    source_url: Optional[str] = None
    parsed_data: Optional[Dict[str, Any]] = None
    source_spans: Optional[List[Dict[str, Any]]] = []
    profile_version_used: Optional[int] = None
    sponsorship_statement: Optional[str] = "not_stated"
    salary: Optional[Dict[str, Any]] = None
    posted_date: Optional[str] = None
    closing_date: Optional[str] = None
    confidence: Optional[float] = 1.0
    created_at: Optional[Any] = None
    updated_at: Optional[Any] = None

    @computed_field
    @property
    def job_id(self) -> str:
        return self.id

    class Config:
        from_attributes = True

class MatchDimension(BaseModel):
    dimension: str
    status: str
    evaluation: Optional[str] = None
    matched_skills: Optional[List[str]] = None
    missing_evidence_recorded: Optional[List[str]] = None
    summary: Optional[str] = None
    disclaimer: Optional[str] = None
    wording_detected: Optional[str] = None

class JobMatchOut(BaseModel):
    job_id: str
    title: str
    company_name: Optional[str] = None
    fit_category: str
    dimensions: Dict[str, Any]
    matched_projects: List[Dict[str, Any]] = []
    profile_version_used: int = 1
