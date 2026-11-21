from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import Contact, WorkRightsProfile
from backend.app.schemas.action import TodayActionsOut, ActionCardOut

router = APIRouter()

@router.get("/today/actions", response_model=TodayActionsOut)
def get_today_actions(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    contacts_count = db.query(Contact).filter(Contact.user_id == current_user.id).count()
    wr = db.query(WorkRightsProfile).filter(WorkRightsProfile.user_id == current_user.id).first()
    verification_state = wr.verification_state if wr else "unverified"

    cards = [
        ActionCardOut(
            id="act-1",
            priority=1,
            category="Relationship Follow-up",
            title="Follow up with Sarah Chen (Atlassian)",
            description="Last contacted 2 days ago regarding cloud infrastructure & distributed systems. Prepare TraceGuard OS project summary.",
            target_route="/outreach",
            target_id="contact-sarah",
            reason="Maintains conversation velocity before thread goes cold."
        ),
        ActionCardOut(
            id="act-2",
            priority=2,
            category="Work Rights Compliance",
            title="Condition 8105 Fortnight Work-Hour Review",
            description="You have logged 26 hours in current Monday-starting fortnight. Cap is 48 hours while in session.",
            target_route="/work-rights",
            target_id=None,
            reason="Prevents inadvertent student visa condition breach across multiple employers."
        ),
        ActionCardOut(
            id="act-3",
            priority=3,
            category="Opportunity Evidence Match",
            title="Canva Backend Role Evidence Gap",
            description="Role requires high-concurrency Java/Kafka experience. LedgerMesh project provides verified proof for 5 of 6 requirements.",
            target_route="/jobs",
            target_id=None,
            reason="Aligns verified project proof before initiating team outreach."
        )
    ]

    return TodayActionsOut(
        readiness_state="Ready (Profile and projects confirmed)",
        work_rights_verification=verification_state,
        cards=cards
    )
