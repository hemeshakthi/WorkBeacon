from typing import Optional
from pydantic import BaseModel

class ContactIn(BaseModel):
    name: str
    role: Optional[str] = None
    company: Optional[str] = None
    profile_url: Optional[str] = None
    notes: Optional[str] = None
    stage: Optional[str] = "Researched"

class ContactStageUpdate(BaseModel):
    stage: str

class ContactOut(ContactIn):
    id: str
    user_id: str
    do_not_contact: bool

    class Config:
        from_attributes = True
