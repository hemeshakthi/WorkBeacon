from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import WorkRightsProfile, WorkShift
from backend.app.schemas.work_rights import WorkRightsProfileOut, WorkRightsProfileUpdate, WorkShiftIn, WorkShiftOut

router = APIRouter()

class VisaQueryIn(BaseModel):
    subclass: str
    condition_code: str = "8105"

@router.get("/work-rights/profile", response_model=WorkRightsProfileOut)
def get_work_rights(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    wr = db.query(WorkRightsProfile).filter(WorkRightsProfile.user_id == current_user.id).first()
    if not wr:
        raise HTTPException(status_code=404, detail="Work rights profile not found")
    return wr

@router.patch("/work-rights/profile", response_model=WorkRightsProfileOut)
def update_work_rights(
    update_in: WorkRightsProfileUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    wr = db.query(WorkRightsProfile).filter(WorkRightsProfile.user_id == current_user.id).first()
    if not wr:
        raise HTTPException(status_code=404, detail="Work rights profile not found")

    for field, val in update_in.model_dump(exclude_unset=True).items():
        setattr(wr, field, val)
    db.commit()
    db.refresh(wr)
    return wr

@router.get("/work-rights/shifts", response_model=List[WorkShiftOut])
def get_shifts(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.query(WorkShift).filter(WorkShift.user_id == current_user.id).all()

@router.post("/work-rights/shifts", response_model=WorkShiftOut)
def record_shift(
    shift_in: WorkShiftIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    shift = WorkShift(
        user_id=current_user.id,
        employer_label=shift_in.employer_label,
        shift_date=shift_in.shift_date,
        hours=shift_in.hours
    )
    db.add(shift)
    db.commit()
    db.refresh(shift)
    return shift

@router.post("/visa/query")
def query_visa_rules(
    query_in: VisaQueryIn,
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    if query_in.condition_code == "8105":
        return {
            "subclass": "500",
            "condition_code": "8105",
            "title": "Condition 8105 - Student Visa Work Limitation",
            "rule_summary": "48 hours per fortnight while your course of study is in session. A fortnight is defined as 14 days starting on Monday.",
            "official_source": "Department of Home Affairs (https://immi.homeaffairs.gov.au/visas/already-have-a-visa/check-visa-details-and-conditions/see-your-visa-conditions?cno=8105)",
            "effective_as_of": "October 2026",
            "legal_caveat": "Informational workflow planning only. Verify your individual grant conditions via VEVO."
        }
    return {
        "subclass": query_in.subclass,
        "condition_code": query_in.condition_code,
        "title": f"Subclass {query_in.subclass} Condition {query_in.condition_code}",
        "rule_summary": "Consult Home Affairs VEVO for verified individual grant conditions.",
        "official_source": "Department of Home Affairs",
        "legal_caveat": "Informational only."
    }
