"""
Ark Abroad Career Intelligence - Ingestion Service & Pipeline Coordinator (Phase 6)
Coordinates the end-to-end ingestion pipeline:
Source registry -> raw artifact -> chunking -> vector store upsert -> QA validation.
Supports both public corpora and authorized private user evidence.
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, date

from backend.app.models import CorpusDocument, DocumentChunk, CandidateProfile, Project, Contact, Education
from backend.app.services.seed_corpora import SEED_DOCUMENTS
from backend.app.services.chunker import chunk_markdown_document, compute_sha256
from backend.app.services.vector_store import global_vector_store

def seed_public_corpora(db: Session, force_reload: bool = False) -> Dict[str, Any]:
    """
    Ingests canonical public seed corpora into SQL and Vector Store.
    """
    existing_count = db.query(CorpusDocument).filter(CorpusDocument.access_scope == "public").count()
    if existing_count > 0 and not force_reload and len(global_vector_store.chunks) > 0:
        return {
            "status": "already_seeded",
            "document_count": existing_count,
            "chunk_count": len(global_vector_store.chunks)
        }

    docs_ingested = 0
    chunks_ingested = 0

    for doc in SEED_DOCUMENTS:
        doc_id = doc["id"]
        c_hash = compute_sha256(doc["raw_content"])

        # Check existing in DB
        db_doc = db.query(CorpusDocument).filter(CorpusDocument.id == doc_id).first()
        if not db_doc:
            db_doc = CorpusDocument(
                id=doc_id,
                collection=doc["collection"],
                title=doc["title"],
                publisher=doc["publisher"],
                canonical_url=doc.get("canonical_url"),
                document_type=doc.get("document_type", "policy_document"),
                content_hash=c_hash,
                version=doc.get("version", "v2026.11.01"),
                raw_content=doc["raw_content"],
                effective_from=datetime.strptime(doc["effective_from"], "%Y-%m-%d").date() if doc.get("effective_from") else None,
                is_current=doc.get("is_current", True),
                access_scope="public",
                user_id=None
            )
            db.add(db_doc)
            db.commit()
            db.refresh(db_doc)
            docs_ingested += 1

        # Chunk document
        chunks = chunk_markdown_document(
            doc_id=doc_id,
            raw_text=doc["raw_content"],
            collection=doc["collection"],
            title=doc["title"],
            publisher=doc["publisher"],
            canonical_url=doc.get("canonical_url", ""),
            access_scope="public",
            user_id=None
        )

        for ch in chunks:
            # Upsert into SQL if missing
            db_chunk = db.query(DocumentChunk).filter(DocumentChunk.id == ch["id"]).first()
            if not db_chunk:
                db_chunk = DocumentChunk(
                    id=ch["id"],
                    document_id=doc_id,
                    collection=ch["collection"],
                    heading=ch["heading"],
                    section_path=ch["section_path"],
                    chunk_index=ch["chunk_index"],
                    chunk_text=ch["chunk_text"],
                    token_count=ch["token_count"],
                    exact_identifiers=ch["exact_identifiers"],
                    parent_chunk_id=ch["parent_chunk_id"],
                    access_scope="public",
                    user_id=None,
                    content_hash=ch["content_hash"],
                    metadata_payload=ch["metadata_payload"]
                )
                db.add(db_chunk)
                chunks_ingested += 1

            # Upsert into Vector Store
            global_vector_store.upsert_chunk(ch)

    db.commit()

    return {
        "status": "success",
        "documents_ingested": docs_ingested,
        "total_chunks_indexed": len(global_vector_store.chunks),
        "corpus_version": global_vector_store.corpus_version
    }

def ingest_user_private_evidence(db: Session, user_id: str) -> Dict[str, Any]:
    """
    Ingests authenticated user's confirmed projects and candidate facts into private collection.
    Enforces strict access_scope='private' and user_id=user_id.
    """
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == user_id).first()
    projects = db.query(Project).filter(Project.user_id == user_id).all()
    education_entries = db.query(Education).filter(Education.user_id == user_id).all()

    if not profile and not projects and not education_entries:
        return {"status": "no_data_to_ingest", "user_id": user_id, "chunks_ingested": 0}

    # Build private resume / project markdown artifact
    lines = [f"# Candidate Evidence Portfolio for User {user_id}"]
    if profile:
        lines.append(f"## Headline & Summary\n{profile.headline or 'Candidate'}\n{profile.summary or ''}")
        if profile.target_roles:
            lines.append(f"## Target Roles\n{', '.join(profile.target_roles)}")

    if education_entries:
        lines.append("## Education")
        for ed in education_entries:
            lines.append(f"- {ed.degree or 'Degree'} at {ed.institution} ({ed.start_year or ''}-{ed.end_year or ''})")

    if projects:
        lines.append("## Confirmed Projects & Technical Evidence")
        for p in projects:
            p_text = (
                f"### Project: {p.name} ({p.category or 'Software'})\n"
                f"One-liner: {p.one_liner or ''}\n"
                f"Contribution: {p.contribution or ''}\n"
                f"Technologies: {', '.join(p.technologies) if p.technologies else ''}\n"
                f"Proof Links: {', '.join(p.proof_links) if p.proof_links else ''}\n"
                f"Status: {p.status}"
            )
            lines.append(p_text)

    full_md = "\n\n".join(lines)
    doc_id = f"user-private-cand-{user_id}"
    c_hash = compute_sha256(full_md)

    db_doc = db.query(CorpusDocument).filter(CorpusDocument.id == doc_id).first()
    if not db_doc:
        db_doc = CorpusDocument(
            id=doc_id,
            collection="user_private_candidate",
            title=f"Private Candidate Portfolio - {user_id}",
            publisher="Ark Abroad Private Candidate Store",
            canonical_url=None,
            document_type="private_evidence",
            content_hash=c_hash,
            version="v2026.11.01",
            raw_content=full_md,
            access_scope="private",
            user_id=user_id,
            is_current=True
        )
        db.add(db_doc)
    else:
        db_doc.raw_content = full_md
        db_doc.content_hash = c_hash
    db.commit()

    # Chunk and upsert
    chunks = chunk_markdown_document(
        doc_id=doc_id,
        raw_text=full_md,
        collection="user_private_candidate",
        title=f"Private Candidate Portfolio - {user_id}",
        publisher="Ark Abroad Private Store",
        canonical_url="",
        access_scope="private",
        user_id=user_id
    )

    for ch in chunks:
        global_vector_store.upsert_chunk(ch)

    return {
        "status": "success",
        "user_id": user_id,
        "collection": "user_private_candidate",
        "chunks_indexed": len(chunks)
    }
