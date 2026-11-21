"""
Ark Abroad Career Intelligence - Official Source Registry API (Phase 5)
Provides versioned inspection of canonical legal and policy sources from Home Affairs,
Fair Work Ombudsman, Federal Register of Legislation, and Jobs and Skills Australia.
"""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import Source, VisaRule
from backend.app.services.source_registry import get_official_sources_catalog, seed_official_sources

router = APIRouter()

@router.get("/sources", response_model=List[Dict[str, Any]])
def list_sources(
    subclass: Optional[str] = Query(None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lists official sources with checksums, publishers, and effective dates."""
    # Ensure sources are seeded in database
    if db.query(Source).count() == 0:
        seed_official_sources(db)

    query = db.query(Source)
    if subclass:
        query = query.filter(Source.subclass_or_condition.ilike(f"%{subclass}%"))
    sources = query.all()

    return [
        {
            "id": s.id,
            "name": s.subclass_or_condition,
            "publisher": s.publisher,
            "canonical_url": s.canonical_url,
            "url": s.canonical_url,
            "source_type": s.source_type,
            "jurisdiction": s.jurisdiction,
            "subclass_or_condition": s.subclass_or_condition,
            "effective_from": s.effective_from.isoformat() if s.effective_from else None,
            "effective_to": s.effective_to.isoformat() if s.effective_to else None,
            "retrieved_at": s.retrieved_at.isoformat() if s.retrieved_at else None,
            "content_hash": s.content_hash,
            "hash": s.content_hash,
            "exact_passage": s.exact_passage,
            "review_status": s.review_status,
            "access_scope": s.access_scope
        }
        for s in sources
    ]

@router.get("/sources/{source_id}")
def get_source_details(
    source_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves full versioned snapshot and exact passage for an official source."""
    if db.query(Source).count() == 0:
        seed_official_sources(db)

    clean_id = source_id.replace("cond-", "").replace("subclass-", "").replace("src-", "").strip()

    # Match by exact id or subclass_or_condition or keyword
    s = db.query(Source).filter(
        (Source.id == source_id) |
        (Source.subclass_or_condition == source_id) |
        (Source.id.ilike(f"%{source_id}%")) |
        (Source.subclass_or_condition.ilike(f"%{source_id}%")) |
        (Source.subclass_or_condition.ilike(f"%{clean_id}%")) |
        (Source.id.ilike(f"%{clean_id}%"))
    ).first()

    if not s:
        # Check canonical catalog
        catalog = get_official_sources_catalog()
        match = next((item for item in catalog if item["id"] == source_id or clean_id in item.get("subclass_or_condition", "") or clean_id in item.get("id", "")), None)
        if match:
            return match
        raise HTTPException(status_code=404, detail="Source not found in registry")

    return {
        "id": s.id,
        "name": s.subclass_or_condition,
        "publisher": s.publisher,
        "canonical_url": s.canonical_url,
        "url": s.canonical_url,
        "source_type": s.source_type,
        "jurisdiction": s.jurisdiction,
        "subclass_or_condition": s.subclass_or_condition,
        "effective_from": s.effective_from.isoformat() if s.effective_from else None,
        "effective_to": s.effective_to.isoformat() if s.effective_to else None,
        "content_hash": s.content_hash,
        "hash": s.content_hash,
        "raw_snapshot": s.raw_snapshot,
        "exact_passage": s.exact_passage,
        "review_status": s.review_status,
        "access_scope": s.access_scope
    }
