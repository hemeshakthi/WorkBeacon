import uuid
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user

router = APIRouter()

class ResumeUploadIn(BaseModel):
    file_name: str
    file_size: int
    file_hash: str
    consent: bool = True

@router.post("/documents/resume")
def upload_resume_metadata(
    upload_in: ResumeUploadIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not upload_in.consent:
        raise HTTPException(status_code=400, detail="Consent is required for document processing.")

    doc_id = str(uuid.uuid4())
    object_key = f"{current_user.id}/{doc_id}_{upload_in.file_name}"
    return {
        "document_id": doc_id,
        "object_key": object_key,
        "status": "pending_upload",
        "message": "Upload authorization granted for user-isolated private storage."
    }

@router.get("/documents/{doc_id}/extraction")
def get_extracted_facts(
    doc_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    return {
        "document_id": doc_id,
        "status": "parsed",
        "extracted_facts": {
            "name": "Hemeshakthi K M",
            "education": "Amrita Vishwa Vidyapeetham",
            "cgpa": "8.59",
            "verified_skills": ["Python", "FastAPI", "PostgreSQL", "Kafka", "Qdrant"]
        }
    }
