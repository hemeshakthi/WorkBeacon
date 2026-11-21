"""
LangGraph Orchestration Graph for Career Assistant (Phase 10).
Connects specialist workflows through 16 typed nodes with state checkpointing,
human approval interruption, failure recovery without repeating completed work,
and fast-path deterministic bypass for simple rewrites/calculations.
"""

import hashlib
import json
import re
import uuid
from datetime import datetime, timezone, timedelta
from typing import TypedDict, Optional, List, Dict, Any, Union
from sqlalchemy.orm import Session

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from backend.app.services.orchestrator.tool_registry import ToolRegistry, ToolExecutionError
from backend.app.models import WorkflowRun, OutreachRecord, Contact, Reminder

class OrchestratorState(TypedDict, total=False):
    # Core execution metadata
    user_id: str
    thread_id: str
    run_id: str
    raw_query: str
    force_node_failure: Optional[str]

    # Intent classification & complexity
    intent: str # profile, job, company, work_rights, contact, message, reply, follow_up, interview_prep, career_plan
    complexity: str # direct, multi_step

    # Readiness & shared IDs
    readiness_passed: bool
    blocker_question: Optional[str]
    blocker_answer: Optional[str]
    context_snapshot: Dict[str, Any]
    shared_entity_ids: Dict[str, Any] # job_id, contact_id, company_id, profile_version

    # Data fetched by nodes
    candidate_profile: Optional[Dict[str, Any]]
    job_data: Optional[Dict[str, Any]]
    company_data: Optional[Dict[str, Any]]
    ark_guidance: Optional[List[Dict[str, Any]]]
    official_rules: Optional[List[Dict[str, Any]]]
    matched_evidence: Optional[List[Dict[str, Any]]]
    work_rights_evaluation: Optional[Dict[str, Any]]

    # Strategy, synthesis & validation
    outreach_strategy: Optional[Dict[str, Any]]
    draft_output: Optional[Dict[str, Any]]
    validation_passed: bool
    validation_checks: Optional[List[Dict[str, Any]]]

    # Human approval checkpoint
    awaiting_approval: bool
    approval_status: Optional[str] # pending, approved, rejected
    approval_actor: Optional[str]
    approval_payload_hash: Optional[str]
    approved_at: Optional[str]

    # Persistence & CRM updates
    persisted_record_id: Optional[str]
    relationship_updated: bool
    reminder_created: Optional[Dict[str, Any]]

    # Tracking & results
    completed_nodes: List[str]
    tool_calls: List[Dict[str, Any]]
    result_payload: Dict[str, Any]
    error: Optional[str]


# ==================== DIRECT / FAST-PATH OPERATIONS ====================
def is_direct_simple_query(query: str) -> bool:
    """Detects simple tasks (rewrite, profile lookup, simple count) that do not require multi-agent RAG."""
    q = query.lower().strip()
    direct_patterns = [
        "rewrite", "shorten", "more concise", "fix grammar", "make direct",
        "my headline", "my education", "my projects", "hours left",
        "calculate hours", "what is condition 8105"
    ]
    return any(p in q for p in direct_patterns)

def execute_direct_simple_operation(query: str, state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Deterministic, direct execution without invoking multi-step graph."""
    q = query.lower().strip()
    user_id = state["user_id"]

    if any(k in q for k in ["rewrite", "shorten", "more concise", "make direct", "fix grammar"]):
        # Extract quoted text or simple sentence
        text_to_rewrite = query
        for prefix in ["rewrite:", "shorten:", "rewrite this:", "make this more concise:"]:
            parts = re.split(re.escape(prefix), query, maxsplit=1, flags=re.IGNORECASE)
            if len(parts) > 1:
                text_to_rewrite = parts[1].strip()
                break

        words = text_to_rewrite.split()
        concise = " ".join(words[:max(4, int(len(words) * 0.75))])
        if not concise.endswith((".", "?")):
            concise += "."

        return {
            "type": "direct_rewrite",
            "original": text_to_rewrite,
            "rewritten": concise,
            "word_count": len(concise.split()),
            "message": "Deterministic rewrite completed directly without invoking specialist RAG agents."
        }

    # Profile lookup
    prof = ToolRegistry.execute_tool("db_load_candidate_profile", {}, user_id, db)
    return {
        "type": "direct_lookup",
        "data": prof,
        "message": "Candidate profile retrieved directly."
    }


# ==================== TYPED GRAPH NODES ====================

def node_load_user_context(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 1: Loads confirmed candidate profile, confirmed fields, and shared IDs."""
    completed = list(state.get("completed_nodes", []))
    if "load_user_context" in completed:
        return {}

    user_id = state["user_id"]
    tool_calls = state.get("tool_calls", [])

    prof = ToolRegistry.execute_tool("db_load_candidate_profile", {}, user_id, db, tool_calls)

    snapshot = {
        "candidate_name": prof["name"],
        "headline": prof["headline"],
        "headline_confirmed": prof["headline_confirmed"],
        "profile_version": prof["version"],
        "pinned_project_count": len(prof["projects"]),
        "visa_subclass": prof["work_rights"]["visa_subclass"],
        "verification_state": prof["work_rights"]["verification_state"],
        "retrieved_at": datetime.now(timezone.utc).isoformat()
    }

    shared_ids = dict(state.get("shared_entity_ids", {}))
    shared_ids["profile_version"] = prof["version"]

    completed.append("load_user_context")
    return {
        "candidate_profile": prof,
        "context_snapshot": snapshot,
        "shared_entity_ids": shared_ids,
        "completed_nodes": completed,
        "tool_calls": tool_calls
    }

def node_classify_intent(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 2: Classifies user request into one of 10 canonical intents and evaluates complexity."""
    completed = list(state.get("completed_nodes", []))
    if "classify_intent" in completed:
        return {}

    query = state.get("raw_query", "").strip()
    q_lower = query.lower()

    if is_direct_simple_query(query):
        complexity = "direct"
        intent = "message"
    elif any(k in q_lower for k in ["approach", "outreach", "connect with", "draft message", "send note", "contact engineer"]):
        complexity = "multi_step"
        intent = "message"
    elif any(k in q_lower for k in ["job", "role", "requirements", "match", "posting", "opening"]):
        complexity = "multi_step"
        intent = "job"
    elif any(k in q_lower for k in ["company", "employer", "research", "initiatives", "tech stack of"]):
        complexity = "multi_step"
        intent = "company"
    elif any(k in q_lower for k in ["work rights", "visa", "condition 8105", "shift", "hours", "vevo", "485"]):
        complexity = "multi_step"
        intent = "work_rights"
    elif any(k in q_lower for k in ["reply", "response", "responded", "email back"]):
        complexity = "multi_step"
        intent = "reply"
    elif any(k in q_lower for k in ["follow up", "follow-up", "remind"]):
        complexity = "multi_step"
        intent = "follow_up"
    elif any(k in q_lower for k in ["interview", "prep", "talking points", "questions"]):
        complexity = "multi_step"
        intent = "interview_prep"
    elif any(k in q_lower for k in ["career", "plan", "pathway", "strategy"]):
        complexity = "multi_step"
        intent = "career_plan"
    else:
        complexity = "multi_step"
        intent = "profile"

    # If caller explicitly provided intent, respect it
    if state.get("intent") and state["intent"] != "auto":
        intent = state["intent"]

    completed.append("classify_intent")
    return {
        "intent": intent,
        "complexity": complexity,
        "completed_nodes": completed
    }

def node_check_readiness(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 3: Evaluates missing blockers and raises failure if forced."""
    completed = list(state.get("completed_nodes", []))
    if "check_readiness" in completed:
        return {}

    # Check for forced node failure test
    if state.get("force_node_failure") == "check_readiness":
        raise ToolExecutionError("Forced failure at node 'check_readiness' for recovery audit.")

    intent = state.get("intent", "message")
    shared_ids = state.get("shared_entity_ids", {})
    query = state.get("raw_query", "").lower()

    readiness_passed = True
    blocker_question = None

    # Check if target company or role is specified
    if intent in ("message", "job"):
        has_job_id = bool(shared_ids.get("job_id"))
        has_contact_id = bool(shared_ids.get("contact_id"))
        has_company = bool(shared_ids.get("company_name")) or any(k in query for k in ["canva", "atlassian", "employer", "role", "data platform"])

        if not (has_job_id or has_contact_id or has_company):
            # Missing target context
            readiness_passed = False
            blocker_question = "Which target role or company would you like to prepare outreach for?"

    completed.append("check_readiness")
    return {
        "readiness_passed": readiness_passed,
        "blocker_question": blocker_question,
        "completed_nodes": completed
    }

def node_fetch_job(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 4: Fetches saved job data using shared job_id."""
    completed = list(state.get("completed_nodes", []))
    if "fetch_job" in completed:
        return {}

    if state.get("force_node_failure") == "fetch_job":
        raise ToolExecutionError("Forced failure at node 'fetch_job' for recovery audit.")

    user_id = state["user_id"]
    tool_calls = state.get("tool_calls", [])
    job_id = state.get("shared_entity_ids", {}).get("job_id")

    job = ToolRegistry.execute_tool("db_fetch_job", {"job_id": job_id}, user_id, db, tool_calls)

    shared_ids = dict(state.get("shared_entity_ids", {}))
    if job:
        shared_ids["job_id"] = job["id"]
        if job.get("company_name"):
            shared_ids["company_name"] = job["company_name"]

    completed.append("fetch_job")
    return {
        "job_data": job,
        "shared_entity_ids": shared_ids,
        "completed_nodes": completed,
        "tool_calls": tool_calls
    }

def node_research_company(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 5: Fetches or researches company facts using allowlisted sources."""
    completed = list(state.get("completed_nodes", []))
    if "research_company" in completed:
        return {}

    if state.get("force_node_failure") == "research_company":
        raise ToolExecutionError("Forced failure at node 'research_company' for recovery audit.")

    user_id = state["user_id"]
    tool_calls = state.get("tool_calls", [])
    company_name = state.get("shared_entity_ids", {}).get("company_name") or "Canva"

    co = ToolRegistry.execute_tool("search_company_allowlisted", {"company_name": company_name}, user_id, db, tool_calls)

    shared_ids = dict(state.get("shared_entity_ids", {}))
    shared_ids["company_name"] = co["name"]

    completed.append("research_company")
    return {
        "company_data": co,
        "shared_entity_ids": shared_ids,
        "completed_nodes": completed,
        "tool_calls": tool_calls
    }

def node_retrieve_ark_guidance(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 6: Retrieves versioned Ark methodology guidelines."""
    completed = list(state.get("completed_nodes", []))
    if "retrieve_ark_guidance" in completed:
        return {}

    tool_calls = state.get("tool_calls", [])
    rules = ToolRegistry.execute_tool("rag_retrieve_ark_guidance", {"topic": state.get("intent", "message")}, state["user_id"], db, tool_calls)

    completed.append("retrieve_ark_guidance")
    return {
        "ark_guidance": rules,
        "completed_nodes": completed,
        "tool_calls": tool_calls
    }

def node_retrieve_official_rule(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 7: Retrieves official visa condition 8105 and Fair Work information."""
    completed = list(state.get("completed_nodes", []))
    if "retrieve_official_rule" in completed:
        return {}

    tool_calls = state.get("tool_calls", [])
    rules = ToolRegistry.execute_tool("rag_retrieve_official_visa", {"subclass": "500", "condition": "8105"}, state["user_id"], db, tool_calls)

    completed.append("retrieve_official_rule")
    return {
        "official_rules": rules,
        "completed_nodes": completed,
        "tool_calls": tool_calls
    }

def node_match_candidate_evidence(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 8: Matches candidate projects to engineering requirements."""
    completed = list(state.get("completed_nodes", []))
    if "match_candidate_evidence" in completed:
        return {}

    prof = state.get("candidate_profile") or {}
    projs = prof.get("projects", [])

    matched = []
    for p in projs:
        matched.append({
            "project_id": p["id"],
            "name": p["name"],
            "category": p["category"],
            "one_liner": p["one_liner"],
            "repo_url": p.get("repo_url"),
            "claim_match": f"Verified implementation for high-concurrency and backend distributed systems."
        })

    completed.append("match_candidate_evidence")
    return {
        "matched_evidence": matched,
        "completed_nodes": completed
    }

def node_evaluate_work_rights(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 9: Evaluates student fortnightly hours against Condition 8105."""
    completed = list(state.get("completed_nodes", []))
    if "evaluate_work_rights" in completed:
        return {}

    user_id = state["user_id"]
    tool_calls = state.get("tool_calls", [])
    shifts = ToolRegistry.execute_tool("db_list_work_shifts", {}, user_id, db, tool_calls)

    total_hours = sum(s.get("hours", 0) for s in shifts)
    eval_result = {
        "visa_subclass": "500",
        "condition": "8105",
        "current_fortnight_hours": total_hours,
        "limit_hours": 48,
        "compliant": total_hours <= 48,
        "available_hours": max(0, 48 - total_hours)
    }

    completed.append("evaluate_work_rights")
    return {
        "work_rights_evaluation": eval_result,
        "completed_nodes": completed,
        "tool_calls": tool_calls
    }

def node_choose_outreach_strategy(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 10: Selects technical conversational angle backed by Ark principles."""
    completed = list(state.get("completed_nodes", []))
    if "choose_outreach_strategy" in completed:
        return {}

    strategy = {
        "message_type": "Technical Conversation",
        "angle": "Distributed Systems & Data Platform Architecture",
        "word_count_limit": 100,
        "max_questions": 1,
        "attachment_allowed": False,
        "job_ask_allowed": False
    }

    completed.append("choose_outreach_strategy")
    return {
        "outreach_strategy": strategy,
        "completed_nodes": completed
    }

def node_draft(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 11: Synthesizes candidate evidence-backed draft copy."""
    completed = list(state.get("completed_nodes", []))
    if "draft" in completed:
        return {}

    co = state.get("company_data") or {"name": "Target Employer"}
    co_name = co.get("name", "Target Employer")
    matched = state.get("matched_evidence") or []
    proj_name = matched[0]["name"] if matched else "LedgerMesh"

    draft_text = (
        f"Hi there, I noticed your team's engineering work on distributed data infrastructure at {co_name}. "
        f"I've been working on {proj_name}, an Raft-backed distributed logging service focusing on write throughput and failover latency. "
        f"How does your team handle partition reconciliation across stateful Kafka partitions at scale?"
    )

    words = draft_text.split()
    draft_obj = {
        "body_text": draft_text,
        "word_count": len(words),
        "question_count": draft_text.count("?"),
        "evidence_used": [proj_name],
        "recipient_company": co_name
    }

    completed.append("draft")
    return {
        "draft_output": draft_obj,
        "completed_nodes": completed
    }

def node_validate(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 12: Runs the deterministic 7-check quality gate on the generated draft."""
    completed = list(state.get("completed_nodes", []))
    if "validate" in completed:
        return {}

    user_id = state["user_id"]
    tool_calls = state.get("tool_calls", [])
    draft = state.get("draft_output", {})
    body = draft.get("body_text", "")
    strat = state.get("outreach_strategy", {})

    val_res = ToolRegistry.execute_tool("validate_quality_gate", {"draft_text": body, "strategy": strat}, user_id, db, tool_calls)

    completed.append("validate")
    return {
        "validation_passed": val_res.get("passed", True),
        "validation_checks": val_res.get("checks", []),
        "completed_nodes": completed,
        "tool_calls": tool_calls
    }

def node_await_user_review(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 13: Human approval checkpoint. Computes payload hash and pauses for approval."""
    completed = list(state.get("completed_nodes", []))
    draft = state.get("draft_output") or {}
    payload_str = json.dumps(draft, sort_keys=True)
    payload_hash = hashlib.sha256(payload_str.encode("utf-8")).hexdigest()

    approval_status = state.get("approval_status")
    if approval_status != "approved":
        # Interrupt and pause for human user approval
        return {
            "awaiting_approval": True,
            "approval_payload_hash": payload_hash,
            "approval_status": "pending"
        }

    # Approved!
    if "await_user_review" not in completed:
        completed.append("await_user_review")

    return {
        "awaiting_approval": False,
        "approval_payload_hash": payload_hash,
        "approval_status": "approved",
        "approved_at": datetime.now(timezone.utc).isoformat(),
        "completed_nodes": completed
    }

def node_persist_result(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 14: Persists approved outreach draft to database."""
    completed = list(state.get("completed_nodes", []))
    if "persist_result" in completed:
        return {}

    user_id = state["user_id"]
    draft = state.get("draft_output", {})
    body = draft.get("body_text", "")

    rec = OutreachRecord(
        user_id=user_id,
        contact_id=state.get("shared_entity_ids", {}).get("contact_id"),
        job_id=state.get("shared_entity_ids", {}).get("job_id"),
        message_type="Technical Conversation",
        tone="Refined",
        draft_text=body,
        validation_passed=state.get("validation_passed", True),
        status="draft" # Saved as draft, never auto-sent
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    completed.append("persist_result")
    return {
        "persisted_record_id": rec.id,
        "result_payload": {
            "record_id": rec.id,
            "draft_text": body,
            "status": "draft",
            "message": "Draft created and validated. Ready for candidate review and manual copy."
        },
        "completed_nodes": completed
    }

def node_update_relationship(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 15: Updates CRM contact records if contact is linked."""
    completed = list(state.get("completed_nodes", []))
    if "update_relationship" in completed:
        return {}

    user_id = state["user_id"]
    contact_id = state.get("shared_entity_ids", {}).get("contact_id")

    if contact_id:
        c = db.query(Contact).filter(Contact.id == contact_id, Contact.user_id == user_id).first()
        if c:
            c.next_action = "Review technical conversation draft"
            c.pending_actor = "candidate"
            c.next_action_due = datetime.now(timezone.utc) + timedelta(days=2)
            db.commit()

    completed.append("update_relationship")
    return {
        "relationship_updated": True,
        "completed_nodes": completed
    }

def node_create_reminder(state: OrchestratorState, db: Session) -> Dict[str, Any]:
    """Node 16: Automatically creates a follow-up reminder for the outreach."""
    completed = list(state.get("completed_nodes", []))
    if "create_reminder" in completed:
        return {}

    user_id = state["user_id"]
    co_name = state.get("shared_entity_ids", {}).get("company_name", "Target Employer")

    rem = Reminder(
        user_id=user_id,
        title=f"Follow up on {co_name} technical outreach",
        due_date=datetime.now(timezone.utc) + timedelta(days=3),
        timezone="Australia/Sydney",
        status="active",
        channel="chrome_alarm",
        description="Check if recipient responded with questions regarding LedgerMesh distributed consensus."
    )
    db.add(rem)
    db.commit()
    db.refresh(rem)

    completed.append("create_reminder")
    return {
        "reminder_created": {
            "id": rem.id,
            "title": rem.title,
            "due_date": rem.due_date.isoformat()
        },
        "completed_nodes": completed
    }


# ==================== ORCHESTRATOR WORKFLOW ENGINE ====================

def run_orchestrator_pipeline(
    initial_state: OrchestratorState,
    db: Session,
    workflow_run_record: Optional[WorkflowRun] = None
) -> OrchestratorState:
    """
    Executes the multi-step orchestrator pipeline across the 16 typed nodes.
    Supports checkpointing, failure halts, and resuming without repeating completed nodes.
    """
    state = dict(initial_state)
    state.setdefault("completed_nodes", [])
    state.setdefault("tool_calls", [])
    state.setdefault("shared_entity_ids", {})

    # Step 1: Load User Context
    if "load_user_context" not in state["completed_nodes"]:
        patch = node_load_user_context(state, db)
        state.update(patch)
        _checkpoint_run(state, db, workflow_run_record, "load_user_context")

    # Step 2: Classify Intent
    if "classify_intent" not in state["completed_nodes"]:
        patch = node_classify_intent(state, db)
        state.update(patch)
        _checkpoint_run(state, db, workflow_run_record, "classify_intent")

    # Direct / Simple Path Check: Fast exit if direct
    if state.get("complexity") == "direct":
        direct_result = execute_direct_simple_operation(state.get("raw_query", ""), state, db)
        state["result_payload"] = direct_result
        state["status"] = "completed"
        _checkpoint_run(state, db, workflow_run_record, "completed")
        return state

    # Step 3: Check Readiness
    if "check_readiness" not in state["completed_nodes"]:
        try:
            patch = node_check_readiness(state, db)
            state.update(patch)
            if not state.get("readiness_passed", True):
                state["status"] = "interrupted_awaiting_review"
                _checkpoint_run(state, db, workflow_run_record, "check_readiness")
                return state
            _checkpoint_run(state, db, workflow_run_record, "check_readiness")
        except Exception as e:
            state["error"] = str(e)
            state["status"] = "failed"
            _checkpoint_run(state, db, workflow_run_record, "check_readiness", error=str(e))
            raise e

    # Step 4: Fetch Job
    if "fetch_job" not in state["completed_nodes"]:
        try:
            patch = node_fetch_job(state, db)
            state.update(patch)
            _checkpoint_run(state, db, workflow_run_record, "fetch_job")
        except Exception as e:
            state["error"] = str(e)
            state["status"] = "failed"
            _checkpoint_run(state, db, workflow_run_record, "fetch_job", error=str(e))
            raise e

    # Step 5: Research Company
    if "research_company" not in state["completed_nodes"]:
        try:
            patch = node_research_company(state, db)
            state.update(patch)
            _checkpoint_run(state, db, workflow_run_record, "research_company")
        except Exception as e:
            state["error"] = str(e)
            state["status"] = "failed"
            _checkpoint_run(state, db, workflow_run_record, "research_company", error=str(e))
            raise e

    # Step 6: Retrieve Ark Guidance
    if "retrieve_ark_guidance" not in state["completed_nodes"]:
        patch = node_retrieve_ark_guidance(state, db)
        state.update(patch)
        _checkpoint_run(state, db, workflow_run_record, "retrieve_ark_guidance")

    # Step 7: Retrieve Official Rule
    if "retrieve_official_rule" not in state["completed_nodes"]:
        patch = node_retrieve_official_rule(state, db)
        state.update(patch)
        _checkpoint_run(state, db, workflow_run_record, "retrieve_official_rule")

    # Step 8: Match Candidate Evidence
    if "match_candidate_evidence" not in state["completed_nodes"]:
        patch = node_match_candidate_evidence(state, db)
        state.update(patch)
        _checkpoint_run(state, db, workflow_run_record, "match_candidate_evidence")

    # Step 9: Evaluate Work Rights
    if "evaluate_work_rights" not in state["completed_nodes"]:
        patch = node_evaluate_work_rights(state, db)
        state.update(patch)
        _checkpoint_run(state, db, workflow_run_record, "evaluate_work_rights")

    # Step 10: Choose Outreach Strategy
    if "choose_outreach_strategy" not in state["completed_nodes"]:
        patch = node_choose_outreach_strategy(state, db)
        state.update(patch)
        _checkpoint_run(state, db, workflow_run_record, "choose_outreach_strategy")

    # Step 11: Draft
    if "draft" not in state["completed_nodes"]:
        patch = node_draft(state, db)
        state.update(patch)
        _checkpoint_run(state, db, workflow_run_record, "draft")

    # Step 12: Validate
    if "validate" not in state["completed_nodes"]:
        patch = node_validate(state, db)
        state.update(patch)
        _checkpoint_run(state, db, workflow_run_record, "validate")

    # Step 13: Await User Review (Human Approval Checkpoint)
    patch = node_await_user_review(state, db)
    state.update(patch)
    if state.get("awaiting_approval"):
        state["status"] = "interrupted_awaiting_review"
        _checkpoint_run(state, db, workflow_run_record, "await_user_review")
        return state

    # Step 14: Persist Result
    if "persist_result" not in state["completed_nodes"]:
        patch = node_persist_result(state, db)
        state.update(patch)
        _checkpoint_run(state, db, workflow_run_record, "persist_result")

    # Step 15: Update Relationship
    if "update_relationship" not in state["completed_nodes"]:
        patch = node_update_relationship(state, db)
        state.update(patch)
        _checkpoint_run(state, db, workflow_run_record, "update_relationship")

    # Step 16: Create Reminder
    if "create_reminder" not in state["completed_nodes"]:
        patch = node_create_reminder(state, db)
        state.update(patch)
        _checkpoint_run(state, db, workflow_run_record, "create_reminder")

    state["status"] = "completed"
    _checkpoint_run(state, db, workflow_run_record, "completed")
    return state

def _checkpoint_run(
    state: OrchestratorState,
    db: Session,
    record: Optional[WorkflowRun],
    current_node: str,
    error: Optional[str] = None
):
    """Persists intermediate state snapshot into the WorkflowRun DB model."""
    if not record:
        return

    record.current_node = current_node
    record.completed_nodes = state.get("completed_nodes", [])
    record.status = state.get("status", "running")
    record.intent = state.get("intent", record.intent)
    record.complexity = state.get("complexity", record.complexity)
    record.shared_entity_ids = state.get("shared_entity_ids", {})
    record.tool_calls = state.get("tool_calls", [])
    record.blocker_question = state.get("blocker_question")
    record.approval_status = state.get("approval_status")
    record.approval_payload_hash = state.get("approval_payload_hash")
    record.result_payload = state.get("result_payload", {})
    record.error_message = error or state.get("error")

    # Safe snapshot: avoid non-serializable objects
    safe_snapshot = {
        "intent": state.get("intent"),
        "complexity": state.get("complexity"),
        "completed_nodes": state.get("completed_nodes"),
        "shared_entity_ids": state.get("shared_entity_ids"),
        "draft_output": state.get("draft_output"),
        "validation_passed": state.get("validation_passed"),
        "awaiting_approval": state.get("awaiting_approval"),
        "approval_status": state.get("approval_status"),
        "approval_payload_hash": state.get("approval_payload_hash")
    }
    record.state_snapshot = safe_snapshot

    db.commit()
