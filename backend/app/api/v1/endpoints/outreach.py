"""
Ark Abroad Career Intelligence - Outreach Strategy & Message Copilot API (Phase 8)
Endpoints for structured strategy generation, grounded message drafting,
deterministic quality gate checks, bounded repairs, and editor refinements.
"""

import re
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import CandidateProfile, Project, Contact, Job, OutreachRecord
from backend.app.schemas.outreach import (
    OutreachDraftIn, OutreachDraftOut, OutreachStrategyOut,
    OutreachShortenIn, OutreachMoreDirectIn, OutreachChangeToneIn,
    OutreachRewriteSelectionIn, OutreachStatusUpdateIn,
    ReplyAnalysisIn, ReplyAnalysisOut, QualityCheckItem, DiagnosticsInfo
)
from backend.app.services.outreach_copilot import (
    formulate_outreach_strategy, compose_grounded_message,
    run_deterministic_quality_gate, generate_grounded_outreach_pipeline,
    count_words, count_questions, select_role_specific_projects
)

router = APIRouter()

@router.post("/outreach/strategy", response_model=OutreachStrategyOut)
def get_outreach_strategy(
    draft_in: OutreachDraftIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Formulates structured strategy JSON prior to drafting.
    Determines objective, recommended angle, question, and forbidden asks.
    """
    contact = db.query(Contact).filter(Contact.id == draft_in.contact_id, Contact.user_id == current_user.id).first() if draft_in.contact_id else None
    job = db.query(Job).filter(Job.id == draft_in.target_job_id, Job.user_id == current_user.id).first() if draft_in.target_job_id else None

    strategy_dict = formulate_outreach_strategy(db, current_user.id, draft_in, contact, job)
    return OutreachStrategyOut(**strategy_dict)

@router.post("/outreach/draft", response_model=OutreachDraftOut)
def draft_outreach(
    draft_in: OutreachDraftIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Executes grounded message drafting pipeline:
    Extract -> Ground -> Strategy -> Draft -> Deterministic Gate -> (One Bounded Repair) -> Persist
    """
    result = generate_grounded_outreach_pipeline(db, current_user.id, draft_in)

    # Persist in DB
    record = OutreachRecord(
        user_id=current_user.id,
        contact_id=draft_in.contact_id,
        job_id=draft_in.target_job_id,
        message_type=draft_in.message_type,
        tone=draft_in.tone,
        draft_text=result["body_text"],
        strategy=result["strategy"],
        quality_checks=result["checks"],
        evidence_claims=result["evidence_claims_used"],
        pinned_project_ids=result["strategy"].get("candidate_evidence_ids", []),
        validation_passed=result["validation_passed"],
        repair_attempted=result["repair_attempted"],
        repair_successful=result["repair_successful"],
        channel=draft_in.channel,
        word_count=result["word_count"],
        question_count=result["question_count"],
        status="drafted"
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return OutreachDraftOut(
        id=record.id,
        recipient_name=result["recipient_name"],
        company_name=result["company_name"],
        message_type=result["message_type"],
        tone=result["tone"],
        body_text=result["body_text"],
        word_count=result["word_count"],
        question_count=result["question_count"],
        validation_passed=result["validation_passed"],
        checks=[QualityCheckItem(**c) for c in result["checks"]],
        strategy=result["strategy"],
        evidence_claims_used=result["evidence_claims_used"],
        diagnostics=DiagnosticsInfo(**result["diagnostics"]),
        repair_attempted=result["repair_attempted"],
        repair_successful=result["repair_successful"],
        status=record.status
    )

@router.post("/outreach/shorten", response_model=OutreachDraftOut)
def shorten_outreach_draft(
    payload: OutreachShortenIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Shortens message text to target words (default <= 80 words)
    while preserving project evidence and answerable question.
    """
    words = payload.text.split()
    if len(words) <= payload.target_words:
        shortened = payload.text
    else:
        # Condense sentences
        paragraphs = payload.text.split('\n\n')
        # Keep greeting, condensed body, question, signoff
        condensed_pars = []
        for p in paragraphs:
            if '?' in p:
                condensed_pars.append(p.strip())
            elif p.startswith("Hi ") or p.startswith("Best"):
                condensed_pars.append(p.strip())
            else:
                # Condense body sentences
                sents = p.split('. ')
                condensed_pars.append(sents[0] + ('.' if not sents[0].endswith('.') else ''))
        shortened = '\n\n'.join(condensed_pars)

    dummy_strategy = {
        "message_type": "Informational Chat",
        "recipient_source_ids": ["source-default"]
    }
    pinned_projs = select_role_specific_projects(db, current_user.id, "Software Engineer")
    passed, checks = run_deterministic_quality_gate(shortened, dummy_strategy, pinned_projs)

    w_count = count_words(shortened)
    q_count = count_questions(shortened)

    diagnostics = DiagnosticsInfo(
        provider="FastAPI Backend Grounded Engine",
        prompt_version="v1.0",
        policy_version="ark_outreach_policy_v1",
        model_identity="Ark Deterministic Shortener"
    )

    return OutreachDraftOut(
        recipient_name="Recipient",
        company_name="Target Employer",
        message_type="Informational Chat",
        tone="Direct",
        body_text=shortened,
        word_count=w_count,
        question_count=q_count,
        validation_passed=passed,
        checks=checks,
        evidence_claims_used=[p.name for p in pinned_projs],
        diagnostics=diagnostics,
        previous_draft_text=payload.text,
        status="drafted"
    )

@router.post("/outreach/more-direct", response_model=OutreachDraftOut)
def make_outreach_more_direct(
    payload: OutreachMoreDirectIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Removes throat-clearing, filler phrases, and excessive pleasantries.
    """
    text = payload.text
    # Remove filler phrases
    fillers = [
        ("I hope you're having a productive week.", ""),
        ("I hope this message finds you well.", ""),
        ("I was just wondering if", "Could you share if"),
        ("I am writing to you because", ""),
        ("I wanted to reach out to you regarding", "Regarding")
    ]
    direct_text = text
    for fl, rep in fillers:
        direct_text = direct_text.replace(fl, rep)

    direct_text = re.sub(r'\n{3,}', '\n\n', direct_text).strip()

    dummy_strategy = {
        "message_type": "Informational Chat",
        "recipient_source_ids": ["source-default"]
    }
    pinned_projs = select_role_specific_projects(db, current_user.id, "Software Engineer")
    passed, checks = run_deterministic_quality_gate(direct_text, dummy_strategy, pinned_projs)

    w_count = count_words(direct_text)
    q_count = count_questions(direct_text)

    diagnostics = DiagnosticsInfo(
        provider="FastAPI Backend Grounded Engine",
        prompt_version="v1.0",
        policy_version="ark_outreach_policy_v1",
        model_identity="Ark Deterministic Direct-Refiner"
    )

    return OutreachDraftOut(
        recipient_name="Recipient",
        company_name="Target Employer",
        message_type="Informational Chat",
        tone="Direct",
        body_text=direct_text,
        word_count=w_count,
        question_count=q_count,
        validation_passed=passed,
        checks=checks,
        evidence_claims_used=[p.name for p in pinned_projs],
        diagnostics=diagnostics,
        previous_draft_text=payload.text,
        status="drafted"
    )

@router.post("/outreach/change-tone", response_model=OutreachDraftOut)
def change_outreach_tone(
    payload: OutreachChangeToneIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Adapts message greeting and sign-off tone while keeping core evidence intact."""
    text = payload.text
    new_tone = payload.tone.capitalize()

    if new_tone == "Formal":
        text = text.replace("Best,", "Sincerely,").replace("Best regards,", "Sincerely,")
    elif new_tone == "Casual":
        text = text.replace("Sincerely,", "Best,").replace("Best regards,", "Cheers,")
    elif new_tone == "Technical":
        text = text.replace("Best,", "Regards,\n[Systems & Backend Engineering]")

    dummy_strategy = {
        "message_type": "Informational Chat",
        "recipient_source_ids": ["source-default"]
    }
    pinned_projs = select_role_specific_projects(db, current_user.id, "Software Engineer")
    passed, checks = run_deterministic_quality_gate(text, dummy_strategy, pinned_projs)

    return OutreachDraftOut(
        recipient_name="Recipient",
        company_name="Target Employer",
        message_type="Informational Chat",
        tone=new_tone,
        body_text=text,
        word_count=count_words(text),
        question_count=count_questions(text),
        validation_passed=passed,
        checks=checks,
        evidence_claims_used=[p.name for p in pinned_projs],
        diagnostics=DiagnosticsInfo(model_identity="Ark Tone Adaptor"),
        previous_draft_text=payload.text,
        status="drafted"
    )

@router.post("/outreach/rewrite-selection", response_model=OutreachDraftOut)
def rewrite_sentence_selection(
    payload: OutreachRewriteSelectionIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Rewrites a selected sentence within the message context."""
    full = payload.full_text
    sel = payload.selected_sentence.strip()

    if not sel or sel not in full:
        raise HTTPException(status_code=400, detail="Selected sentence not found in draft text")

    # Rewrite sentence concisely
    words = sel.split()
    rewritten_sentence = " ".join(words[:max(4, int(len(words)*0.75))]) + ("." if not sel.endswith('?') else "?")
    updated_text = full.replace(sel, rewritten_sentence)

    dummy_strategy = {
        "message_type": "Informational Chat",
        "recipient_source_ids": ["source-default"]
    }
    pinned_projs = select_role_specific_projects(db, current_user.id, "Software Engineer")
    passed, checks = run_deterministic_quality_gate(updated_text, dummy_strategy, pinned_projs)

    return OutreachDraftOut(
        recipient_name="Recipient",
        company_name="Target Employer",
        message_type="Informational Chat",
        tone="Refined",
        body_text=updated_text,
        word_count=count_words(updated_text),
        question_count=count_questions(updated_text),
        validation_passed=passed,
        checks=checks,
        evidence_claims_used=[p.name for p in pinned_projs],
        diagnostics=DiagnosticsInfo(model_identity="Ark Selection Rewriter"),
        previous_draft_text=payload.full_text,
        status="drafted"
    )

@router.post("/outreach/{record_id}/status")
def update_outreach_status(
    record_id: str,
    status_in: OutreachStatusUpdateIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Explicit user status update (e.g. marking as 'sent').
    CRITICAL: Copying does NOT automatically mark sent.
    """
    record = db.query(OutreachRecord).filter(
        OutreachRecord.id == record_id,
        OutreachRecord.user_id == current_user.id
    ).first()

    if not record:
        raise HTTPException(status_code=404, detail="Outreach record not found")

    record.status = status_in.status
    if status_in.status.lower() == "sent":
        record.sent_at = datetime.now(timezone.utc)
        # Advance contact stage to 'Contacted' if linked
        if record.contact_id:
            contact = db.query(Contact).filter(Contact.id == record.contact_id, Contact.user_id == current_user.id).first()
            if contact:
                contact.stage = "Contacted"
                contact.last_contacted_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(record)
    return {
        "status": "updated",
        "record_id": record.id,
        "new_status": record.status,
        "sent_at": record.sent_at.isoformat() if record.sent_at else None
    }

@router.post("/outreach/validate")
def validate_arbitrary_draft(
    draft_in: OutreachDraftIn,
    text: Optional[str] = Query(None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Validates user-edited text in real-time against the deterministic quality gate."""
    body_text = text or draft_in.custom_instructions or ""
    contact = db.query(Contact).filter(Contact.id == draft_in.contact_id, Contact.user_id == current_user.id).first() if draft_in.contact_id else None
    strategy = formulate_outreach_strategy(db, current_user.id, draft_in, contact)
    pinned_projs = select_role_specific_projects(db, current_user.id, "Software Engineer")

    passed, checks = run_deterministic_quality_gate(body_text, strategy, pinned_projs)
    return {
        "validation_passed": passed,
        "word_count": count_words(body_text),
        "question_count": count_questions(body_text),
        "checks": [c.dict() for c in checks]
    }

@router.get("/outreach/history")
def list_outreach_history(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lists candidate's saved and sent outreach records."""
    records = db.query(OutreachRecord).filter(
        OutreachRecord.user_id == current_user.id
    ).order_by(OutreachRecord.created_at.desc()).limit(20).all()

    return [
        {
            "id": r.id,
            "message_type": r.message_type,
            "tone": r.tone,
            "status": r.status,
            "word_count": r.word_count,
            "validation_passed": r.validation_passed,
            "sent_at": r.sent_at.isoformat() if r.sent_at else None,
            "created_at": r.created_at.isoformat() if r.created_at else None
        }
        for r in records
    ]

@router.post("/replies/analyse", response_model=ReplyAnalysisOut)
def analyse_reply(
    reply_in: ReplyAnalysisIn,
    current_user: AuthenticatedUser = Depends(get_current_user)
):
    """Analyzes recipient reply text and recommends policy-grounded next action."""
    text = reply_in.reply_text.lower()
    if "resume" in text or "cv" in text or "portfolio" in text:
        intent = "Requests Resume / Portfolio"
        action = "Share confirmed resume PDF and verified repository link (e.g. TraceGuard OS)."
        suggested = (
            "Thanks for getting back to me. Here is my confirmed resume and the public repository "
            "for TraceGuard OS (github.com/hemeshakthi/traceguard-os). I welcome your feedback."
        )
    elif "apply" in text or "careers" in text or "portal" in text:
        intent = "Suggests Applying Online"
        action = "Review vacancy in Jobs & Opportunities, confirm work-rights compatibility, and apply."
        suggested = "Thank you for directing me to the careers portal. I will review the role details and submit my application."
    elif "coffee" in text or "chat" in text or "call" in text or "meet" in text:
        intent = "Agrees to Meeting / Chat"
        action = "Provide 2-3 specific availability windows in Australian Eastern time."
        suggested = "Thanks! Would Tuesday at 2:00 PM AEST or Wednesday at 10:30 AM AEST suit your schedule for a quick 10-minute chat?"
    else:
        intent = "Positive Engagement"
        action = "Answer their question directly with concise technical evidence and keep dialogue open."
        suggested = "Thanks for the perspective. In our project, we resolved that using idempotency keys. How did your team approach the latency trade-off?"

    return ReplyAnalysisOut(
        detected_intent=intent,
        recommended_action=action,
        suggested_reply=suggested,
        next_actor="candidate"
    )
