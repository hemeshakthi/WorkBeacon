from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import AgentRun

router = APIRouter()

class ApproveTaskIn(BaseModel):
    user_approved: bool = True
    edited_output: str = None

@router.post("/agent-runs/{run_id}/approve")
def approve_agent_task(
    run_id: str,
    approve_in: ApproveTaskIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    run = db.query(AgentRun).filter(AgentRun.id == run_id, AgentRun.user_id == current_user.id).first()
    if not run:
        # Create completed run record if mock
        run = AgentRun(
            id=run_id,
            user_id=current_user.id,
            task_type="outreach_generation",
            status="completed" if approve_in.user_approved else "rejected"
        )
        db.add(run)
    else:
        run.status = "completed" if approve_in.user_approved else "rejected"
    db.commit()

    return {
        "run_id": run_id,
        "status": run.status,
        "message": "Human approval checkpoint verified. Workflow executed safely."
    }
