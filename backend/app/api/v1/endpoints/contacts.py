from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import Contact
from backend.app.schemas.contact import ContactIn, ContactOut, ContactStageUpdate

router = APIRouter()

@router.get("/contacts", response_model=List[ContactOut])
def list_contacts(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.query(Contact).filter(Contact.user_id == current_user.id).order_by(Contact.created_at.desc()).all()

@router.post("/contacts", response_model=ContactOut)
def create_contact(
    contact_in: ContactIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    contact = Contact(
        user_id=current_user.id,
        name=contact_in.name,
        role=contact_in.role,
        company=contact_in.company,
        profile_url=contact_in.profile_url,
        notes=contact_in.notes,
        stage=contact_in.stage or "Researched"
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact

@router.patch("/contacts/{contact_id}/stage", response_model=ContactOut)
def update_contact_stage(
    contact_id: str,
    stage_in: ContactStageUpdate,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    contact = db.query(Contact).filter(Contact.id == contact_id, Contact.user_id == current_user.id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    contact.stage = stage_in.stage
    db.commit()
    db.refresh(contact)
    return contact
