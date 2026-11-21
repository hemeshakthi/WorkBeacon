"""
Ark Abroad Career Intelligence - Profile, Evidence & Projects API
Manages canonical candidate profile, project portfolio, experience records,
skill-evidence links, and deterministic readiness/completeness metrics.
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import (
    CandidateProfile, Project, Education, Experience, SkillEvidence, CareerGoal, utc_now
)
from backend.app.schemas.profile import (
    CandidateProfileOut, CandidateProfileUpdate, ProfileCompletenessOut,
    ProjectIn, ProjectOut, ProjectUpdate,
    EducationIn, EducationOut, EducationUpdate,
    ExperienceIn, ExperienceOut, ExperienceUpdate,
    SkillEvidenceIn, SkillEvidenceOut,
    CareerGoalIn, CareerGoalOut
)

router = APIRouter()

def compute_profile_completeness(
    profile: CandidateProfile,
    edus: List[Education],
    exps: List[Experience],
    projs: List[Project],
    skills: List[SkillEvidence]
) -> ProfileCompletenessOut:
    """
    Separates required-field coverage from evidence-confirmation coverage.
    No misleading single score!
    """
    # 1. Required fields
    required_checks = {
        "display_name": bool(profile.display_name),
        "headline": bool(profile.headline),
        "summary": bool(profile.summary),
        "target_roles": bool(profile.target_roles and len(profile.target_roles) > 0),
        "preferred_states": bool(profile.preferred_states and len(profile.preferred_states) > 0)
    }
    missing = [k for k, v in required_checks.items() if not v]
    req_score = round(((len(required_checks) - len(missing)) / len(required_checks)) * 100.0, 1)

    # 2. Evidence confirmation coverage
    total_evidence_items = len(edus) + len(exps) + len(projs) + len(skills)
    confirmed_items = (
        sum(1 for e in edus if e.status in ("confirmed", "verified")) +
        sum(1 for x in exps if x.status in ("confirmed", "verified")) +
        sum(1 for p in projs if p.status in ("confirmed", "verified")) +
        sum(1 for s in skills if s.status in ("confirmed", "user_confirmed", "verified"))
    )
    unconfirmed_items = total_evidence_items - confirmed_items
    ev_score = round((confirmed_items / total_evidence_items * 100.0), 1) if total_evidence_items > 0 else 0.0

    return ProfileCompletenessOut(
        required_fields_score=req_score,
        evidence_confirmed_score=ev_score,
        missing_required_fields=missing,
        unconfirmed_evidence_count=unconfirmed_items,
        confirmed_evidence_count=confirmed_items
    )

@router.get("/me/profile", response_model=CandidateProfileOut)
def get_my_profile(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if not profile:
        # Create initial profile
        profile = CandidateProfile(
            user_id=current_user.id,
            display_name="Hemeshakthi K M",
            headline="Software Engineer | Distributed Systems & Backend | Full-Stack Applications",
            summary="Computer Science student specializing in distributed backend architectures, transaction integrity, and evidence-grounded AI retrieval systems.",
            target_roles=["Backend Engineer", "Distributed Systems Engineer", "Applied AI Engineer"],
            preferred_states=["NSW", "VIC", "QLD"],
            version=1
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)

    edus = db.query(Education).filter(Education.user_id == current_user.id).all()
    exps = db.query(Experience).filter(Experience.user_id == current_user.id).all()
    projs = db.query(Project).filter(Project.user_id == current_user.id).all()
    skills = db.query(SkillEvidence).filter(SkillEvidence.user_id == current_user.id).all()
    goals = db.query(CareerGoal).filter(CareerGoal.user_id == current_user.id).all()

    completeness = compute_profile_completeness(profile, edus, exps, projs, skills)

    return CandidateProfileOut(
        id=profile.id,
        user_id=profile.user_id,
        display_name=profile.display_name,
        headline=profile.headline,
        summary=profile.summary,
        target_roles=profile.target_roles or [],
        preferred_states=profile.preferred_states or [],
        timezone=profile.timezone or "Australia/Sydney",
        communication_preferences=profile.communication_preferences or {},
        version=profile.version,
        completeness=completeness,
        education=edus,
        experiences=exps,
        projects=projs,
        skill_evidence=skills,
        career_goals=goals
    )

@router.patch("/me/profile", response_model=CandidateProfileOut)
def update_my_profile(
    update_data: CandidateProfileUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    for field, val in update_data.model_dump(exclude_unset=True).items():
        setattr(profile, field, val)
    profile.version += 1
    db.commit()
    db.refresh(profile)
    return get_my_profile(current_user=current_user, db=db)

# ==================== PROJECTS ====================
@router.get("/projects", response_model=List[ProjectOut])
def list_projects(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.query(Project).filter(Project.user_id == current_user.id).all()

@router.post("/projects", response_model=ProjectOut)
def create_project(
    project_in: ProjectIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    project = Project(
        user_id=current_user.id,
        name=project_in.name,
        category=project_in.category,
        one_liner=project_in.one_liner,
        problem=project_in.problem,
        outcome=project_in.outcome,
        contribution=project_in.contribution,
        contribution_bullets=project_in.contribution_bullets,
        architecture=project_in.architecture,
        technologies=project_in.technologies,
        proof_links=project_in.proof_links,
        use_in_outreach=project_in.use_in_outreach,
        visibility=project_in.visibility,
        status=project_in.status
    )
    db.add(project)

    # Bump profile version
    prof = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if prof:
        prof.version += 1

    db.commit()
    db.refresh(project)
    return project

@router.patch("/projects/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: str,
    project_update: ProjectUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    for field, val in project_update.model_dump(exclude_unset=True).items():
        setattr(project, field, val)

    prof = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if prof:
        prof.version += 1

    db.commit()
    db.refresh(project)
    return project

@router.delete("/projects/{project_id}")
def delete_project(
    project_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    db.delete(project)
    prof = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if prof:
        prof.version += 1
    db.commit()
    return {"status": "deleted", "project_id": project_id}

# ==================== EXPERIENCES ====================
@router.get("/experiences", response_model=List[ExperienceOut])
def list_experiences(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.query(Experience).filter(Experience.user_id == current_user.id).all()

@router.post("/experiences", response_model=ExperienceOut)
def create_experience(
    exp_in: ExperienceIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    exp = Experience(
        user_id=current_user.id,
        organisation=exp_in.organisation,
        title=exp_in.title,
        location=exp_in.location,
        employment_type=exp_in.employment_type,
        bullets=exp_in.bullets,
        skills=exp_in.skills,
        source=exp_in.source,
        status=exp_in.status
    )
    db.add(exp)
    prof = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if prof:
        prof.version += 1
    db.commit()
    db.refresh(exp)
    return exp

@router.patch("/experiences/{exp_id}", response_model=ExperienceOut)
def update_experience(
    exp_id: str,
    update_data: ExperienceUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    exp = db.query(Experience).filter(
        Experience.id == exp_id,
        Experience.user_id == current_user.id
    ).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experience not found")

    for field, val in update_data.model_dump(exclude_unset=True).items():
        setattr(exp, field, val)

    prof = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if prof:
        prof.version += 1

    db.commit()
    db.refresh(exp)
    return exp

@router.delete("/experiences/{exp_id}")
def delete_experience(
    exp_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    exp = db.query(Experience).filter(
        Experience.id == exp_id,
        Experience.user_id == current_user.id
    ).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experience not found")

    db.delete(exp)
    prof = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if prof:
        prof.version += 1
    db.commit()
    return {"status": "deleted", "experience_id": exp_id}

# ==================== EDUCATION ====================
@router.get("/education", response_model=List[EducationOut])
def list_education(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.query(Education).filter(Education.user_id == current_user.id).all()

@router.post("/education", response_model=EducationOut)
def create_education(
    edu_in: EducationIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    edu = Education(
        user_id=current_user.id,
        institution=edu_in.institution,
        qualification=edu_in.qualification,
        field=edu_in.field,
        grade=edu_in.grade,
        location=edu_in.location,
        source=edu_in.source,
        status=edu_in.status
    )
    db.add(edu)
    prof = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if prof:
        prof.version += 1
    db.commit()
    db.refresh(edu)
    return edu

# ==================== SKILL EVIDENCE MAPPING ====================
@router.get("/skills/evidence", response_model=List[SkillEvidenceOut])
def list_skill_evidence(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.query(SkillEvidence).filter(SkillEvidence.user_id == current_user.id).all()

@router.post("/skills/evidence", response_model=SkillEvidenceOut)
def link_skill_evidence(
    ev_in: SkillEvidenceIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ev = SkillEvidence(
        user_id=current_user.id,
        skill=ev_in.skill,
        evidence_type=ev_in.evidence_type,
        evidence_id=ev_in.evidence_id,
        supporting_text=ev_in.supporting_text,
        source_excerpt=ev_in.source_excerpt,
        status=ev_in.status,
        source=ev_in.source
    )
    db.add(ev)
    prof = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if prof:
        prof.version += 1
    db.commit()
    db.refresh(ev)
    return ev

@router.delete("/skills/evidence/{evidence_id}")
def delete_skill_evidence(
    evidence_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ev = db.query(SkillEvidence).filter(
        SkillEvidence.id == evidence_id,
        SkillEvidence.user_id == current_user.id
    ).first()
    if not ev:
        raise HTTPException(status_code=404, detail="Skill evidence mapping not found")

    db.delete(ev)
    db.commit()
    return {"status": "deleted", "evidence_id": evidence_id}

# ==================== CAREER GOALS ====================
@router.get("/goals", response_model=List[CareerGoalOut])
def list_goals(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.query(CareerGoal).filter(CareerGoal.user_id == current_user.id).all()

@router.post("/goals", response_model=CareerGoalOut)
def create_goal(
    goal_in: CareerGoalIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    goal = CareerGoal(
        user_id=current_user.id,
        role_family=goal_in.role_family,
        industry=goal_in.industry,
        location=goal_in.location,
        seniority=goal_in.seniority,
        work_arrangement=goal_in.work_arrangement,
        priority=goal_in.priority
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal

# ==================== EXPORT PROFILE ====================
@router.get("/me/export")
def export_candidate_profile(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return get_my_profile(current_user=current_user, db=db)
