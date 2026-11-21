from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field

# ==================== PROJECTS ====================
class ProjectIn(BaseModel):
    name: str
    category: str
    one_liner: str
    problem: Optional[str] = None
    outcome: Optional[str] = None
    contribution: str
    contribution_bullets: List[str] = []
    architecture: Optional[str] = None
    technologies: List[str] = []
    proof_links: List[Any] = []
    use_in_outreach: bool = True
    visibility: str = "private"
    status: str = "unconfirmed"

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    one_liner: Optional[str] = None
    problem: Optional[str] = None
    outcome: Optional[str] = None
    contribution: Optional[str] = None
    contribution_bullets: Optional[List[str]] = None
    architecture: Optional[str] = None
    technologies: Optional[List[str]] = None
    proof_links: Optional[List[Any]] = None
    use_in_outreach: Optional[bool] = None
    visibility: Optional[str] = None
    status: Optional[str] = None

class ProjectOut(ProjectIn):
    id: str
    user_id: str
    confirmed_at: Optional[Any] = None

    class Config:
        from_attributes = True

# ==================== EDUCATION ====================
class EducationIn(BaseModel):
    institution: str
    qualification: str
    field: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    grade: Optional[str] = None
    location: Optional[str] = None
    source: str = "resume_extracted"
    status: str = "unconfirmed"

class EducationUpdate(BaseModel):
    institution: Optional[str] = None
    qualification: Optional[str] = None
    field: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    grade: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None

class EducationOut(EducationIn):
    id: str
    user_id: str
    confirmed_at: Optional[Any] = None

    class Config:
        from_attributes = True

# ==================== EXPERIENCE ====================
class ExperienceIn(BaseModel):
    organisation: str
    title: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    location: Optional[str] = None
    employment_type: Optional[str] = None
    bullets: List[str] = []
    skills: List[str] = []
    source: str = "resume_extracted"
    status: str = "unconfirmed"

class ExperienceUpdate(BaseModel):
    organisation: Optional[str] = None
    title: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    location: Optional[str] = None
    employment_type: Optional[str] = None
    bullets: Optional[List[str]] = None
    skills: Optional[List[str]] = None
    status: Optional[str] = None

class ExperienceOut(ExperienceIn):
    id: str
    user_id: str
    confirmed_at: Optional[Any] = None

    class Config:
        from_attributes = True

# ==================== SKILL EVIDENCE ====================
class SkillEvidenceIn(BaseModel):
    skill: str
    evidence_type: str  # project, experience, certification, education
    evidence_id: str
    supporting_text: str
    source_excerpt: Optional[str] = None
    status: str = "unconfirmed"
    source: str = "resume_extracted"

class SkillEvidenceOut(SkillEvidenceIn):
    id: str
    user_id: str
    created_at: Optional[Any] = None

    class Config:
        from_attributes = True

# ==================== CAREER GOAL ====================
class CareerGoalIn(BaseModel):
    role_family: str
    industry: Optional[str] = None
    location: Optional[str] = None
    seniority: Optional[str] = None
    work_arrangement: Optional[str] = None
    priority: int = 1
    target_date: Optional[str] = None

class CareerGoalOut(CareerGoalIn):
    id: str
    user_id: str

    class Config:
        from_attributes = True

# ==================== CANDIDATE PROFILE ====================
class CandidateProfileUpdate(BaseModel):
    display_name: Optional[str] = None
    headline: Optional[str] = None
    summary: Optional[str] = None
    target_roles: Optional[List[str]] = None
    preferred_states: Optional[List[str]] = None
    timezone: Optional[str] = None
    communication_preferences: Optional[Dict[str, Any]] = None

class ProfileCompletenessOut(BaseModel):
    required_fields_score: float
    evidence_confirmed_score: float
    missing_required_fields: List[str] = []
    unconfirmed_evidence_count: int = 0
    confirmed_evidence_count: int = 0

class CandidateProfileOut(BaseModel):
    id: str
    user_id: str
    display_name: str
    headline: Optional[str] = None
    summary: Optional[str] = None
    target_roles: List[str] = []
    preferred_states: List[str] = []
    timezone: Optional[str] = "Australia/Sydney"
    communication_preferences: Dict[str, Any] = {}
    version: int
    completeness: Optional[ProfileCompletenessOut] = None
    education: List[EducationOut] = []
    experiences: List[ExperienceOut] = []
    projects: List[ProjectOut] = []
    skill_evidence: List[SkillEvidenceOut] = []
    career_goals: List[CareerGoalOut] = []

    class Config:
        from_attributes = True
