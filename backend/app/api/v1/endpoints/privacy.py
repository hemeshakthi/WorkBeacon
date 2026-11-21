from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.dependencies import get_current_user_id
from backend.app.schemas.privacy_observability import (
    ConsentRecordIn, ConsentRecordOut, ConsentListOut, DataExportOut, DeleteAllDataOut
)
from backend.app.services.privacy.privacy_service import PrivacyService
import hashlib

router = APIRouter()

@router.post("/consent", response_model=ConsentRecordOut)
def record_consent(
    payload: ConsentRecordIn,
    request: Request,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """Records granular, revocable consent for resume parsing, pasted email processing, etc."""
    client_ip = request.client.host if request.client else "127.0.0.1"
    ip_hash = hashlib.sha256(client_ip.encode("utf-8")).hexdigest()[:16]
    consent = PrivacyService.record_consent(
        db=db,
        user_id=user_id,
        consent_type=payload.consent_type,
        granted=payload.granted,
        ip_hash=ip_hash
    )
    return consent

@router.get("/consents", response_model=ConsentListOut)
def list_consents(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """Retrieves all active and historical consent records for the authenticated user."""
    consents = PrivacyService.list_consents(db=db, user_id=user_id)
    return {"consents": consents}

@router.post("/export", response_model=DataExportOut)
def export_user_data(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """Full machine-readable export of all user data across all categories (APPs / GDPR)."""
    return PrivacyService.export_all_user_data(db=db, user_id=user_id)

@router.post("/delete-all", response_model=DeleteAllDataOut)
def delete_all_user_data(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id)
):
    """Cascading deletion of all user data across PostgreSQL, storage files, vector chunks, and caches."""
    return PrivacyService.delete_all_user_data(db=db, user_id=user_id)
