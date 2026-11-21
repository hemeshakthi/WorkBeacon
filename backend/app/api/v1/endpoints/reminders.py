from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import Reminder
from backend.app.schemas.action import ReminderIn, ReminderOut

router = APIRouter()

@router.get("/reminders", response_model=List[ReminderOut])
def list_reminders(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.query(Reminder).filter(Reminder.user_id == current_user.id).order_by(Reminder.due_date.asc()).all()

@router.post("/reminders", response_model=ReminderOut)
def create_reminder(
    reminder_in: ReminderIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    rem = Reminder(
        user_id=current_user.id,
        title=reminder_in.title,
        description=reminder_in.description,
        due_date=reminder_in.due_date,
        related_entity_type=reminder_in.related_entity_type,
        related_entity_id=reminder_in.related_entity_id,
        is_completed=False
    )
    db.add(rem)
    db.commit()
    db.refresh(rem)
    return rem
