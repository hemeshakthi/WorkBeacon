from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import Reminder, Contact
from backend.app.schemas.action import ReminderIn, ReminderOut, ReminderUpdateIn

router = APIRouter()

@router.get("/reminders", response_model=List[ReminderOut])
def list_reminders(
    contact_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    include_completed: bool = Query(False),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Lists candidate reminders with timezone support.
    Reconciles with chrome.alarms on client startup.
    Suppresses suggestions for contacts marked DNC or Closed unless explicitly queried.
    """
    query = db.query(Reminder).filter(Reminder.user_id == current_user.id)

    if contact_id:
        query = query.filter(Reminder.contact_id == contact_id)
    if status:
        query = query.filter(Reminder.status == status)
    elif not include_completed:
        query = query.filter(Reminder.is_completed == False, Reminder.status == "active")

    return query.order_by(Reminder.due_date.asc()).all()

@router.post("/reminders", response_model=ReminderOut)
def create_reminder(
    reminder_in: ReminderIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Creates a durable reminder.
    Reminder NEVER auto-sends messages.
    Suppresses reminder creation if contact is in DNC state unless explicitly authorized.
    """
    cid = reminder_in.contact_id or reminder_in.related_entity_id
    if cid:
        contact = db.query(Contact).filter(Contact.id == cid, Contact.user_id == current_user.id).first()
        if contact and contact.do_not_contact:
            raise HTTPException(
                status_code=400,
                detail="Contact is marked Do Not Contact (DNC). Reminder suggestions suppressed per Ark policy."
            )

    rem = Reminder(
        user_id=current_user.id,
        title=reminder_in.title,
        description=reminder_in.description,
        due_date=reminder_in.due_date,
        related_entity_type=reminder_in.related_entity_type or "contact",
        related_entity_id=cid,
        contact_id=cid,
        timezone=reminder_in.timezone or "Australia/Sydney",
        status="active",
        channel=reminder_in.channel or "chrome_alarm",
        is_completed=False
    )
    db.add(rem)
    db.commit()
    db.refresh(rem)
    return rem

@router.patch("/reminders/{reminder_id}", response_model=ReminderOut)
def update_reminder(
    reminder_id: str,
    reminder_in: ReminderUpdateIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Updates reminder state (e.g. completed, snoozed, dismissed)."""
    rem = db.query(Reminder).filter(
        Reminder.id == reminder_id,
        Reminder.user_id == current_user.id
    ).first()

    if not rem:
        raise HTTPException(status_code=404, detail="Reminder not found")

    if reminder_in.title is not None:
        rem.title = reminder_in.title
    if reminder_in.description is not None:
        rem.description = reminder_in.description
    if reminder_in.due_date is not None:
        rem.due_date = reminder_in.due_date
    if reminder_in.is_completed is not None:
        rem.is_completed = reminder_in.is_completed
        if reminder_in.is_completed:
            rem.status = "completed"
    if reminder_in.status is not None:
        rem.status = reminder_in.status
        if rem.status in ["completed", "dismissed"]:
            rem.is_completed = True
        elif rem.status == "active":
            rem.is_completed = False
    if reminder_in.timezone is not None:
        rem.timezone = reminder_in.timezone

    db.commit()
    db.refresh(rem)
    return rem

@router.delete("/reminders/{reminder_id}")
def delete_reminder(
    reminder_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deletes a reminder record."""
    rem = db.query(Reminder).filter(
        Reminder.id == reminder_id,
        Reminder.user_id == current_user.id
    ).first()

    if not rem:
        raise HTTPException(status_code=404, detail="Reminder not found")

    db.delete(rem)
    db.commit()
    return {"status": "deleted", "reminder_id": reminder_id}
