"""
Ark Abroad Career Intelligence - Outreach Strategy & Message Copilot API (Phase 8)
Endpoints for structured strategy generation, grounded message drafting,
deterministic quality gate checks, bounded repairs, and editor refinements.
"""

import re
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import CandidateProfile, Project, Contact, Job, OutreachRecord, Reminder
from backend.app.schemas.outreach import (
    OutreachDraftIn, OutreachDraftOut, OutreachStrategyOut,
    OutreachShortenIn, OutreachMoreDirectIn, OutreachChangeToneIn,
    OutreachRewriteSelectionIn, OutreachStatusUpdateIn,
    ReplyAnalysisIn, ReplyAnalysisOut, ReplyDraftIn, ReplyDraftOut,
    QualityCheckItem, DiagnosticsInfo
)
from backend.app.schemas.contact import (
    OutreachPipelineItemOut, WeeklyProgressOut, GoalUpdateIn
)
from backend.app.services.outreach_copilot import (
    formulate_outreach_strategy, compose_grounded_message,
    run_deterministic_quality_gate, generate_grounded_outreach_pipeline,
    count_words, count_questions, select_role_specific_projects
)
from backend.app.services.reply_copilot import (
    classify_reply_intent, generate_grounded_reply_draft, update_relationship_memory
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
    Explicit user status update.
    Supported states: draft, copied, sent_user_confirmed, replied_user_confirmed,
    conversation, referral_discussion, referral_received_user_confirmed, closed, do_not_contact.
    CRITICAL: Copying does NOT automatically mark sent.
    """
    record = db.query(OutreachRecord).filter(
        OutreachRecord.id == record_id,
        OutreachRecord.user_id == current_user.id
    ).first()

    if not record:
        raise HTTPException(status_code=404, detail="Outreach record not found")

    st = status_in.status.lower().strip()
    record.status = status_in.status

    if st in ["sent_user_confirmed", "sent"]:
        record.sent_at = datetime.now(timezone.utc)
        if record.contact_id:
            contact = db.query(Contact).filter(Contact.id == record.contact_id, Contact.user_id == current_user.id).first()
            if contact:
                contact.stage = "Contacted" if st == "sent" else "sent_user_confirmed"
                contact.last_contacted_at = datetime.now(timezone.utc)
                contact.last_interaction_at = datetime.now(timezone.utc)
                contact.next_action = "Awaiting recipient reply"
                contact.pending_actor = "recipient"
                contact.next_action_due = datetime.now(timezone.utc) + timedelta(days=5)

    elif st in ["replied_user_confirmed", "replied"]:
        if record.contact_id:
            contact = db.query(Contact).filter(Contact.id == record.contact_id, Contact.user_id == current_user.id).first()
            if contact:
                contact.stage = "Replied" if st == "replied" else "replied_user_confirmed"
                contact.replied_at = datetime.now(timezone.utc)
                contact.last_interaction_at = datetime.now(timezone.utc)

    elif st in ["conversation", "active conversation"]:
        if record.contact_id:
            contact = db.query(Contact).filter(Contact.id == record.contact_id, Contact.user_id == current_user.id).first()
            if contact:
                contact.stage = "Conversation" if st == "active conversation" else "conversation"
                contact.last_interaction_at = datetime.now(timezone.utc)

    elif st in ["referral_discussion", "referral"]:
        if record.contact_id:
            contact = db.query(Contact).filter(Contact.id == record.contact_id, Contact.user_id == current_user.id).first()
            if contact:
                contact.stage = "Referral" if st == "referral" else "referral_discussion"
                contact.last_interaction_at = datetime.now(timezone.utc)

    elif st == "closed":
        if record.contact_id:
            contact = db.query(Contact).filter(Contact.id == record.contact_id, Contact.user_id == current_user.id).first()
            if contact:
                contact.stage = "closed"

    elif st in ["do_not_contact", "dnc"]:
        if record.contact_id:
            contact = db.query(Contact).filter(Contact.id == record.contact_id, Contact.user_id == current_user.id).first()
            if contact:
                contact.stage = "do_not_contact"
                contact.do_not_contact = True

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
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Analyzes recipient reply text using the 11-intent classification engine.
    Extracts requested info, commitments, next actor, urgency, and exact evidence span.
    Updates relationship memory if contact_id is provided.
    """
    raw_text = reply_in.reply_text
    if reply_in.strip_signature:
        raw_text = re.split(r"(?:--|__|Best regards|Kind regards|Sent from my|On .*? wrote:)", raw_text, flags=re.IGNORECASE)[0].strip()

    analysis = classify_reply_intent(raw_text, reply_in.prior_thread)

    preview_payload = None
    if reply_in.preview_exact_sent:
        preview_payload = {
            "reply_text_analyzed": raw_text,
            "prior_thread_included": bool(reply_in.prior_thread),
            "contact_id": reply_in.contact_id,
            "desired_outcome": reply_in.desired_outcome,
            "strip_signature": reply_in.strip_signature
        }

    # Update relationship memory in PostgreSQL if contact_id is linked
    if reply_in.contact_id:
        update_relationship_memory(db, reply_in.contact_id, current_user.id, analysis, reply_in.reply_text)

    # If outreach_record_id is supplied, record reply on the outreach record
    if reply_in.outreach_record_id:
        rec = db.query(OutreachRecord).filter(
            OutreachRecord.id == reply_in.outreach_record_id,
            OutreachRecord.user_id == current_user.id
        ).first()
        if rec:
            rec.reply_text = reply_in.reply_text
            rec.reply_intent = analysis["detected_intent"]
            rec.reply_evidence_span = analysis["exact_evidence_span"]
            rec.status = "replied_user_confirmed"
            db.commit()

    return ReplyAnalysisOut(
        detected_intent=analysis["detected_intent"],
        confidence=analysis["confidence"],
        exact_evidence_span=analysis["exact_evidence_span"],
        recommended_action=analysis["recommended_action"],
        suggested_reply=analysis["suggested_reply"],
        next_actor=analysis["next_actor"],
        urgency=analysis["urgency"],
        requested_info=analysis["requested_info"],
        candidate_commitments=analysis["candidate_commitments"],
        recipient_commitments=analysis["recipient_commitments"],
        topics_extracted=analysis["topics_extracted"],
        prior_context_used=analysis["prior_context_used"],
        preview_payload=preview_payload
    )

@router.post("/replies/draft", response_model=ReplyDraftOut)
def draft_reply(
    payload: ReplyDraftIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Synthesizes an evidence-grounded reply draft answering the recipient question.
    Never claims attachment or link sent unless confirmed_attachment is true.
    """
    contact = db.query(Contact).filter(Contact.id == payload.contact_id, Contact.user_id == current_user.id).first() if payload.contact_id else None
    outreach_rec = db.query(OutreachRecord).filter(OutreachRecord.id == payload.outreach_record_id, OutreachRecord.user_id == current_user.id).first() if payload.outreach_record_id else None

    result = generate_grounded_reply_draft(db, current_user.id, payload, contact, outreach_rec)

    if outreach_rec:
        outreach_rec.reply_draft_text = result.draft_text
        outreach_rec.status = result.relationship_stage_advanced
        db.commit()

    if contact:
        contact.stage = result.relationship_stage_advanced
        contact.next_action = result.next_action
        contact.pending_actor = result.next_actor
        db.commit()

    return result

@router.get("/outreach/pipeline", response_model=List[OutreachPipelineItemOut])
def get_outreach_pipeline(
    filter_stage: Optional[str] = Query("all"),
    search: Optional[str] = Query(None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns full outreach pipeline without last-five truncation.
    Supports filtering by: all, draft, sent, reply, active conversation, referral, follow-up due, DNC, archived.
    """
    query = db.query(Contact).filter(Contact.user_id == current_user.id)

    fs = (filter_stage or "all").lower().strip()
    now = datetime.now(timezone.utc)

    if fs == "dnc":
        query = query.filter(Contact.do_not_contact == True)
    elif fs == "archived":
        query = query.filter(Contact.is_archived == True)
    else:
        query = query.filter(Contact.is_archived == False)

        if fs == "draft":
            query = query.filter(Contact.stage.in_(["draft", "Drafted", "Researched"]))
        elif fs == "sent":
            query = query.filter(Contact.stage.in_(["sent_user_confirmed", "Contacted", "sent"]))
        elif fs == "reply":
            query = query.filter(Contact.stage.in_(["replied_user_confirmed", "Replied"]))
        elif fs in ["active conversation", "conversation"]:
            query = query.filter(Contact.stage.in_(["conversation", "Conversation"]))
        elif fs == "referral":
            query = query.filter(Contact.stage.in_(["referral_discussion", "referral_received_user_confirmed", "Referral"]))
        elif fs == "follow-up due":
            query = query.filter(
                (Contact.next_action_due != None) & (Contact.next_action_due <= now + timedelta(days=1)) & (Contact.do_not_contact == False)
            )

    if search:
        s = f"%{search}%"
        query = query.filter(
            (Contact.name.ilike(s)) |
            (Contact.company.ilike(s)) |
            (Contact.role.ilike(s)) |
            (Contact.next_action.ilike(s))
        )

    contacts = query.order_by(Contact.updated_at.desc()).all()

    pipeline_items = []
    for c in contacts:
        job_title = None
        if c.linked_job_id:
            job = db.query(Job).filter(Job.id == c.linked_job_id).first()
            if job:
                job_title = job.title

        rem_count = db.query(Reminder).filter(
            Reminder.contact_id == c.id,
            Reminder.user_id == current_user.id,
            Reminder.is_completed == False
        ).count()

        pipeline_items.append(OutreachPipelineItemOut(
            contact_id=c.id,
            name=c.name,
            role=c.role,
            company=c.company,
            related_job_id=c.linked_job_id,
            related_job_title=job_title,
            stage=c.stage,
            last_interaction_at=c.last_interaction_at.isoformat() if c.last_interaction_at else None,
            next_action=c.next_action or "Evaluate profile & draft outreach",
            next_action_due=c.next_action_due.isoformat() if c.next_action_due else None,
            topics_discussed=c.topics_discussed or [],
            pending_actor=c.pending_actor or "candidate",
            do_not_contact=c.do_not_contact,
            is_archived=c.is_archived,
            reminders_count=rem_count
        ))

    return pipeline_items

@router.get("/outreach/weekly-progress", response_model=WeeklyProgressOut)
def get_weekly_progress(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Calculates count of user-confirmed sent messages in the current week (Mon-Sun).
    CRITICAL: Excludes drafts and copies.
    Lets user customize or disable weekly goals to prevent mass outreach.
    """
    now = datetime.now(timezone.utc)
    start_of_week = now - timedelta(days=now.weekday(), hours=now.hour, minutes=now.minute, seconds=now.second, microseconds=now.microsecond)
    end_of_week = start_of_week + timedelta(days=7)

    sent_count = db.query(OutreachRecord).filter(
        OutreachRecord.user_id == current_user.id,
        OutreachRecord.sent_at >= start_of_week,
        OutreachRecord.status.in_(["sent_user_confirmed", "sent", "replied_user_confirmed", "conversation", "referral_discussion", "closed"])
    ).count()

    sample_contact = db.query(Contact).filter(Contact.user_id == current_user.id).first()
    goal = sample_contact.weekly_goal if sample_contact and sample_contact.weekly_goal else 15
    enabled = sample_contact.goal_enabled if sample_contact and sample_contact.goal_enabled is not None else True

    status_label = "On Track" if sent_count >= (goal // 2) else "In Progress"
    if not enabled:
        status_label = "Goal Disabled (Quality Focused)"

    return WeeklyProgressOut(
        sent_user_confirmed_count=sent_count,
        weekly_goal=goal,
        goal_enabled=enabled,
        period_start=start_of_week.strftime("%Y-%m-%d"),
        period_end=end_of_week.strftime("%Y-%m-%d"),
        status=status_label,
        guidance="Ark methodology recommends high-quality, targeted research over volume. 15-20 tailored notes/week is a sustainable guideline, not a quota. Avoid mass outreach."
    )

@router.post("/outreach/weekly-goal")
def update_weekly_goal(
    goal_in: GoalUpdateIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Updates user weekly goal and enabled status."""
    contacts = db.query(Contact).filter(Contact.user_id == current_user.id).all()
    for c in contacts:
        c.weekly_goal = goal_in.weekly_goal
        c.goal_enabled = goal_in.goal_enabled
    db.commit()
    return {
        "status": "updated",
        "weekly_goal": goal_in.weekly_goal,
        "goal_enabled": goal_in.goal_enabled
    }
