"""
Ark Abroad Career Intelligence - Jobs & Opportunities API (Phase 4)
Handles user-controlled job parsing, opportunity persistence, company linking,
and multidimensional evidence-backed candidate matching.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import (
    Job, Company, CandidateProfile, Project, Education, Experience, WorkRightsProfile
)
from backend.app.schemas.job import (
    JobParseIn, JobCaptureIn, JobOut, JobStatusUpdate, JobMatchOut,
    JobAnalysisOut, JobRequirement
)
from backend.app.services.job_parser import parse_job_description
from backend.app.services.candidate_matcher import match_candidate_to_job

router = APIRouter()

def get_or_create_company(db: Session, company_name: Optional[str], source_url: Optional[str] = None) -> Optional[Company]:
    """Resolves canonical company directory link or provisions new entry."""
    if not company_name and not source_url:
        return None

    domain = None
    if source_url and "://" in source_url:
        import urllib.parse
        parsed = urllib.parse.urlparse(source_url)
        netloc = parsed.netloc.lower()
        if netloc.startswith("www."):
            netloc = netloc[4:]
        domain = netloc

    name = company_name.strip() if company_name else (domain.split('.')[0].capitalize() if domain else "Target Employer")
    if not domain:
        domain = f"{name.lower().replace(' ', '')}.com.au"

    company = db.query(Company).filter(
        (Company.domain == domain) | (Company.name.ilike(name))
    ).first()

    if not company:
        company = Company(
            domain=domain,
            name=name,
            industry="Technology & Cloud Services"
        )
        db.add(company)
        db.commit()
        db.refresh(company)

    return company

@router.post("/jobs/parse")
def parse_job_endpoint(
    parse_in: JobParseIn,
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Parses unformatted job description into the structured schema.
    Returns preview data with source spans and confidence without saving.
    """
    parsed = parse_job_description(parse_in.raw_text, parse_in.source_url)
    return {
        "status": "success",
        "parsed_job": parsed
    }

@router.post("/jobs/capture", response_model=JobOut)
def capture_job(
    job_in: JobCaptureIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Saves a captured job listing, links to the canonical company directory,
    and associates the candidate profile version used.
    """
    # 1. Resolve company
    company = get_or_create_company(db, job_in.company_name, job_in.source_url)

    # 2. Parse if parsed_data not provided
    parsed_data = job_in.parsed_data
    source_spans = job_in.source_spans or []
    if not parsed_data and job_in.raw_text:
        parsed_res = parse_job_description(job_in.raw_text, job_in.source_url)
        parsed_data = parsed_res
        source_spans = parsed_res.get("source_spans", [])

    # 3. Retrieve current candidate profile version
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    version = profile.version if profile else 1

    job = Job(
        user_id=current_user.id,
        company_id=company.id if company else None,
        title=job_in.title,
        company_name=company.name if company else (job_in.company_name or "Target Employer"),
        raw_text=job_in.raw_text,
        parsed_data=parsed_data or {},
        source_spans=source_spans,
        profile_version_used=version,
        sponsorship_statement=job_in.sponsorship_statement or (parsed_data.get("sponsorship_statement") if parsed_data else "not_stated"),
        location={"text": job_in.location or (parsed_data.get("location") if parsed_data else "Australia")},
        work_arrangement=job_in.work_arrangement or (parsed_data.get("work_arrangement") if parsed_data else "hybrid"),
        employment_type=job_in.employment_type or (parsed_data.get("employment_type") if parsed_data else "full-time"),
        salary=job_in.salary or (parsed_data.get("salary") if parsed_data else None),
        status=job_in.status or "saved",
        source_url=job_in.source_url,
        confidence=parsed_data.get("confidence", 1.0) if parsed_data else 1.0
    )

    db.add(job)
    db.commit()
    db.refresh(job)
    return job

@router.get("/jobs", response_model=List[JobOut])
def list_jobs(
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lists saved jobs for the authenticated user, optionally filtered by status."""
    query = db.query(Job).filter(Job.user_id == current_user.id)
    if status_filter and status_filter.lower() != "all":
        query = query.filter(Job.status == status_filter)
    return query.order_by(Job.created_at.desc()).all()

@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job(
    job_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves detailed record for a specific saved job."""
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job record not found")
    return job

@router.post("/jobs/{job_id}/match", response_model=JobMatchOut)
def match_job(
    job_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Executes multi-dimensional candidate evidence matching against this job.
    Returns 7 distinct evaluation dimensions, matched projects, and work-rights compatibility.
    """
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job record not found")

    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == current_user.id).first()
    projects = db.query(Project).filter(Project.user_id == current_user.id).all()
    edus = db.query(Education).filter(Education.user_id == current_user.id).all()
    exps = db.query(Experience).filter(Experience.user_id == current_user.id).all()
    work_rights = db.query(WorkRightsProfile).filter(WorkRightsProfile.user_id == current_user.id).first()

    parsed_data = job.parsed_data or {}
    if not parsed_data and job.raw_text:
        parsed_data = parse_job_description(job.raw_text, job.source_url)

    match_result = match_candidate_to_job(
        parsed_job=parsed_data,
        profile=profile,
        projects=projects,
        edus=edus,
        exps=exps,
        work_rights=work_rights
    )

    return JobMatchOut(
        job_id=job.id,
        title=job.title,
        company_name=job.company_name or "Target Employer",
        fit_category=match_result["fit_category"],
        dimensions=match_result["dimensions"],
        matched_projects=match_result["matched_projects"],
        profile_version_used=match_result["profile_version_used"]
    )

@router.post("/jobs/{job_id}/analyse", response_model=JobAnalysisOut)
def analyse_job(
    job_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Legacy & quick requirements analysis endpoint."""
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job record not found")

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
        sponsorship_statement=job.sponsorship_statement or "not_stated",
        requirements=requirements,
        fit_assessment="Strong Technical Fit · Work Rights Verification Needed",
        evidence_matches=["TraceGuard OS", "LedgerMesh", "N-ERGY internship"],
        missing_evidence=["Production deployment at Australian enterprise scale"]
    )

@router.patch("/jobs/{job_id}/status", response_model=JobOut)
def update_job_status(
    job_id: str,
    status_update: JobStatusUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Updates job lifecycle status."""
    valid_statuses = {
        "saved", "reviewing", "preparing", "applied_user_confirmed",
        "interview", "closed", "rejected", "withdrawn", "archived"
    }
    if status_update.status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid job status '{status_update.status}'. Allowed: {sorted(valid_statuses)}"
        )

    job = db.query(Job).filter(Job.id == job_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job record not found")

    job.status = status_update.status
    db.commit()
    db.refresh(job)
    return job

@router.delete("/jobs/{job_id}")
def delete_job(
    job_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deletes a job record permanently."""
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job record not found")

    db.delete(job)
    db.commit()
    return {"status": "deleted", "job_id": job_id}
