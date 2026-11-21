from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import CandidateProfile, Project
from backend.app.schemas.profile import CandidateProfileOut, CandidateProfileUpdate, ProjectIn, ProjectOut

router = APIRouter()

@router.get("/me/profile", response_model=CandidateProfileOut)
def get_my_profile(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile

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
    return profile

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
        contribution=project_in.contribution,
        architecture=project_in.architecture,
        technologies=project_in.technologies,
        proof_links=project_in.proof_links,
        use_in_outreach=project_in.use_in_outreach
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project
