"""
Ark Abroad Career Intelligence - Contacts & Outreach CRM API (Phase 7)
Handles manual contact capture, public contact research, multidimensional 'Why this contact?'
rationales, candidate project evidence linking, and strict tenant privacy.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import Contact, Company, Job, Project, Reminder, OutreachRecord
from backend.app.schemas.contact import (
    ContactIn, ContactUpdateIn, ContactOut, ContactStageUpdate,
    ContactNoteIn, ContactLinkJobIn, ContactLinkProjectIn,
    ContactMergeIn, WarmIntroIn, WhyThisContactOut, ContactResearchOut,
    ContactCheckDuplicateIn, ContactCheckDuplicateOut
)
from backend.app.api.v1.endpoints.jobs import get_or_create_company
from backend.app.services.contact_research_engine import (
    evaluate_why_this_contact, execute_contact_research
)

router = APIRouter()

@router.get("/contacts", response_model=List[ContactOut])
def list_contacts(
    search: Optional[str] = Query(None),
    stage: Optional[str] = Query(None),
    company: Optional[str] = Query(None),
    include_archived: bool = Query(False),
    include_dnc: bool = Query(True),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Lists contacts belonging to the authenticated candidate with search and filtering.
    Enforces strict multi-tenant isolation.
    """
    query = db.query(Contact).filter(Contact.user_id == current_user.id)

    if not include_archived:
        query = query.filter(Contact.is_archived == False)
    if not include_dnc:
        query = query.filter(Contact.do_not_contact == False)
    if stage and stage.lower() != "all":
        query = query.filter(Contact.stage.ilike(stage))
    if company:
        query = query.filter(Contact.company.ilike(f"%{company}%"))
    if search:
        s = f"%{search}%"
        query = query.filter(
            (Contact.name.ilike(s)) |
            (Contact.role.ilike(s)) |
            (Contact.company.ilike(s)) |
            (Contact.notes.ilike(s))
        )

    return query.order_by(Contact.created_at.desc()).all()

@router.get("/contacts/{contact_id}", response_model=ContactOut)
def get_contact(
    contact_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Fetches a specific contact record for authenticated candidate."""
    contact = db.query(Contact).filter(
        Contact.id == contact_id,
        Contact.user_id == current_user.id
    ).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    return contact

@router.post("/contacts", response_model=ContactOut)
def create_contact(
    contact_in: ContactIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Captures a contact record from manual form entry or tab URL.
    Does NOT scrape LinkedIn profile content. Provenance is tracked.
    """
    # Link or provision company in directory
    company = None
    if contact_in.company or contact_in.source_url:
        company = get_or_create_company(db, contact_in.company, contact_in.source_url)

    now_iso = datetime.now(timezone.utc).isoformat()
    initial_notes = []
    if contact_in.notes:
        initial_notes.append({
            "id": f"note_{int(datetime.now(timezone.utc).timestamp())}",
            "text": contact_in.notes,
            "created_at": now_iso
        })

    contact = Contact(
        user_id=current_user.id,
        company_id=company.id if company else contact_in.company_id,
        name=contact_in.name.strip(),
        role=contact_in.role.strip() if contact_in.role else None,
        company=company.name if company else contact_in.company,
        location=contact_in.location,
        context_excerpt=contact_in.context_excerpt,
        public_work_url=contact_in.public_work_url,
        why_contacting=contact_in.why_contacting,
        profile_url=contact_in.profile_url,
        source_url=contact_in.source_url,
        user_relationship=contact_in.user_relationship or "none_direct",
        notes=contact_in.notes,
        notes_history=initial_notes,
        provenance=contact_in.provenance or "user_supplied",
        stage=contact_in.stage or "Researched",
        linked_job_id=contact_in.linked_job_id,
        candidate_project_id=contact_in.candidate_project_id,
        do_not_contact=False,
        is_archived=False
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)

    # Automatically compute initial Why This Contact? evaluation
    evaluate_why_this_contact(db, contact.id, current_user.id)
    db.refresh(contact)

    return contact

@router.patch("/contacts/{contact_id}", response_model=ContactOut)
def update_contact(
    contact_id: str,
    update_in: ContactUpdateIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Updates contact fields."""
    contact = db.query(Contact).filter(
        Contact.id == contact_id,
        Contact.user_id == current_user.id
    ).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    for field, value in update_in.dict(exclude_unset=True).items():
        setattr(contact, field, value)

    contact.updated_at = datetime.now(timezone.utc)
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
    """Advances relationship stage in outreach pipeline."""
    contact = db.query(Contact).filter(
        Contact.id == contact_id,
        Contact.user_id == current_user.id
    ).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    contact.stage = stage_in.stage
    if stage_in.stage.lower() in ["contacted", "outreach sent"]:
        contact.last_contacted_at = datetime.now(timezone.utc)
    elif stage_in.stage.lower() == "replied":
        contact.replied_at = datetime.now(timezone.utc)

    contact.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(contact)
    return contact

@router.post("/contacts/{contact_id}/research", response_model=ContactResearchOut)
def research_contact_endpoint(
    contact_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Runs public contact research from permitted public pages.
    Enforces strict privacy boundaries (zero inference of private or protected attributes).
    """
    res = execute_contact_research(db, contact_id, current_user.id)
    if not res:
        raise HTTPException(status_code=404, detail="Contact not found")
    return res

@router.get("/contacts/{contact_id}/why", response_model=WhyThisContactOut)
def get_why_this_contact(
    contact_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Evaluates contact across 6 transparent dimensions.
    Returns explicit 'No verified reason yet' when evidence is absent (no opaque score).
    """
    res = evaluate_why_this_contact(db, contact_id, current_user.id)
    if not res:
        raise HTTPException(status_code=404, detail="Contact not found")
    return res

@router.post("/contacts/{contact_id}/link-job", response_model=ContactOut)
def link_contact_to_job(
    contact_id: str,
    payload: ContactLinkJobIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Links contact to a saved job."""
    contact = db.query(Contact).filter(Contact.id == contact_id, Contact.user_id == current_user.id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    job = db.query(Job).filter(Job.id == payload.job_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    contact.linked_job_id = job.id
    if not contact.company:
        contact.company = job.company_name
    db.commit()

    evaluate_why_this_contact(db, contact.id, current_user.id)
    db.refresh(contact)
    return contact

@router.post("/contacts/{contact_id}/link-project", response_model=ContactOut)
def link_contact_to_project(
    contact_id: str,
    payload: ContactLinkProjectIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Links contact to candidate project evidence."""
    contact = db.query(Contact).filter(Contact.id == contact_id, Contact.user_id == current_user.id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    proj = db.query(Project).filter(Project.id == payload.project_id, Project.user_id == current_user.id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project evidence not found")

    contact.candidate_project_id = proj.id
    db.commit()

    evaluate_why_this_contact(db, contact.id, current_user.id)
    db.refresh(contact)
    return contact

@router.post("/contacts/{contact_id}/notes", response_model=ContactOut)
def add_contact_note(
    contact_id: str,
    note_in: ContactNoteIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Appends a timestamped note to contact history."""
    contact = db.query(Contact).filter(Contact.id == contact_id, Contact.user_id == current_user.id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    history = list(contact.notes_history or [])
    now_iso = datetime.now(timezone.utc).isoformat()
    history.append({
        "id": f"note_{int(datetime.now(timezone.utc).timestamp())}",
        "text": note_in.note,
        "created_at": now_iso
    })
    contact.notes_history = history
    contact.notes = f"{contact.notes}\n[{now_iso[:10]}] {note_in.note}" if contact.notes else note_in.note
    db.commit()
    db.refresh(contact)
    return contact

@router.post("/contacts/{contact_id}/mark-replied", response_model=ContactOut)
def mark_contact_replied(
    contact_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Marks contact as replied and records timestamp."""
    contact = db.query(Contact).filter(Contact.id == contact_id, Contact.user_id == current_user.id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    contact.stage = "Replied"
    contact.replied_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(contact)
    return contact

@router.post("/contacts/{contact_id}/toggle-dnc", response_model=ContactOut)
def toggle_do_not_contact(
    contact_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Toggles Do Not Contact (DNC) status. DNC suppresses future outreach suggestions."""
    contact = db.query(Contact).filter(Contact.id == contact_id, Contact.user_id == current_user.id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    contact.do_not_contact = not contact.do_not_contact
    db.commit()
    db.refresh(contact)
    return contact

@router.post("/contacts/{contact_id}/archive", response_model=ContactOut)
def toggle_archive_contact(
    contact_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Toggles archive status for a contact."""
    contact = db.query(Contact).filter(Contact.id == contact_id, Contact.user_id == current_user.id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    contact.is_archived = not contact.is_archived
    db.commit()
    db.refresh(contact)
    return contact

@router.post("/contacts/{contact_id}/warm-intro", response_model=ContactOut)
def record_warm_intro(
    contact_id: str,
    intro_in: WarmIntroIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Records an explicit user-supplied warm intro link.
    NEVER infers mutual connections from scraped data or similarity.
    """
    contact = db.query(Contact).filter(Contact.id == contact_id, Contact.user_id == current_user.id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    links = list(contact.relationship_links or [])
    links.append({
        "confirmed_by": intro_in.confirmed_by,
        "relationship_type": intro_in.relationship_type,
        "context": intro_in.context,
        "verified_at": datetime.now(timezone.utc).isoformat()
    })
    contact.relationship_links = links
    db.commit()

    evaluate_why_this_contact(db, contact.id, current_user.id)
    db.refresh(contact)
    return contact

@router.post("/contacts/check-duplicate", response_model=ContactCheckDuplicateOut)
def check_duplicate_contact(
    payload: ContactCheckDuplicateIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Checks for strong matches (profile_url, email) and soft matches (name + company).
    Strong matches are deterministic; soft matches require explicit user confirmation.
    """
    contacts = db.query(Contact).filter(Contact.user_id == current_user.id).all()

    # 1. Strong match: email
    if payload.email:
        clean_email = payload.email.strip().lower()
        for c in contacts:
            if c.email and c.email.strip().lower() == clean_email:
                return ContactCheckDuplicateOut(
                    is_duplicate=True,
                    match_type="strong",
                    matched_contact_id=c.id,
                    matched_contact_name=c.name,
                    matched_field="email",
                    requires_user_confirmation=False
                )

    # 2. Strong match: profile_url
    if payload.profile_url:
        clean_url = payload.profile_url.strip().lower().rstrip('/')
        for c in contacts:
            if c.profile_url and c.profile_url.strip().lower().rstrip('/') == clean_url:
                return ContactCheckDuplicateOut(
                    is_duplicate=True,
                    match_type="strong",
                    matched_contact_id=c.id,
                    matched_contact_name=c.name,
                    matched_field="profile_url",
                    requires_user_confirmation=False
                )

    # 3. Soft match: name + company
    if payload.name and payload.company:
        clean_name = payload.name.strip().lower()
        clean_co = payload.company.strip().lower()
        for c in contacts:
            if c.name.strip().lower() == clean_name and c.company and c.company.strip().lower() == clean_co:
                return ContactCheckDuplicateOut(
                    is_duplicate=True,
                    match_type="soft",
                    matched_contact_id=c.id,
                    matched_contact_name=c.name,
                    matched_field="name_and_company",
                    requires_user_confirmation=True
                )

    return ContactCheckDuplicateOut(
        is_duplicate=False,
        match_type="none",
        requires_user_confirmation=False
    )

@router.post("/contacts/merge")
def merge_duplicate_contacts(
    merge_in: ContactMergeIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Merges duplicate contacts.
    Preserves relationship memory, notes history, reminders, and outreach records.
    CRITICAL: Requires explicit confirmation parameter (confirmed=True).
    """
    if not merge_in.confirmed:
        raise HTTPException(
            status_code=400,
            detail="Duplicate merge requires explicit user confirmation. Pass confirmed=True to proceed."
        )

    target = db.query(Contact).filter(Contact.id == merge_in.target_contact_id, Contact.user_id == current_user.id).first()
    source = db.query(Contact).filter(Contact.id == merge_in.source_contact_id, Contact.user_id == current_user.id).first()

    if not target or not source:
        raise HTTPException(status_code=404, detail="Target or source contact not found")

    if target.id == source.id:
        raise HTTPException(status_code=400, detail="Cannot merge contact into itself")

    # Merge non-empty fields from source into target
    target.role = target.role or source.role
    target.company = target.company or source.company
    target.location = target.location or source.location
    target.context_excerpt = target.context_excerpt or source.context_excerpt
    target.public_work_url = target.public_work_url or source.public_work_url
    target.profile_url = target.profile_url or source.profile_url
    target.source_url = target.source_url or source.source_url
    target.linked_job_id = target.linked_job_id or source.linked_job_id
    target.candidate_project_id = target.candidate_project_id or source.candidate_project_id
    target.email = target.email or source.email
    target.next_action = target.next_action or source.next_action
    target.user_corrections = target.user_corrections or source.user_corrections

    # Combine relationship memory lists
    target.topics_discussed = list(set((target.topics_discussed or []) + (source.topics_discussed or [])))
    target.recipient_requests = list(set((target.recipient_requests or []) + (source.recipient_requests or [])))
    target.candidate_commitments = list(set((target.candidate_commitments or []) + (source.candidate_commitments or [])))
    target.recipient_commitments = list(set((target.recipient_commitments or []) + (source.recipient_commitments or [])))
    target.source_message_ids = list(set((target.source_message_ids or []) + (source.source_message_ids or [])))

    # Combine notes and links
    combined_notes = list(target.notes_history or []) + list(source.notes_history or [])
    target.notes_history = combined_notes

    combined_links = list(target.relationship_links or []) + list(source.relationship_links or [])
    target.relationship_links = combined_links

    # Re-assign reminders and outreach records to target contact
    db.query(Reminder).filter(Reminder.contact_id == source.id, Reminder.user_id == current_user.id).update({"contact_id": target.id})
    db.query(OutreachRecord).filter(OutreachRecord.contact_id == source.id, OutreachRecord.user_id == current_user.id).update({"contact_id": target.id})

    db.delete(source)
    db.commit()
    db.refresh(target)

    evaluate_why_this_contact(db, target.id, current_user.id)
    db.refresh(target)

    return {
        "status": "merged",
        "target_contact_id": target.id,
        "deleted_source_id": merge_in.source_contact_id,
        "message": f"Successfully merged contact into {target.name}."
    }

@router.delete("/contacts/{contact_id}")
def delete_contact(
    contact_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Deletes a contact record.
    Cascades deletion across DB, reminders, outreach links, and vector index per policy.
    """
    contact = db.query(Contact).filter(Contact.id == contact_id, Contact.user_id == current_user.id).first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    # Delete associated reminders
    db.query(Reminder).filter(Reminder.contact_id == contact_id, Reminder.user_id == current_user.id).delete()

    # Nullify contact_id on outreach records
    db.query(OutreachRecord).filter(OutreachRecord.contact_id == contact_id, OutreachRecord.user_id == current_user.id).update({"contact_id": None})

    # Propagate deletion to private vector index (Qdrant) if initialized
    try:
        from backend.app.services.rag_service import get_rag_service
        rag = get_rag_service()
        rag.delete_document("user_private_contacts", contact_id)
    except Exception:
        pass

    db.delete(contact)
    db.commit()
    return {"status": "deleted", "contact_id": contact_id}

@router.get("/contacts/export/all")
def export_contacts(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Exports candidate's entire professional network to JSON."""
    contacts = db.query(Contact).filter(Contact.user_id == current_user.id).all()
    data = []
    for c in contacts:
        data.append({
            "id": c.id,
            "name": c.name,
            "role": c.role,
            "company": c.company,
            "location": c.location,
            "stage": c.stage,
            "do_not_contact": c.do_not_contact,
            "profile_url": c.profile_url,
            "public_work_url": c.public_work_url,
            "notes": c.notes,
            "why_contacting": c.why_contacting,
            "user_relationship": c.user_relationship,
            "linked_job_id": c.linked_job_id,
            "candidate_project_id": c.candidate_project_id,
            "created_at": c.created_at.isoformat() if c.created_at else None
        })
    return {
        "export_date": datetime.now(timezone.utc).isoformat(),
        "total_contacts": len(data),
        "contacts": data
    }
