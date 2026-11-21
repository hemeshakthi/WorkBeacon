"""
Ark Abroad Career Intelligence - Contact Schemas (Phase 4)
Defines schemas for manual recipient form context capture and outreach CRM contacts.
"""

from typing import Optional, Any
from pydantic import BaseModel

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
    provenance: Optional[str] = "user_supplied"
    company_id: Optional[str] = None

class ContactStageUpdate(BaseModel):
    stage: str

class ContactOut(ContactIn):
    id: str
    user_id: str
    do_not_contact: bool = False
    created_at: Optional[Any] = None
    updated_at: Optional[Any] = None

    class Config:
        from_attributes = True
