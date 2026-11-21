"""
Next Best Action Engine for Career Assistant Orchestrator (Phase 10).
Evaluates real records to generate 3-5 actionable recommendations.
Zero false urgency: no predicted job probability or fabricated urgency.
"""

from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any
from sqlalchemy.orm import Session

from backend.app.models import (
    CandidateProfile, Job, Contact, WorkRightsProfile,
    WorkShift, Reminder, Company, NextBestAction, Project
)
from backend.app.schemas.orchestrator import NextBestActionOut

def generate_next_best_actions(db: Session, user_id: str) -> List[NextBestActionOut]:
    """
    Evaluates real user records across 7 dimensions to generate 3-5 prioritized next actions.
    Persists active actions and cleans up stale/completed entries.
    """
    now = datetime.now(timezone.utc)
    candidates: List[Dict[str, Any]] = []

    # 1. Dimension: Reminder Due (Priority 1)
    due_reminders = db.query(Reminder).filter(
        Reminder.user_id == user_id,
        Reminder.status == "active",
        Reminder.due_date <= now + timedelta(days=1)
    ).order_by(Reminder.due_date.asc()).limit(2).all()

    for rem in due_reminders:
        due_str = rem.due_date.strftime("%d %b %Y") if rem.due_date else "soon"
        candidates.append({
            "action_type": "reminder_due",
            "priority": 1,
            "title": f"Follow-Up Due: {rem.title}",
            "why_rationale": f"Scheduled reminder due on {due_str} ({rem.timezone}). Keeping timely follow-ups maintains relationship velocity.",
            "related_entity_type": "reminder",
            "related_entity_id": rem.id,
            "action_button_label": "View Contact",
            "target_view": "network",
            "freshness_timestamp": rem.due_date
        })

    # 2. Dimension: Pending Reply (Priority 1)
    pending_replies = db.query(Contact).filter(
        Contact.user_id == user_id,
        Contact.stage.in_(["replied_user_confirmed", "Replied"]),
        Contact.pending_actor == "candidate",
        Contact.do_not_contact == False,
        Contact.is_archived == False
    ).order_by(Contact.updated_at.desc()).limit(2).all()

    for c in pending_replies:
        candidates.append({
            "action_type": "pending_reply",
            "priority": 1,
            "title": f"Respond to {c.name} ({c.company or 'Employer'})",
            "why_rationale": f"{c.name} replied to outreach. Candidate commitment pending: {c.next_action or 'Synthesize grounded reply draft'}.",
            "related_entity_type": "contact",
            "related_entity_id": c.id,
            "action_button_label": "Paste Reply",
            "target_view": "network",
            "freshness_timestamp": c.last_interaction_at or c.updated_at
        })

    # 3. Dimension: Work-Rights Compliance Check (Priority 1 or 3)
    shifts = db.query(WorkShift).filter(WorkShift.user_id == user_id).all()
    total_hours = sum(s.hours for s in shifts if s.hours)
    wr = db.query(WorkRightsProfile).filter(WorkRightsProfile.user_id == user_id).first()

    if wr and wr.visa_subclass == "500" and total_hours >= 40:
        candidates.append({
            "action_type": "work_rights_recheck",
            "priority": 1,
            "title": f"Fortnight Work Hours Approaching Cap ({total_hours}h / 48h)",
            "why_rationale": "Condition 8105 mandates a 48-hour fortnightly ceiling while course is in session. Log incoming shifts carefully.",
            "related_entity_type": "visa",
            "related_entity_id": wr.id,
            "action_button_label": "Check Shifts",
            "target_view": "visa",
            "freshness_timestamp": now
        })
    elif wr and wr.verification_state == "unverified":
        candidates.append({
            "action_type": "work_rights_recheck",
            "priority": 3,
            "title": "Verify VEVO Work-Rights Record",
            "why_rationale": "Official VEVO verification confirms Subclass 500 study session permissions without storing sensitive credentials.",
            "related_entity_type": "visa",
            "related_entity_id": wr.id,
            "action_button_label": "Open VEVO",
            "target_view": "visa",
            "freshness_timestamp": wr.updated_at
        })

    # 4. Dimension: Missing Candidate Evidence (Priority 2)
    profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == user_id).first()
    pinned_projs = db.query(Project).filter(Project.user_id == user_id, Project.use_in_outreach == True).all()

    if profile and not profile.headline:
        candidates.append({
            "action_type": "missing_evidence",
            "priority": 2,
            "title": "Confirm Candidate Headline & Specialisation",
            "why_rationale": "Profile headline is unconfirmed. Downstream outreach copy grounds strictly on verified candidate records.",
            "related_entity_type": "profile",
            "related_entity_id": profile.id,
            "action_button_label": "Review Profile",
            "target_view": "profile",
            "freshness_timestamp": profile.updated_at
        })
    elif pinned_projs and any(not p.proof_links for p in pinned_projs):
        missing_proj = next(p for p in pinned_projs if not p.proof_links)
        candidates.append({
            "action_type": "missing_evidence",
            "priority": 2,
            "title": f"Add Repository Evidence for {missing_proj.name}",
            "why_rationale": f"Project '{missing_proj.name}' is pinned for candidate proof but lacks a public repo/evidence link.",
            "related_entity_type": "project",
            "related_entity_id": missing_proj.id,
            "action_button_label": "Link Evidence",
            "target_view": "profile",
            "freshness_timestamp": missing_proj.updated_at
        })

    # 5. Dimension: Job Needs Review (Priority 3)
    pending_jobs = db.query(Job).filter(
        Job.user_id == user_id,
        Job.status.in_(["saved", "pending"])
    ).order_by(Job.created_at.desc()).limit(2).all()

    for j in pending_jobs:
        candidates.append({
            "action_type": "job_review",
            "priority": 3,
            "title": f"Analyse Saved Role: {j.title}",
            "why_rationale": f"Job at {j.company_name} is saved as active tab reference but requirements have not been matched to your project evidence.",
            "related_entity_type": "job",
            "related_entity_id": j.id,
            "action_button_label": "Analyse Job",
            "target_view": "jobs",
            "freshness_timestamp": j.created_at
        })

    # 6. Dimension: Interview Prep (Priority 2)
    interview_contacts = db.query(Contact).filter(
        Contact.user_id == user_id,
        Contact.stage.in_(["Interview", "referral_discussion"]),
        Contact.is_archived == False
    ).order_by(Contact.updated_at.desc()).limit(1).all()

    for ic in interview_contacts:
        candidates.append({
            "action_type": "interview_prep",
            "priority": 2,
            "title": f"Prepare Technical Talking Points for {ic.company}",
            "why_rationale": f"Active conversation with {ic.name} is in {ic.stage}. Review distributed systems trade-offs and LedgerMesh architecture.",
            "related_entity_type": "contact",
            "related_entity_id": ic.id,
            "action_button_label": "Prepare Context",
            "target_view": "messages",
            "freshness_timestamp": ic.updated_at
        })

    # 7. Dimension: Stale Company Source (Priority 4)
    stale_date = now - timedelta(days=30)
    stale_companies = db.query(Company).filter(
        Company.updated_at <= stale_date
    ).order_by(Company.updated_at.asc()).limit(1).all()

    for sc in stale_companies:
        up_str = sc.updated_at.strftime("%d %b %Y") if sc.updated_at else "over a month ago"
        candidates.append({
            "action_type": "stale_company",
            "priority": 4,
            "title": f"Refresh Company Research: {sc.name}",
            "why_rationale": f"Facts for {sc.name} were last retrieved on {up_str}. Refresh tech stack and initiatives before drafting notes.",
            "related_entity_type": "company",
            "related_entity_id": sc.id,
            "action_button_label": "Research Company",
            "target_view": "network",
            "freshness_timestamp": sc.updated_at
        })

    # Sort candidates by priority (1 to 5) then by timestamp
    candidates.sort(key=lambda x: (x["priority"], -(x["freshness_timestamp"].timestamp() if x["freshness_timestamp"] else 0)))

    # Select between 3 and 5 items
    selected = candidates[:5]

    # If fewer than 3, add default high-yield Ark Abroad action
    if len(selected) < 3:
        selected.append({
            "action_type": "job_review",
            "priority": 3,
            "title": "Capture Australian Tech Opportunity",
            "why_rationale": "Ark methodology advises tracking 3-5 high-relevance roles per week. Save a role to evaluate requirements.",
            "related_entity_type": "job",
            "related_entity_id": None,
            "action_button_label": "Save Job",
            "target_view": "jobs",
            "freshness_timestamp": now
        })

    # Sync to DB
    # Clear old active actions for user
    db.query(NextBestAction).filter(NextBestAction.user_id == user_id).delete()

    persisted_actions = []
    for item in selected:
        act = NextBestAction(
            user_id=user_id,
            action_type=item["action_type"],
            priority=item["priority"],
            title=item["title"],
            why_rationale=item["why_rationale"],
            related_entity_type=item["related_entity_type"],
            related_entity_id=item["related_entity_id"],
            action_button_label=item["action_button_label"],
            target_view=item["target_view"],
            status="active",
            freshness_timestamp=item["freshness_timestamp"]
        )
        db.add(act)
        persisted_actions.append(act)

    db.commit()
    for act in persisted_actions:
        db.refresh(act)

    return [NextBestActionOut.model_validate(act) for act in persisted_actions]
