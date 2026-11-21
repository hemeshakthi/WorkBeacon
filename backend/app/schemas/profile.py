from typing import List, Optional
from pydantic import BaseModel

class ProjectIn(BaseModel):
    name: str
    category: str
    one_liner: str
    contribution: str
    architecture: Optional[str] = None
    technologies: List[str] = []
    proof_links: List[str] = []
    use_in_outreach: bool = True

class ProjectOut(ProjectIn):
    id: str
    user_id: str

    class Config:
        from_attributes = True

class CandidateProfileUpdate(BaseModel):
    display_name: Optional[str] = None
    headline: Optional[str] = None
    summary: Optional[str] = None
    target_roles: Optional[List[str]] = None
    preferred_states: Optional[List[str]] = None

class CandidateProfileOut(BaseModel):
    id: str
    user_id: str
    display_name: str
    headline: Optional[str] = None
    summary: Optional[str] = None
    target_roles: List[str] = []
    preferred_states: List[str] = []
    version: int

    class Config:
        from_attributes = True
