"""
Ark Abroad Career Intelligence - Reply Copilot & Relationship Memory Engine (Phase 9)
Provides deterministic 11-intent classification with exact evidence span extraction,
grounded reply drafting respecting confirmation boundaries, relationship memory persistence,
and durable outreach pipeline management.
"""

import re
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

from backend.app.models import Contact, OutreachRecord, Project, Reminder
from backend.app.schemas.outreach import ReplyAnalysisIn, ReplyAnalysisOut, ReplyDraftIn, ReplyDraftOut
from backend.app.services.outreach_copilot import select_role_specific_projects, count_words

# 11 Canonical Reply Intents (Ark Outreach Methodology)
REPLY_INTENTS = [
    "positive interest",
    "asks background",
    "requests resume/portfolio",
    "suggests applying",
    "possible referral offer",
    "introduces another person",
    "no current opportunity",
    "decline",
    "do-not-contact",
    "auto-reply",
    "ambiguous"
]

def classify_reply_intent(reply_text: str, prior_thread: Optional[str] = None) -> Dict[str, Any]:
    """
    Deterministically classifies reply text into one of 11 canonical intents,
    extracting requested info, commitments, next actor, urgency, and exact evidence span.
    CRITICAL: Ambiguous is NOT positive interest.
    """
    clean_text = reply_text.strip()
    lower = clean_text.lower()

    detected_intent = "ambiguous"
    evidence_span = clean_text[:min(80, len(clean_text))]
    requested_info: List[str] = []
    candidate_commitments: List[str] = []
    recipient_commitments: List[str] = []
    next_actor = "candidate"
    urgency = "medium"
    topics: List[str] = []

    # 1. Auto-Reply / Out of Office
    auto_patterns = [
        r"(out of the office|on annual leave|away from my email|maternity leave|paternity leave)",
        r"(automated (?:response|reply)|auto-reply|will not have (?:regular )?access)",
        r"(returning on|back in the office on|contact .*? in my absence)"
    ]
    for p in auto_patterns:
        m = re.search(p, lower)
        if m:
            detected_intent = "auto-reply"
            evidence_span = clean_text[m.start():m.end()]
            next_actor = "none"
            urgency = "low"
            action = "Log return date; no immediate response required. Re-evaluate when recipient returns."
            suggested = ""
            return {
                "detected_intent": detected_intent,
                "confidence": 0.99,
                "exact_evidence_span": evidence_span,
                "recommended_action": action,
                "suggested_reply": suggested,
                "next_actor": next_actor,
                "urgency": urgency,
                "requested_info": requested_info,
                "candidate_commitments": candidate_commitments,
                "recipient_commitments": recipient_commitments,
                "topics_extracted": ["Out of Office / Auto-Reply"],
                "prior_context_used": bool(prior_thread)
            }

    # 2. Do Not Contact (DNC) / Unsubscribe
    dnc_patterns = [
        r"(unsubscribe|remove me|stop (?:emailing|messaging)|do not (?:contact|message)|please don't message|report (?:spam)?)"
    ]
    for p in dnc_patterns:
        m = re.search(p, lower)
        if m:
            detected_intent = "do-not-contact"
            evidence_span = clean_text[m.start():m.end()]
            next_actor = "none"
            urgency = "high"
            action = "Mark contact stage as DNC immediately. Suppress all future outreach suggestions and reminders."
            suggested = ""
            return {
                "detected_intent": detected_intent,
                "confidence": 0.99,
                "exact_evidence_span": evidence_span,
                "recommended_action": action,
                "suggested_reply": suggested,
                "next_actor": next_actor,
                "urgency": urgency,
                "requested_info": requested_info,
                "candidate_commitments": candidate_commitments,
                "recipient_commitments": recipient_commitments,
                "topics_extracted": ["Opt-out / DNC"],
                "prior_context_used": bool(prior_thread)
            }

    # 3. Direct Polite Decline
    decline_patterns = [
        r"(not interested|no capacity to (?:mentor|chat)|unable to (?:help|assist|take on)|cannot take on|unfortunately (?:i am|we are) not taking)"
    ]
    for p in decline_patterns:
        m = re.search(p, lower)
        if m:
            detected_intent = "decline"
            evidence_span = clean_text[m.start():m.end()]
            next_actor = "none"
            urgency = "low"
            action = "Acknowledge graciously with a short note and close conversation loop."
            suggested = "Thank you for letting me know, and I appreciate you taking the time to reply. Wishing you and your team continued success."
            return {
                "detected_intent": detected_intent,
                "confidence": 0.95,
                "exact_evidence_span": evidence_span,
                "recommended_action": action,
                "suggested_reply": suggested,
                "next_actor": next_actor,
                "urgency": urgency,
                "requested_info": requested_info,
                "candidate_commitments": candidate_commitments,
                "recipient_commitments": recipient_commitments,
                "topics_extracted": ["Polite Decline"],
                "prior_context_used": bool(prior_thread)
            }

    # 4. No Current Opportunity / Headcount Freeze
    no_opp_patterns = [
        r"(not hiring (?:at the moment|right now|currently)|no (?:openings|vacancies|internships)|headcount (?:is )?frozen|check back (?:next quarter|in a few months)|no roles currently)"
    ]
    for p in no_opp_patterns:
        m = re.search(p, lower)
        if m:
            detected_intent = "no current opportunity"
            evidence_span = clean_text[m.start():m.end()]
            next_actor = "candidate"
            urgency = "low"
            action = "Thank them for the market visibility; maintain warm professional relationship."
            suggested = "Thanks for the visibility into your team's current headcount plans. I will keep following your team's engineering work and stay in touch."
            return {
                "detected_intent": detected_intent,
                "confidence": 0.95,
                "exact_evidence_span": evidence_span,
                "recommended_action": action,
                "suggested_reply": suggested,
                "next_actor": next_actor,
                "urgency": urgency,
                "requested_info": requested_info,
                "candidate_commitments": candidate_commitments,
                "recipient_commitments": recipient_commitments,
                "topics_extracted": ["Headcount / Hiring Status"],
                "prior_context_used": bool(prior_thread)
            }

    # 5. Introduces Another Person / Forwarding
    intro_patterns = [
        r"(looping in|cc'ing|ccing|introducing you to|speak with my colleague|forwarding this to|reach out to (?:alex|sarah|my manager))"
    ]
    for p in intro_patterns:
        m = re.search(p, lower)
        if m:
            detected_intent = "introduces another person"
            evidence_span = clean_text[m.start():m.end()]
            next_actor = "candidate"
            urgency = "high"
            action = "Thank the introducer and greet the newly introduced colleague promptly."
            suggested = "Thank you for the warm introduction! Hi there, looking forward to connecting and learning more about your team's technical focus."
            return {
                "detected_intent": detected_intent,
                "confidence": 0.95,
                "exact_evidence_span": evidence_span,
                "recommended_action": action,
                "suggested_reply": suggested,
                "next_actor": next_actor,
                "urgency": urgency,
                "requested_info": requested_info,
                "candidate_commitments": candidate_commitments,
                "recipient_commitments": ["Introduced colleague"],
                "topics_extracted": ["Introduction / Delegation"],
                "prior_context_used": bool(prior_thread)
            }

    # 6. Possible Referral Offer
    referral_patterns = [
        r"(send me your details and i can refer|happy to (?:put in|submit) a referral|internal referral|pass your resume to our recruiter|can refer you)"
    ]
    for p in referral_patterns:
        m = re.search(p, lower)
        if m:
            detected_intent = "possible referral offer"
            evidence_span = clean_text[m.start():m.end()]
            next_actor = "candidate"
            urgency = "high"
            action = "Express gratitude and provide verified candidate materials along with target job requisition details."
            suggested = "Thank you so much, that would be greatly appreciated. Here are my confirmed details and link to the specific backend platform engineer opening."
            return {
                "detected_intent": detected_intent,
                "confidence": 0.95,
                "exact_evidence_span": evidence_span,
                "recommended_action": action,
                "suggested_reply": suggested,
                "next_actor": next_actor,
                "urgency": urgency,
                "requested_info": ["Confirmed resume / application details"],
                "candidate_commitments": ["Provide role details"],
                "recipient_commitments": ["Submit internal referral"],
                "topics_extracted": ["Referral Discussion"],
                "prior_context_used": bool(prior_thread)
            }

    # 7. Requests Resume / Portfolio / Code Link
    resume_patterns = [
        r"(send (?:over|through)? (?:your|a)? (?:resume|cv)|share your (?:resume|cv|portfolio)|do you have a (?:portfolio|github)|link to your (?:code|projects)|send your resume)"
    ]
    for p in resume_patterns:
        m = re.search(p, lower)
        if m:
            detected_intent = "requests resume/portfolio"
            evidence_span = clean_text[m.start():m.end()]
            next_actor = "candidate"
            urgency = "high"
            requested_info.append("Resume / Portfolio Repository")
            action = "Share confirmed resume PDF and verified technical repository link (e.g. TraceGuard OS)."
            suggested = "Thanks for following up! Here is my confirmed resume and the public repository for TraceGuard OS (github.com/hemeshakthi/traceguard-os). I welcome your thoughts."
            return {
                "detected_intent": detected_intent,
                "confidence": 0.95,
                "exact_evidence_span": evidence_span,
                "recommended_action": action,
                "suggested_reply": suggested,
                "next_actor": next_actor,
                "urgency": urgency,
                "requested_info": requested_info,
                "candidate_commitments": ["Share verified repository link"],
                "recipient_commitments": [],
                "topics_extracted": ["Resume / Portfolio Request"],
                "prior_context_used": bool(prior_thread)
            }

    # 8. Suggests Applying Online / Careers Portal
    apply_patterns = [
        r"(apply (?:via|through|on)? our careers (?:page|portal)|submit (?:an|your)? application at|apply online|check our careers page|job board link)"
    ]
    for p in apply_patterns:
        m = re.search(p, lower)
        if m:
            detected_intent = "suggests applying"
            evidence_span = clean_text[m.start():m.end()]
            next_actor = "candidate"
            urgency = "medium"
            action = "Review vacancy in Jobs & Opportunities, confirm work-rights compatibility, and apply."
            suggested = "Thank you for directing me to the careers portal. I will review the role details against my distributed backend background and submit my application."
            return {
                "detected_intent": detected_intent,
                "confidence": 0.95,
                "exact_evidence_span": evidence_span,
                "recommended_action": action,
                "suggested_reply": suggested,
                "next_actor": next_actor,
                "urgency": urgency,
                "requested_info": requested_info,
                "candidate_commitments": ["Submit formal application"],
                "recipient_commitments": [],
                "topics_extracted": ["Online Application / Careers Portal"],
                "prior_context_used": bool(prior_thread)
            }

    # 9. Asks Background / Technical Experience / Visa Status
    bg_patterns = [
        r"(what (?:is|are) your (?:experience|background)|how many years|tell me (?:more )?about (?:your)?|where did you study|what visa (?:do you hold|status)|are you based in australia)"
    ]
    for p in bg_patterns:
        m = re.search(p, lower)
        if m:
            detected_intent = "asks background"
            evidence_span = clean_text[m.start():m.end()]
            next_actor = "candidate"
            urgency = "high"
            requested_info.append("Candidate background / work rights")
            action = "Answer their question directly with concise technical evidence and confirmed work-rights status."
            suggested = "Thanks for asking. My focus is on distributed backend systems (TraceGuard OS, LedgerMesh) and I hold valid Australian student work rights with upcoming Temporary Graduate 485 transition."
            return {
                "detected_intent": detected_intent,
                "confidence": 0.95,
                "exact_evidence_span": evidence_span,
                "recommended_action": action,
                "suggested_reply": suggested,
                "next_actor": next_actor,
                "urgency": urgency,
                "requested_info": requested_info,
                "candidate_commitments": ["Provide technical experience summary"],
                "recipient_commitments": [],
                "topics_extracted": ["Candidate Background Enquiry"],
                "prior_context_used": bool(prior_thread)
            }

    # 10. Positive Interest / Meeting or Coffee Offer
    pos_patterns = [
        r"(would (?:love|like) to chat|happy to connect|let's set up a (?:time|quick call)|let's do coffee|send (?:over )?an invite|how about next week|free next (?:tuesday|wednesday|thursday))"
    ]
    for p in pos_patterns:
        m = re.search(p, lower)
        if m:
            detected_intent = "positive interest"
            evidence_span = clean_text[m.start():m.end()]
            next_actor = "candidate"
            urgency = "high"
            action = "Provide 2-3 specific availability windows in Australian Eastern Time (AEST/AEDT)."
            suggested = "Thank you! Would Tuesday at 2:00 PM AEST or Wednesday at 10:30 AM AEST suit your schedule for a quick 10-minute catch-up?"
            return {
                "detected_intent": detected_intent,
                "confidence": 0.95,
                "exact_evidence_span": evidence_span,
                "recommended_action": action,
                "suggested_reply": suggested,
                "next_actor": next_actor,
                "urgency": urgency,
                "requested_info": requested_info,
                "candidate_commitments": ["Provide scheduling availability"],
                "recipient_commitments": ["Agreed to discussion"],
                "topics_extracted": ["Meeting / Discussion Scheduling"],
                "prior_context_used": bool(prior_thread)
            }

    # 11. Ambiguous / Vague / Neutral Acknowledgment
    # CRITICAL: Short phrases like "thanks", "ok", "noted" are AMBIGUOUS, NOT positive.
    detected_intent = "ambiguous"
    evidence_span = clean_text[:min(60, len(clean_text))]
    action = "Clarify recipient intent with a polite follow-up or provide concise context before concluding."
    suggested = "Thanks for getting back to me. Would you be open to a brief chat regarding your team's engineering practices, or is there a colleague I should speak with?"
    return {
        "detected_intent": detected_intent,
        "confidence": 0.80,
        "exact_evidence_span": evidence_span,
        "recommended_action": action,
        "suggested_reply": suggested,
        "next_actor": "candidate",
        "urgency": "low",
        "requested_info": [],
        "candidate_commitments": [],
        "recipient_commitments": [],
        "topics_extracted": ["Ambiguous Response"],
        "prior_context_used": bool(prior_thread)
    }

def generate_grounded_reply_draft(
    db: Session,
    user_id: str,
    payload: ReplyDraftIn,
    contact: Optional[Contact] = None,
    outreach_record: Optional[OutreachRecord] = None
) -> ReplyDraftOut:
    """
    Synthesizes an editable, policy-grounded reply draft answering recipient queries.
    Enforces rule: 'Never claim attachment or link sent unless user confirms.'
    """
    intent = payload.detected_intent or "positive interest"
    outcome = payload.desired_outcome or "answer_question"
    recipient_name = contact.name if contact else "there"
    first_name = recipient_name.split()[0] if recipient_name else "there"

    # Select candidate evidence
    pinned_projs = select_role_specific_projects(db, user_id, "Software Engineer")
    proj_names = [p.name for p in pinned_projs]
    primary_proj = proj_names[0] if proj_names else "TraceGuard OS"

    draft = ""
    next_action = "Review draft and send externally"
    next_actor = "candidate"
    advanced_stage = "conversation"

    # Outcome-based draft generation
    if outcome == "answer_question":
        if "latency" in payload.reply_text.lower() or "concurrency" in payload.reply_text.lower():
            body = (
                f"Thanks for following up, {first_name}. In {primary_proj}, we addressed tail latency "
                "by adopting lock-free ring buffers and partitioned worker pools, keeping p99 reconciliation "
                "under 12ms. How does your team approach partitioning under heavy write traffic?"
            )
        elif "visa" in payload.reply_text.lower() or "rights" in payload.reply_text.lower():
            body = (
                f"Thanks for asking, {first_name}. I hold valid Australian student work rights "
                "with an upcoming transition to the Temporary Graduate 485 visa, providing continuous "
                f"full-time professional capability. My recent project {primary_proj} showcases my backend engineering focus."
            )
        else:
            body = (
                f"Thank you for getting back to me, {first_name}. Regarding your question, our approach in "
                f"{primary_proj} focused on deterministic idempotency keys to resolve state drift. "
                "I would be glad to elaborate on any specific trade-offs if helpful."
            )
        draft = f"Hi {first_name},\n\n{body}\n\nBest,\nHemeshakthi K M"
        next_action = "Awaiting recipient technical response"
        advanced_stage = "conversation"

    elif outcome == "share_portfolio":
        if payload.confirmed_attachment:
            proof = "github.com/hemeshakthi/traceguard-os"
            body = (
                f"Thanks for asking to see the project work, {first_name}. Here is my confirmed repository "
                f"for {primary_proj} ({proof}), which covers forensic event reconciliation. "
                "I have also attached my confirmed resume PDF for your review."
            )
        else:
            body = (
                f"Thanks for your interest in my project work, {first_name}. I would be delighted to share "
                f"the public repository for {primary_proj} and my verified resume if helpful for your review."
            )
        draft = f"Hi {first_name},\n\n{body}\n\nBest,\nHemeshakthi K M"
        next_action = "Follow up if no reply within 5 business days"
        advanced_stage = "conversation"

    elif outcome == "schedule_chat":
        body = (
            f"Thanks for the positive response, {first_name}! Would Tuesday at 2:00 PM AEST or "
            "Wednesday at 10:30 AM AEST suit your schedule for a quick 10-15 minute catch-up? "
            "I can also adapt to another time that works better on your end."
        )
        draft = f"Hi {first_name},\n\n{body}\n\nBest,\nHemeshakthi K M"
        next_action = "Hold proposed meeting slots in calendar"
        advanced_stage = "conversation"

    elif outcome == "discuss_referral":
        body = (
            f"Thank you very much for offering to refer my application, {first_name}. "
            "I have aligned my background in distributed systems and transaction integrity with "
            "the Backend Platform Engineer opening. Would you prefer my resume PDF or direct LinkedIn profile details?"
        )
        draft = f"Hi {first_name},\n\n{body}\n\nBest,\nHemeshakthi K M"
        next_action = "Provide role requisition details for referral"
        advanced_stage = "referral_discussion"

    elif outcome == "close_politely":
        body = (
            f"Thank you very much for taking the time to share your perspective, {first_name}. "
            "I appreciate your candour and wish you and the team all the best. Hope to stay connected."
        )
        draft = f"Hi {first_name},\n\n{body}\n\nKind regards,\nHemeshakthi K M"
        next_action = "Conversation closed gracefully"
        next_actor = "none"
        advanced_stage = "closed"

    else:
        draft = f"Hi {first_name},\n\nThank you for getting back to me. I appreciate your perspective.\n\nBest,\nHemeshakthi K M"
        advanced_stage = "conversation"

    return ReplyDraftOut(
        draft_text=draft,
        word_count=count_words(draft),
        detected_intent=intent,
        desired_outcome=outcome,
        claims_confirmed=payload.confirmed_attachment,
        evidence_used=proj_names,
        next_action=next_action,
        next_actor=next_actor,
        relationship_stage_advanced=advanced_stage
    )

def update_relationship_memory(
    db: Session,
    contact_id: str,
    user_id: str,
    analysis: Dict[str, Any],
    reply_text: str,
    sent_draft: Optional[str] = None
) -> Optional[Contact]:
    """
    Persists relationship memory fields into PostgreSQL for the contact.
    Enforces retention policy: compact summary default, full email body only with consent.
    """
    contact = db.query(Contact).filter(Contact.id == contact_id, Contact.user_id == user_id).first()
    if not contact:
        return None

    now = datetime.now(timezone.utc)
    contact.last_interaction_at = now
    contact.replied_at = now

    # Stage update
    intent = analysis.get("detected_intent")
    if intent == "do-not-contact":
        contact.stage = "do_not_contact"
        contact.do_not_contact = True
    elif intent == "decline":
        contact.stage = "closed"
    elif intent == "possible referral offer":
        contact.stage = "referral_discussion"
    else:
        contact.stage = "replied_user_confirmed"

    # Topics discussed
    current_topics = set(contact.topics_discussed or [])
    new_topics = analysis.get("topics_extracted", [])
    current_topics.update(new_topics)
    contact.topics_discussed = list(current_topics)

    # Commitments
    c_commits = list(contact.candidate_commitments or []) + analysis.get("candidate_commitments", [])
    r_commits = list(contact.recipient_commitments or []) + analysis.get("recipient_commitments", [])
    contact.candidate_commitments = list(set(c_commits))
    contact.recipient_commitments = list(set(r_commits))

    # Requests & next actor
    reqs = list(contact.recipient_requests or []) + analysis.get("requested_info", [])
    contact.recipient_requests = list(set(reqs))
    contact.pending_actor = analysis.get("next_actor", "candidate")
    contact.next_action = analysis.get("recommended_action")

    # Set follow up due date (e.g. 3 business days)
    if contact.pending_actor == "candidate":
        contact.next_action_due = now + timedelta(days=3)

    # Note history (compact summary by default)
    summary_note = f"Received reply ({intent}): '{analysis.get('exact_evidence_span', '')}'. Next action: {contact.next_action}"
    notes = list(contact.notes_history or [])
    notes.append({
        "id": f"note_{int(now.timestamp())}",
        "text": summary_note,
        "created_at": now.isoformat()
    })
    contact.notes_history = notes

    db.commit()
    db.refresh(contact)
    return contact
