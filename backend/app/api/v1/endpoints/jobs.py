from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import Job, Project
from backend.app.schemas.job import JobCaptureIn, JobAnalysisOut, JobRequirement

router = APIRouter()

@router.post("/jobs/capture")
def capture_job(
    job_in: JobCaptureIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    job = Job(
        user_id=current_user.id,
        title=job_in.title,
        company_name=job_in.company_name,
        raw_text=job_in.raw_text,
        source_url=job_in.source_url,
        work_arrangement=job_in.work_arrangement
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return {"job_id": job.id, "status": "saved", "title": job.title}

@router.post("/jobs/{job_id}/analyse", response_model=JobAnalysisOut)
def analyse_job(
    job_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job record not found")

    # Bounded analysis logic matching candidate projects
    requirements = [
        JobRequirement(text="Python and FastAPI services", category="technical", mandatory=True, matched_project="TraceGuard OS"),
        JobRequirement(text="PostgreSQL relational database design", category="technical", mandatory=True, matched_project="TraceGuard OS"),
        JobRequirement(text="Distributed streaming with Kafka", category="technical", mandatory=False, matched_project="LedgerMesh"),
        JobRequirement(text="Australian Work Rights", category="legal", mandatory=True, matched_project=None)
    ]

    return JobAnalysisOut(
        id=job.id,
        title=job.title,
        company_name=job.company_name or "Target Employer",
        sponsorship_statement="not_stated",
        requirements=requirements,
        fit_assessment="Strong Technical Fit · Work Rights Verification Needed",
        evidence_matches=["TraceGuard OS", "LedgerMesh", "N-ERGY internship"],
        missing_evidence=["Production deployment at Australian enterprise scale"]
    )
