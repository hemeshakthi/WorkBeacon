"""
Ark Abroad Career Intelligence - Work Rights & Visa Intelligence API (Phase 5)
Handles deterministic work-rights profile management, VEVO verification logging,
student hours fortnight tracking, pathway exploration, and Fair Work internship evaluations.
"""

from typing import List, Dict, Any, Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import WorkRightsProfile, WorkShift, utc_now
from backend.app.schemas.work_rights import (
    WorkRightsProfileOut, WorkRightsProfileUpdate,
    WorkShiftIn, WorkShiftOut, FortnightCalculationOut,
    InternshipReviewIn, InternshipReviewOut,
    VisaQueryIn, VisaQueryOut
)
from backend.app.services.hours_tracker import calculate_fortnight_windows
from backend.app.services.internship_analyzer import analyze_internship_posting
from backend.app.services.pathway_explorer import get_pathway_summary, get_all_pathways, answer_visa_question

router = APIRouter()

@router.get("/work-rights/profile", response_model=WorkRightsProfileOut)
def get_work_rights(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves authenticated candidate's work rights profile."""
    wr = db.query(WorkRightsProfile).filter(WorkRightsProfile.user_id == current_user.id).first()
    if not wr:
        # Create default unverified profile
        wr = WorkRightsProfile(
            user_id=current_user.id,
            visa_subclass="500",
            visa_name="Student visa (subclass 500)",
            stream="Higher Education",
            primary_applicant=True,
            condition_codes=["8105", "8501", "8516"],
            current_location="onshore",
            course_status="in_session",
            verification_state="unverified",
            fortnight_hour_limit=48
        )
        db.add(wr)
        db.commit()
        db.refresh(wr)
    return wr

@router.patch("/work-rights/profile", response_model=WorkRightsProfileOut)
def update_work_rights(
    update_in: WorkRightsProfileUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Updates candidate work rights profile attributes."""
    wr = db.query(WorkRightsProfile).filter(WorkRightsProfile.user_id == current_user.id).first()
    if not wr:
        raise HTTPException(status_code=404, detail="Work rights profile not found")

    for field, val in update_in.model_dump(exclude_unset=True).items():
        setattr(wr, field, val)

    db.commit()
    db.refresh(wr)
    return wr

@router.post("/work-rights/profile/verify-vevo", response_model=WorkRightsProfileOut)
def record_vevo_verification(
    payload: Optional[Dict[str, Any]] = None,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Records that the candidate has completed their manual VEVO check.
    Does NOT store passport numbers or login credentials.
    """
    wr = db.query(WorkRightsProfile).filter(WorkRightsProfile.user_id == current_user.id).first()
    if not wr:
        wr = WorkRightsProfile(user_id=current_user.id)
        db.add(wr)
        db.commit()
        db.refresh(wr)

    wr.verification_state = "verified"
    if payload and "verification_date" in payload and payload["verification_date"]:
        from datetime import datetime
        v_date = payload["verification_date"]
        wr.verification_date = datetime.strptime(v_date, "%Y-%m-%d").date() if isinstance(v_date, str) else v_date
    else:
        wr.verification_date = date.today()

    if payload and "notes" in payload:
        wr.encrypted_notes = payload["notes"]

    wr.verified_at = utc_now()
    db.commit()
    db.refresh(wr)
    return wr

@router.get("/work-rights/shifts", response_model=List[WorkShiftOut])
def get_shifts(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lists all logged work shifts for multi-employer fortnight calculation."""
    return db.query(WorkShift).filter(WorkShift.user_id == current_user.id).order_by(WorkShift.shift_date.desc()).all()

@router.post("/work-rights/shifts", response_model=WorkShiftOut)
def record_shift(
    shift_in: WorkShiftIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Logs a work shift with employer label, break times, and net hours."""
    emp = shift_in.employer_label or shift_in.employer or "Unknown Employer"
    shift = WorkShift(
        user_id=current_user.id,
        employer_label=emp,
        shift_date=shift_in.shift_date,
        start_time=shift_in.start_time,
        end_time=shift_in.end_time,
        unpaid_break_minutes=shift_in.unpaid_break_minutes or 0,
        hours=shift_in.hours,
        timezone=shift_in.timezone or "Australia/Sydney"
    )
    db.add(shift)
    db.commit()
    db.refresh(shift)
    return shift

@router.delete("/work-rights/shifts/{shift_id}")
def delete_shift(
    shift_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deletes a shift record."""
    shift = db.query(WorkShift).filter(WorkShift.id == shift_id, WorkShift.user_id == current_user.id).first()
    if not shift:
        raise HTTPException(status_code=404, detail="Shift record not found")
    db.delete(shift)
    db.commit()
    return {"status": "deleted", "shift_id": shift_id}

@router.get("/work-rights/calculator", response_model=FortnightCalculationOut)
def get_hours_calculation(
    date_str: Optional[str] = Query(None, alias="date"),
    reference_date: Optional[str] = Query(None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Calculates 14-day fortnight windows starting Monday (including overlapping windows)
    for Condition 8105 planning. Aggregates all employers and respects course breaks.
    """
    wr = db.query(WorkRightsProfile).filter(WorkRightsProfile.user_id == current_user.id).first()
    shifts_query = db.query(WorkShift).filter(WorkShift.user_id == current_user.id).all()

    shift_dicts = [
        {
            "employer_label": s.employer_label,
            "shift_date": s.shift_date,
            "hours": s.hours,
            "unpaid_break_minutes": s.unpaid_break_minutes
        }
        for s in shifts_query
    ]

    target_date_str = reference_date or date_str
    from datetime import datetime, date as dt_date
    if target_date_str:
        try:
            t_date = datetime.strptime(target_date_str, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Expected YYYY-MM-DD.")
    else:
        t_date = dt_date.today()

    scheduled_breaks = wr.scheduled_breaks if wr and wr.scheduled_breaks else []
    hour_limit = wr.fortnight_hour_limit if wr else 48
    is_research = wr.is_research_degree if wr else False

    result = calculate_fortnight_windows(
        shifts=shift_dicts,
        target_date=t_date,
        scheduled_breaks=scheduled_breaks,
        hour_limit=hour_limit,
        is_research_degree=is_research
    )

    from backend.app.services.hours_tracker import is_date_in_scheduled_break
    in_break = is_date_in_scheduled_break(t_date, scheduled_breaks)

    act_win = result.get("active_window", {})
    alert = act_win.get("planning_alert", "normal")
    total_hours = act_win.get("total_recorded_hours", 0.0)
    in_session = act_win.get("in_session_hours", 0.0)

    if in_break or is_research:
        calc_status = "scheduled_break_unlimited"
        alert_msg = "Unlimited hours during official scheduled course break or research degree."
    elif in_session > hour_limit:
        calc_status = "limit_exceeded"
        alert_msg = f"Limit exceeded: {in_session}h exceeds {hour_limit}h limit."
    elif alert == "limit_reached_100":
        calc_status = "limit_exceeded"
        alert_msg = act_win.get("alert_description", "")
    elif alert == "planning_alert_90":
        calc_status = "critical_threshold"
        alert_msg = act_win.get("alert_description", "")
    elif alert == "planning_alert_75":
        calc_status = "planning_caution"
        alert_msg = act_win.get("alert_description", "")
    else:
        calc_status = "normal"
        alert_msg = act_win.get("alert_description", "")

    return FortnightCalculationOut(
        status=calc_status,
        condition_code="8105",
        hour_limit=hour_limit,
        total_hours_used=total_hours,
        employer_breakdown=act_win.get("by_employer", {}),
        is_scheduled_break=in_break,
        alert_message=alert_msg,
        active_window=act_win,
        overlapping_windows=result.get("overlapping_windows", {}),
        planning_disclaimer=result.get("planning_disclaimer", ""),
        disclaimer=result.get("planning_disclaimer", "")
    )

@router.post("/work-rights/internship/review", response_model=InternshipReviewOut)
def review_internship(
    review_in: InternshipReviewIn,
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """
    Evaluates internship advertisement against Fair Work Ombudsman principles.
    Distinguishes approved vocational placement criteria from potential employment.
    """
    raw = review_in.raw_text or review_in.ad_text or ""
    res = analyze_internship_posting(raw)
    return InternshipReviewOut(
        payment_status=res.get("payment_status", "unclear"),
        payment_detail=res.get("payment_detail", ""),
        stated_hours=res.get("stated_hours"),
        vocational_placement_criteria=res.get("vocational_placement_criteria", {}),
        award_references=res.get("award_references", []),
        missing_terms=res.get("missing_terms", []),
        guidance_summary=res.get("guidance_summary", ""),
        fair_work_guidance_url=res.get("fair_work_guidance_url", "https://www.fairwork.gov.au"),
        disclaimer=res.get("disclaimer", "")
    )

@router.get("/visa/pathways", response_model=List[Dict[str, Any]])
def list_visa_pathways(
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """Returns official information profiles for all supported visa subclasses."""
    return get_all_pathways()

@router.get("/visa/pathways/{subclass}")
def get_pathway(
    subclass: str,
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """Returns official criteria and advice boundary for a specific subclass."""
    p = get_pathway_summary(subclass)
    if not p:
        raise HTTPException(status_code=404, detail=f"Pathway profile for subclass {subclass} not found")
    return p

@router.post("/visa/query", response_model=VisaQueryOut)
def query_visa_rules(
    query_in: VisaQueryIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Deterministic visa Q&A citing official sources and asking a single blocker question
    when individual facts matter. Never outputs 'eligible/ineligible'.
    """
    wr = db.query(WorkRightsProfile).filter(WorkRightsProfile.user_id == current_user.id).first()
    user_context = {
        "subclass": wr.visa_subclass if wr else "500",
        "primary_applicant": wr.primary_applicant if wr else True,
        "verification_state": wr.verification_state if wr else "unverified"
    }

    q_text = query_in.question or query_in.query or query_in.condition_code or query_in.subclass or ""
    ans = answer_visa_question(q_text, user_context)

    return VisaQueryOut(
        status="success",
        target_subclass=ans["target_subclass"],
        target_condition=ans["target_condition"],
        direct_explanation=ans["direct_explanation"],
        blocker_question=ans["blocker_question"],
        official_source=ans["official_source"],
        cited_source=ans.get("cited_source"),
        disclaimer=ans["disclaimer"]
    )
