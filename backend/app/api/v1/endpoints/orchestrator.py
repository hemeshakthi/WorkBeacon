"""
API Endpoints for Career Assistant Orchestrator (Phase 10).
Provides intent classification, LangGraph workflow execution with checkpointing,
human approval review/resumption, and dynamic Next Best Actions.
"""

import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.dependencies import AuthenticatedUser, get_current_user
from backend.app.models import WorkflowRun, NextBestAction
from backend.app.schemas.orchestrator import (
    OrchestratorClassifyIn, OrchestratorClassifyOut,
    OrchestratorRunIn, OrchestratorRunOut,
    OrchestratorResumeIn, NextBestActionOut, NextBestActionUpdateIn
)
from backend.app.services.orchestrator.graph import (
    run_orchestrator_pipeline, OrchestratorState,
    node_load_user_context, node_classify_intent, node_check_readiness
)
from backend.app.services.orchestrator.next_best_actions import generate_next_best_actions

router = APIRouter()

@router.post("/orchestrator/classify", response_model=OrchestratorClassifyOut)
def classify_user_request(
    payload: OrchestratorClassifyIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Classifies intent and evaluates readiness.
    Loads candidate context snapshot and shared entity IDs without asking for confirmed fields.
    """
    state: OrchestratorState = {
        "user_id": current_user.id,
        "raw_query": payload.query,
        "shared_entity_ids": {
            k: v for k, v in {
                "job_id": payload.job_id,
                "contact_id": payload.contact_id,
                "company_name": payload.company_name
            }.items() if v
        },
        "completed_nodes": [],
        "tool_calls": []
    }

    # Run step 1: context load
    patch1 = node_load_user_context(state, db)
    state.update(patch1)

    # Run step 2: classification
    patch2 = node_classify_intent(state, db)
    state.update(patch2)

    # Run step 3: readiness check
    patch3 = node_check_readiness(state, db)
    state.update(patch3)

    return OrchestratorClassifyOut(
        intent=state.get("intent", "profile"),
        complexity=state.get("complexity", "multi_step"),
        readiness_passed=state.get("readiness_passed", True),
        blocker_question=state.get("blocker_question"),
        context_snapshot=state.get("context_snapshot", {}),
        shared_entity_ids=state.get("shared_entity_ids", {})
    )

@router.post("/orchestrator/run", response_model=OrchestratorRunOut)
def run_orchestrator_task(
    payload: OrchestratorRunIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Initiates an orchestrator workflow.
    Executes LangGraph nodes with state checkpointing and pauses at human approval checkpoints.
    """
    run_id = str(uuid.uuid4())
    thread_id = payload.thread_id or f"thread_{uuid.uuid4().hex[:8]}"

    shared_ids = {}
    if payload.job_id:
        shared_ids["job_id"] = payload.job_id
    if payload.contact_id:
        shared_ids["contact_id"] = payload.contact_id
    if payload.company_name:
        shared_ids["company_name"] = payload.company_name

    # Create initial DB record for checkpointing
    run_record = WorkflowRun(
        id=run_id,
        user_id=current_user.id,
        thread_id=thread_id,
        intent=payload.intent or "auto",
        complexity="multi_step",
        status="running",
        current_node="load_user_context",
        completed_nodes=[],
        state_snapshot={},
        shared_entity_ids=shared_ids,
        tool_calls=[]
    )
    db.add(run_record)
    db.commit()

    initial_state: OrchestratorState = {
        "user_id": current_user.id,
        "thread_id": thread_id,
        "run_id": run_id,
        "raw_query": payload.query,
        "intent": payload.intent or "auto",
        "shared_entity_ids": shared_ids,
        "blocker_answer": payload.blocker_answer,
        "force_node_failure": payload.force_node_failure,
        "completed_nodes": [],
        "tool_calls": []
    }

    try:
        final_state = run_orchestrator_pipeline(initial_state, db, run_record)
        return OrchestratorRunOut(
            run_id=run_id,
            thread_id=thread_id,
            intent=final_state.get("intent", "message"),
            complexity=final_state.get("complexity", "multi_step"),
            status=final_state.get("status", "completed"),
            current_node=run_record.current_node,
            completed_nodes=final_state.get("completed_nodes", []),
            blocker_question=final_state.get("blocker_question"),
            shared_entity_ids=final_state.get("shared_entity_ids", {}),
            context_snapshot=final_state.get("context_snapshot", {}),
            tool_calls=final_state.get("tool_calls", []),
            awaiting_approval=final_state.get("awaiting_approval", False),
            approval_payload_hash=final_state.get("approval_payload_hash"),
            draft_output=final_state.get("draft_output"),
            validation_passed=final_state.get("validation_passed", True),
            result_payload=final_state.get("result_payload", {}),
            error_message=final_state.get("error")
        )
    except Exception as e:
        db.refresh(run_record)
        return OrchestratorRunOut(
            run_id=run_id,
            thread_id=thread_id,
            intent=run_record.intent,
            complexity="multi_step",
            status="failed",
            current_node=run_record.current_node,
            completed_nodes=run_record.completed_nodes or [],
            blocker_question=None,
            shared_entity_ids=run_record.shared_entity_ids or {},
            context_snapshot={},
            tool_calls=run_record.tool_calls or [],
            awaiting_approval=False,
            result_payload={},
            error_message=str(e)
        )

@router.post("/orchestrator/resume", response_model=OrchestratorRunOut)
def resume_orchestrator_task(
    payload: OrchestratorResumeIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Resumes an interrupted or failed workflow from its saved state snapshot.
    Does NOT repeat already completed nodes.
    """
    run_record = db.query(WorkflowRun).filter(
        WorkflowRun.id == payload.run_id,
        WorkflowRun.user_id == current_user.id
    ).first()

    if not run_record:
        raise HTTPException(status_code=404, detail="Workflow run not found")

    snapshot = run_record.state_snapshot or {}
    completed_nodes = list(run_record.completed_nodes or [])

    resumed_state: OrchestratorState = {
        "user_id": current_user.id,
        "thread_id": run_record.thread_id,
        "run_id": run_record.id,
        "raw_query": "",
        "intent": run_record.intent,
        "complexity": run_record.complexity,
        "completed_nodes": completed_nodes,
        "shared_entity_ids": run_record.shared_entity_ids or {},
        "tool_calls": run_record.tool_calls or [],
        "draft_output": snapshot.get("draft_output"),
        "validation_passed": snapshot.get("validation_passed", True),
        "approval_status": payload.decision,
        "approval_actor": payload.actor,
        "approval_payload_hash": run_record.approval_payload_hash,
        "force_node_failure": None # Clear any previous forced failure
    }

    if payload.edited_payload:
        resumed_state["draft_output"] = payload.edited_payload

    if payload.decision == "approved":
        resumed_state["approval_status"] = "approved"
        resumed_state["awaiting_approval"] = False

    try:
        final_state = run_orchestrator_pipeline(resumed_state, db, run_record)
        return OrchestratorRunOut(
            run_id=run_record.id,
            thread_id=run_record.thread_id,
            intent=final_state.get("intent", "message"),
            complexity=final_state.get("complexity", "multi_step"),
            status=final_state.get("status", "completed"),
            current_node=run_record.current_node,
            completed_nodes=final_state.get("completed_nodes", []),
            blocker_question=final_state.get("blocker_question"),
            shared_entity_ids=final_state.get("shared_entity_ids", {}),
            context_snapshot=final_state.get("context_snapshot", {}),
            tool_calls=final_state.get("tool_calls", []),
            awaiting_approval=final_state.get("awaiting_approval", False),
            approval_payload_hash=final_state.get("approval_payload_hash"),
            draft_output=final_state.get("draft_output"),
            validation_passed=final_state.get("validation_passed", True),
            result_payload=final_state.get("result_payload", {}),
            error_message=final_state.get("error")
        )
    except Exception as e:
        db.refresh(run_record)
        return OrchestratorRunOut(
            run_id=run_record.id,
            thread_id=run_record.thread_id,
            intent=run_record.intent,
            complexity="multi_step",
            status="failed",
            current_node=run_record.current_node,
            completed_nodes=run_record.completed_nodes or [],
            shared_entity_ids=run_record.shared_entity_ids or {},
            tool_calls=run_record.tool_calls or [],
            awaiting_approval=False,
            result_payload={},
            error_message=str(e)
        )

@router.get("/orchestrator/runs/{run_id}", response_model=OrchestratorRunOut)
def get_workflow_run(
    run_id: str,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves current state of a workflow run."""
    run_record = db.query(WorkflowRun).filter(
        WorkflowRun.id == run_id,
        WorkflowRun.user_id == current_user.id
    ).first()

    if not run_record:
        raise HTTPException(status_code=404, detail="Workflow run not found")

    snapshot = run_record.state_snapshot or {}
    return OrchestratorRunOut(
        run_id=run_record.id,
        thread_id=run_record.thread_id,
        intent=run_record.intent,
        complexity=run_record.complexity,
        status=run_record.status,
        current_node=run_record.current_node,
        completed_nodes=run_record.completed_nodes or [],
        blocker_question=run_record.blocker_question,
        shared_entity_ids=run_record.shared_entity_ids or {},
        context_snapshot=snapshot.get("context_snapshot", {}),
        tool_calls=run_record.tool_calls or [],
        awaiting_approval=(run_record.status == "interrupted_awaiting_review"),
        approval_payload_hash=run_record.approval_payload_hash,
        draft_output=snapshot.get("draft_output"),
        validation_passed=snapshot.get("validation_passed", True),
        result_payload=run_record.result_payload or {},
        error_message=run_record.error_message
    )

@router.get("/orchestrator/next-best-actions", response_model=List[NextBestActionOut])
def get_next_best_actions(
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Evaluates real user records across 7 dimensions and returns 3-5 prioritized actionable recommendations.
    Zero false urgency.
    """
    return generate_next_best_actions(db, current_user.id)

@router.post("/orchestrator/next-best-actions/{action_id}/status")
def update_action_status(
    action_id: str,
    status_in: NextBestActionUpdateIn,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Updates status of a next best action (e.g. dismissed or completed)."""
    act = db.query(NextBestAction).filter(
        NextBestAction.id == action_id,
        NextBestAction.user_id == current_user.id
    ).first()

    if not act:
        raise HTTPException(status_code=404, detail="Action not found")

    act.status = status_in.status
    db.commit()
    return {"status": "updated", "action_id": act.id, "new_status": act.status}
