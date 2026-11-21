"""
Ark Abroad Career Intelligence - Company Research Schemas (Phase 7)
Defines schemas for employer research, real background tasks, official source citations,
and tripartite fact/inference/recommendation isolation.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field

class CompanySourceOut(BaseModel):
    publisher: str
    url: str
    title: str
    exact_passage: str
    publication_date: Optional[str] = None
    retrieval_date: str
    checksum: str = Field(description="SHA-256 hash of exact source passage")

class EngineeringSignal(BaseModel):
    title: str
    source_url: str
    exact_passage: str
    publication_date: Optional[str] = None
    checksum: Optional[str] = None
    tech_stack: List[str] = []
    relevance_to_candidate: Optional[str] = None

class RoleListing(BaseModel):
    title: str
    url: str
    location: Optional[str] = "Australia"
    rechecked: bool = True
    recheck_status: str = "active"

class CompanyResearchStartIn(BaseModel):
    company_name: Optional[str] = None
    domain: Optional[str] = None
    job_id: Optional[str] = None
    target_role: Optional[str] = "Software Engineer"
    location: Optional[str] = "Sydney, NSW"

class CompanyResearchEvent(BaseModel):
    timestamp: str
    step: str
    message: str
    status: str = "in_progress" # in_progress, completed, failed

class CompanyResearchTaskOut(BaseModel):
    id: str
    company_name: str
    domain: str
    job_id: Optional[str] = None
    target_role: Optional[str] = None
    location: Optional[str] = None
    status: str
    progress_pct: int
    current_step: str
    events: List[Dict[str, Any]] = []
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: Optional[Any] = None
    updated_at: Optional[Any] = None

    class Config:
        from_attributes = True

class CompanyResearchReport(BaseModel):
    company_name: str
    domain: str
    industry: Optional[str] = None
    overview: Dict[str, Any]
    products: List[Dict[str, Any]] = []
    locations: List[str] = []
    engineering_signals: List[Dict[str, Any]] = []
    current_roles: List[Dict[str, Any]] = []
    hiring_sponsorship_language: Optional[str] = None
    team_context: List[Dict[str, Any]] = []
    conversation_topics: List[str] = []
    unknowns: List[str] = []
    refresh_date: str
    sources: List[CompanySourceOut] = []
    sourced_facts: List[Dict[str, Any]] = []
    inferences: List[Dict[str, Any]] = []
    recommendations: List[Dict[str, Any]] = []

class CompanyOut(BaseModel):
    id: str
    name: str
    domain: str
    industry: Optional[str] = None
    locations: List[Any] = []
    overview: Dict[str, Any] = {}
    products: List[Any] = []
    engineering_signals: List[Any] = []
    hiring_signals: List[Any] = []
    current_roles: List[Any] = []
    hiring_sponsorship_language: Optional[str] = None
    team_context: List[Any] = []
    conversation_topics: List[Any] = []
    unknowns: List[Any] = []
    sources: List[Any] = []
    sourced_facts: List[Any] = []
    inferences: List[Any] = []
    recommendations: List[Any] = []
    research_status: str = "unresearched"
    last_researched_at: Optional[Any] = None
    created_at: Optional[Any] = None
    updated_at: Optional[Any] = None

    class Config:
        from_attributes = True
