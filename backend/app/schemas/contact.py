"""
Ark Abroad Career Intelligence - Contact Schemas (Phase 7)
Defines schemas for manual recipient form context capture, contact research,
multidimensional 'Why this contact?' evaluation, and privacy-isolated CRM controls.
"""

from typing import Optional, Any, List, Dict
from pydantic import BaseModel, Field

class ContactIn(BaseModel):
    name: str
    role: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    context_excerpt: Optional[str] = None
    public_work_url: Optional[str] = None
    why_contacting: Optional[str] = None
    stage: Optional[str] = "Researched"
    profile_url: Optional[str] = None
    source_url: Optional[str] = None
    notes: Optional[str] = None
    user_relationship: Optional[str] = "none_direct"
    provenance: Optional[str] = "user_supplied"
    company_id: Optional[str] = None
    linked_job_id: Optional[str] = None
    candidate_project_id: Optional[str] = None
    email: Optional[str] = None
    topics_discussed: Optional[List[str]] = []
    recipient_requests: Optional[List[str]] = []
    candidate_commitments: Optional[List[str]] = []
    recipient_commitments: Optional[List[str]] = []
    pending_actor: Optional[str] = "candidate"
    next_action: Optional[str] = None
    next_action_due: Optional[Any] = None
    last_interaction_at: Optional[Any] = None
    source_message_ids: Optional[List[str]] = []
    user_corrections: Optional[str] = None
    email_body_retention: Optional[str] = "compact_summary"
    weekly_goal: Optional[int] = 15
    goal_enabled: Optional[bool] = True

class ContactUpdateIn(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    context_excerpt: Optional[str] = None
    public_work_url: Optional[str] = None
    why_contacting: Optional[str] = None
    profile_url: Optional[str] = None
    source_url: Optional[str] = None
    notes: Optional[str] = None
    user_relationship: Optional[str] = None
    stage: Optional[str] = None
    do_not_contact: Optional[bool] = None
    is_archived: Optional[bool] = None
    linked_job_id: Optional[str] = None
    candidate_project_id: Optional[str] = None
    email: Optional[str] = None
    topics_discussed: Optional[List[str]] = None
    recipient_requests: Optional[List[str]] = None
    candidate_commitments: Optional[List[str]] = None
    recipient_commitments: Optional[List[str]] = None
    pending_actor: Optional[str] = None
    next_action: Optional[str] = None
    next_action_due: Optional[Any] = None
    last_interaction_at: Optional[Any] = None
    source_message_ids: Optional[List[str]] = None
    user_corrections: Optional[str] = None
    email_body_retention: Optional[str] = None
    weekly_goal: Optional[int] = None
    goal_enabled: Optional[bool] = None

class ContactStageUpdate(BaseModel):
    stage: str

class ContactNoteIn(BaseModel):
    note: str

class ContactLinkJobIn(BaseModel):
    job_id: str

class ContactLinkProjectIn(BaseModel):
    project_id: str

class ContactMergeIn(BaseModel):
    target_contact_id: str
    source_contact_id: str
    confirmed: bool = Field(False, description="Explicit confirmation required to merge duplicate contacts")

class WarmIntroIn(BaseModel):
    confirmed_by: str = Field(description="Name or identifier of person confirming the link")
    relationship_type: str = Field("alumni", description="Type of relationship: former_colleague, alumni, meetup, mutual_collaborator")
    context: str = Field(description="Specific context of the relationship")

class ContactDimensionEvaluation(BaseModel):
    status: str # "verified", "partial", "unverified", "not_applicable"
    evidence: Optional[str] = None
    reason: str
    source: Optional[str] = None

class WhyThisContactOut(BaseModel):
    contact_id: str
    contact_name: str
    company_name: Optional[str] = None
    dimensions: Dict[str, ContactDimensionEvaluation]
    overall_summary: str
    disclaimer: str = "Ark Abroad contact evaluations are based strictly on user-supplied context and verified public facts. No opaque network score is calculated."

class ContactResearchOut(BaseModel):
    contact_id: str
    contact_name: str
    current_role: Optional[str] = None
    public_work: List[Dict[str, Any]] = []
    expertise: List[str] = []
    topics: List[str] = []
    unknowns: List[str] = []
    sources: List[Dict[str, Any]] = []
    safety_notice: str = "In accordance with Ark privacy policy, no hiring authority, private email/phone, visa status, or private relationship was inferred."

class ContactOut(ContactIn):
    id: str
    user_id: str
    do_not_contact: bool = False
    is_archived: bool = False
    research_data: Optional[Dict[str, Any]] = {}
    why_this_contact: Optional[Dict[str, Any]] = {}
    relationship_links: Optional[List[Dict[str, Any]]] = []
    notes_history: Optional[List[Dict[str, Any]]] = []
    replied_at: Optional[Any] = None
    last_contacted_at: Optional[Any] = None
    created_at: Optional[Any] = None
    updated_at: Optional[Any] = None

    class Config:
        from_attributes = True

class ContactCheckDuplicateIn(BaseModel):
    name: Optional[str] = None
    company: Optional[str] = None
    email: Optional[str] = None
    profile_url: Optional[str] = None

class ContactCheckDuplicateOut(BaseModel):
    is_duplicate: bool
    match_type: str # strong, soft, none
    matched_contact_id: Optional[str] = None
    matched_contact_name: Optional[str] = None
    matched_field: Optional[str] = None
    requires_user_confirmation: bool = False

class OutreachPipelineItemOut(BaseModel):
    contact_id: str
    name: str
    role: Optional[str] = None
    company: Optional[str] = None
    related_job_id: Optional[str] = None
    related_job_title: Optional[str] = None
    stage: str
    last_interaction_at: Optional[str] = None
    next_action: Optional[str] = None
    next_action_due: Optional[str] = None
    topics_discussed: List[str] = []
    pending_actor: str = "candidate"
    do_not_contact: bool = False
    is_archived: bool = False
    reminders_count: int = 0

class WeeklyProgressOut(BaseModel):
    sent_user_confirmed_count: int
    weekly_goal: int = 15
    goal_enabled: bool = True
    period_start: str
    period_end: str
    status: str
    guidance: str = "Ark methodology recommends high-quality, targeted research over volume. 15-20 tailored notes/week is a sustainable guideline, not a quota. Avoid mass outreach."

class GoalUpdateIn(BaseModel):
    weekly_goal: int = 15
    goal_enabled: bool = True
