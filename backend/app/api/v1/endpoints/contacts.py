"""
Ark Abroad Career Intelligence - Contacts & Outreach CRM API (Phase 4)
Handles manual recipient form capture, company directory linkage,
and relationship stage progression.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import Contact, Company
from backend.app.schemas.contact import ContactIn, ContactOut, ContactStageUpdate
from backend.app.api.v1.endpoints.jobs import get_or_create_company

router = APIRouter()

@router.get("/contacts", response_model=List[ContactOut])
def list_contacts(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.query(Contact).filter(Contact.user_id == current_user.id).order_by(Contact.created_at.desc()).all()

@router.get("/contacts/{contact_id}", response_model=ContactOut)
def get_contact(
    contact_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    contact = db.query(Contact).filter(Contact.id == contact_id, Contact.user_id == current_user.id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    return contact

@router.post("/contacts", response_model=ContactOut)
def create_contact(
    contact_in: ContactIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Link or provision company
    company = None
    if contact_in.company or contact_in.source_url:
        company = get_or_create_company(db, contact_in.company, contact_in.source_url)

    contact = Contact(
        user_id=current_user.id,
        company_id=company.id if company else contact_in.company_id,
        name=contact_in.name,
        role=contact_in.role,
        company=company.name if company else contact_in.company,
        location=contact_in.location,
        context_excerpt=contact_in.context_excerpt,
        public_work_url=contact_in.public_work_url,
        why_contacting=contact_in.why_contacting,
        profile_url=contact_in.profile_url,
        source_url=contact_in.source_url,
        notes=contact_in.notes,
        provenance=contact_in.provenance or "user_supplied",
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

@router.delete("/contacts/{contact_id}")
def delete_contact(
    contact_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    contact = db.query(Contact).filter(Contact.id == contact_id, Contact.user_id == current_user.id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    db.delete(contact)
    db.commit()
    return {"status": "deleted", "contact_id": contact_id}
