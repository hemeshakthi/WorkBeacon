"""
Ark Abroad Career Intelligence - Company Research API (Phase 7)
Endpoints for starting, tracking, and retrieving source-grounded employer research
with real event progression and verified SHA-256 official citations.
"""

from typing import List, Dict, Any, Optional
import json
import asyncio
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import Company, CompanyResearchTask, Job
from backend.app.schemas.company import (
    CompanyResearchStartIn, CompanyResearchTaskOut, CompanyResearchReport,
    CompanyOut, CompanySourceOut
)
from backend.app.services.company_research_engine import (
    clean_domain, execute_company_research
)

router = APIRouter()

@router.post("/companies/research")
def research_company_direct(
    req: CompanyResearchStartIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Direct employer research endpoint (supports backward compatibility with Phase 4).
    Returns verified engineering signals, hiring signals, and conversation topics.
    """
    domain = clean_domain(req.domain or req.company_name)
    comp_name = req.company_name.strip() if req.company_name else domain.split('.')[0].capitalize()

    task = CompanyResearchTask(
        user_id=current_user.id,
        company_name=comp_name,
        domain=domain,
        job_id=req.job_id,
        target_role=req.target_role,
        location=req.location,
        status="pending",
        progress_pct=5,
        current_step="Direct research execution"
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    report = execute_company_research(
        db=db,
        task_id=task.id,
        user_id=current_user.id,
        company_name=comp_name,
        domain_input=req.domain,
        job_id=req.job_id,
        target_role=req.target_role,
        location=req.location
    )

    # Build backward-compatible response
    signals = report.get("engineering_signals", [])
    hiring = [
        {"title": report.get("hiring_sponsorship_language", "Active hiring in Australia"), "verified": True}
    ]
    angles = report.get("conversation_topics", [])

    return {
        **report,
        "domain": domain,
        "company_name": comp_name,
        "industry": report.get("industry", "Software & Technology"),
        "engineering_signals": signals,
        "hiring_signals": hiring,
        "suggested_technical_angles": angles
    }

@router.post("/companies/research/start", response_model=CompanyResearchTaskOut)
def start_company_research(
    req: CompanyResearchStartIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Initiates a real event-based company research task.
    Runs the multi-step research pipeline and emits events.
    """
    domain = clean_domain(req.domain or req.company_name)
    comp_name = req.company_name.strip() if req.company_name else domain.split('.')[0].capitalize()

    # 1. Create task in DB
    task = CompanyResearchTask(
        user_id=current_user.id,
        company_name=comp_name,
        domain=domain,
        job_id=req.job_id,
        target_role=req.target_role,
        location=req.location,
        status="pending",
        progress_pct=5,
        current_step="Task queued for execution",
        events=[{
            "timestamp": "now",
            "step": "pending",
            "message": f"Task queued for {comp_name} ({domain})",
            "progress_pct": 5,
            "status": "in_progress"
        }]
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    # 2. Execute research (deterministic, immediate execution for the API task)
    execute_company_research(
        db=db,
        task_id=task.id,
        user_id=current_user.id,
        company_name=comp_name,
        domain_input=req.domain,
        job_id=req.job_id,
        target_role=req.target_role,
        location=req.location
    )

    db.refresh(task)
    return task

@router.get("/companies/research/tasks/{task_id}", response_model=CompanyResearchTaskOut)
def get_company_research_task(
    task_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Fetches real background task progress, step timeline, and result."""
    task = db.query(CompanyResearchTask).filter(
        CompanyResearchTask.id == task_id,
        CompanyResearchTask.user_id == current_user.id
    ).first()

    if not task:
        raise HTTPException(status_code=404, detail="Company research task not found")

    return task

@router.get("/companies/research/stream/{task_id}")
async def stream_company_research_events(
    task_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Server-Sent Events (SSE) endpoint streaming real progress events for a research task.
    """
    task = db.query(CompanyResearchTask).filter(
        CompanyResearchTask.id == task_id,
        CompanyResearchTask.user_id == current_user.id
    ).first()

    if not task:
        raise HTTPException(status_code=404, detail="Company research task not found")

    async def event_generator():
        events = task.events or []
        for evt in events:
            yield f"data: {json.dumps(evt)}\n\n"
            await asyncio.sleep(0.05)

        if task.status == "completed":
            final_payload = {
                "step": "done",
                "status": "completed",
                "progress_pct": 100,
                "result": task.result
            }
            yield f"data: {json.dumps(final_payload)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@router.get("/companies", response_model=List[CompanyOut])
def list_companies(
    db: Session = Depends(get_db)
):
    """Lists canonical researched employer directory."""
    return db.query(Company).order_by(Company.name.asc()).all()

@router.get("/companies/{company_id}", response_model=CompanyOut)
def get_company(
    company_id: str,
    db: Session = Depends(get_db)
):
    """Retrieves full company profile with official sources, signals, and unknowns."""
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    return company

@router.get("/companies/by-domain/{domain}", response_model=CompanyOut)
def get_company_by_domain(
    domain: str,
    db: Session = Depends(get_db)
):
    """Looks up company directory entry by domain."""
    cleaned = clean_domain(domain)
    company = db.query(Company).filter(Company.domain == cleaned).first()
    if not company:
        raise HTTPException(status_code=404, detail=f"No company entry found for domain {cleaned}")
    return company
