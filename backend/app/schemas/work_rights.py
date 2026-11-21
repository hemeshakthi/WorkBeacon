"""
Ark Abroad Career Intelligence - Work Rights & Visa Schemas (Phase 5)
Defines structured schemas for work-rights profile management, student hours tracking,
source citations, Fair Work internship reviews, and official pathway queries.
"""

from typing import List, Optional, Dict, Any
from datetime import date
from pydantic import BaseModel

class WorkShiftIn(BaseModel):
    employer_label: Optional[str] = None
    employer: Optional[str] = None
    shift_date: date
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    unpaid_break_minutes: Optional[int] = 0
    hours: float
    timezone: Optional[str] = "Australia/Sydney"

class WorkShiftOut(BaseModel):
    id: str
    user_id: str
    employer_label: str
    employer: Optional[str] = None
    shift_date: date
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    unpaid_break_minutes: Optional[int] = 0
    hours: float
    timezone: Optional[str] = "Australia/Sydney"
    created_at: Optional[Any] = None

    class Config:
        from_attributes = True

class WorkRightsProfileUpdate(BaseModel):
    visa_subclass: Optional[str] = None
    visa_name: Optional[str] = None
    stream: Optional[str] = None
    primary_applicant: Optional[bool] = None
    condition_codes: Optional[List[str]] = None
    expiry_date: Optional[date] = None
    current_location: Optional[str] = None
    course_status: Optional[str] = None
    term_start_date: Optional[date] = None
    term_end_date: Optional[date] = None
    scheduled_breaks: Optional[List[Dict[str, Any]]] = None
    verification_date: Optional[date] = None
    verification_state: Optional[str] = None
    course_in_session: Optional[bool] = None
    fortnight_hour_limit: Optional[int] = None
    is_research_degree: Optional[bool] = None
    mandatory_placement: Optional[bool] = None
    encrypted_notes: Optional[str] = None

class WorkRightsProfileOut(BaseModel):
    id: str
    user_id: str
    visa_subclass: str
    visa_name: str
    stream: Optional[str] = None
    primary_applicant: bool = True
    condition_codes: List[str] = []
    expiry_date: Optional[date] = None
    current_location: str = "onshore"
    course_status: str = "in_session"
    term_start_date: Optional[date] = None
    term_end_date: Optional[date] = None
    scheduled_breaks: List[Dict[str, Any]] = []
    verification_date: Optional[date] = None
    verification_state: str = "unverified"
    verification_status: Optional[str] = "unverified"
    verification_notes: Optional[str] = None
    course_in_session: bool = True
    fortnight_hour_limit: int = 48
    is_research_degree: bool = False
    mandatory_placement: bool = False
    encrypted_notes: Optional[str] = None

    class Config:
        from_attributes = True

class FortnightCalculationOut(BaseModel):
    status: str
    condition_code: str = "8105"
    hour_limit: int = 48
    total_hours_used: Optional[float] = 0.0
    employer_breakdown: Optional[Dict[str, float]] = None
    is_scheduled_break: Optional[bool] = False
    alert_message: Optional[str] = None
    active_window: Dict[str, Any]
    overlapping_windows: Dict[str, Any]
    planning_disclaimer: str
    disclaimer: Optional[str] = None

class InternshipReviewIn(BaseModel):
    raw_text: Optional[str] = None
    ad_text: Optional[str] = None

class InternshipReviewOut(BaseModel):
    payment_status: str
    payment_detail: str
    stated_hours: Optional[str] = None
    vocational_placement_criteria: Dict[str, Any]
    award_references: List[str] = []
    missing_terms: List[str] = []
    guidance_summary: str
    fair_work_guidance_url: str
    disclaimer: str

class VisaQueryIn(BaseModel):
    question: Optional[str] = None
    query: Optional[str] = None
    subclass: Optional[str] = "500"
    condition_code: Optional[str] = "8105"

class OfficialSourceCitation(BaseModel):
    publisher: str
    url: str
    exact_passage: str
    id: Optional[str] = None
    effective_date: Optional[str] = None
    content_hash: Optional[str] = None

class VisaQueryOut(BaseModel):
    status: str
    target_subclass: str
    target_condition: str
    direct_explanation: str
    blocker_question: str
    official_source: OfficialSourceCitation
    cited_source: Optional[Dict[str, Any]] = None
    disclaimer: str
