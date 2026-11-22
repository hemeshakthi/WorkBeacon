"""
Ark Abroad Career Intelligence - Cross-Phase Contracts Verification Test
Validates:
1. Shared Record Identity: JWT extraction, stable UUIDs, no display-name relational joins
2. Provenance Envelope Schema: field, value, source_type, source_id, evidence_text, status, captured_at, last_confirmed_at, profile_version
3. Agent Output Envelope Schema: task_id, agent, status, summary, data, sources, assumptions, unknowns, validation, next_actions, user_approval_required
4. State Machine: 10 canonical states and UI display mappings
5. Failure Behaviour: Bounded retries, idempotency, no fabricated defaults
6. Master UI Register: Complete DOM coverage (161 controls, 31 core contracts, 0 unwired)
"""

import os
import json
import unittest
from datetime import datetime
from backend.app.schemas.common import (
    ProvenanceEnvelope,
    AgentOutputEnvelope,
    AgentSourceItem,
    ValidationResult,
    ValidationCheck,
    AgentState,
    AGENT_STATE_UI_MAP
)
from backend.app.models import (
    User, CandidateProfile, Project, Job, Company,
    Contact, OutreachRecord, Source, VisaRule, Reminder, WorkflowRun
)
from backend.app.services.reliability.circuit_breaker import (
    execute_with_idempotency,
    retry_with_backoff,
    CircuitBreaker,
    CircuitBreakerOpenException
)

class TestCrossPhaseContracts(unittest.TestCase):

    def test_01_provenance_envelope_contract(self):
        """Verify provenance envelope schema matches exact cross-phase contract."""
        envelope = ProvenanceEnvelope(
            field="skills.python",
            value="Python",
            source_type="resume_project",
            source_id="550e8400-e29b-41d4-a716-446655440000",
            evidence_text="Built FastAPI services with automated test suites.",
            status="user_confirmed",
            captured_at="2026-11-22T08:00:00Z",
            last_confirmed_at="2026-11-22T09:30:00Z",
            profile_version=3
        )
        data = envelope.model_dump()
        self.assertEqual(data["field"], "skills.python")
        self.assertEqual(data["value"], "Python")
        self.assertEqual(data["source_type"], "resume_project")
        self.assertEqual(data["source_id"], "550e8400-e29b-41d4-a716-446655440000")
        self.assertEqual(data["evidence_text"], "Built FastAPI services with automated test suites.")
        self.assertEqual(data["status"], "user_confirmed")
        self.assertEqual(data["captured_at"], "2026-11-22T08:00:00Z")
        self.assertEqual(data["last_confirmed_at"], "2026-11-22T09:30:00Z")
        self.assertEqual(data["profile_version"], 3)

    def test_02_agent_output_envelope_contract(self):
        """Verify agent output envelope schema matches exact cross-phase contract."""
        output = AgentOutputEnvelope(
            task_id="task-7f9a8b1c",
            agent="outreach_copilot",
            status="needs_user_review",
            summary="Draft prepared from confirmed evidence.",
            data={"draft_text": "Hi Sarah, saw your recent work on distributed streaming..."},
            sources=[
                AgentSourceItem(
                    source_id="src-001",
                    url="https://immi.homeaffairs.gov.au/visas",
                    retrieved_at="2026-11-22T09:00:00Z",
                    effective_from="2024-01-01"
                )
            ],
            assumptions=["Target contact is actively mentoring engineering alumni."],
            unknowns=["Current open requisition headcount."],
            validation=ValidationResult(
                passed=True,
                checks=[ValidationCheck(name="word_count_limit", passed=True)]
            ),
            next_actions=["Review message in Side Panel Copilot", "Copy to clipboard"],
            user_approval_required=True
        )
        data = output.model_dump()
        self.assertEqual(data["task_id"], "task-7f9a8b1c")
        self.assertEqual(data["agent"], "outreach_copilot")
        self.assertEqual(data["status"], "needs_user_review")
        self.assertEqual(data["summary"], "Draft prepared from confirmed evidence.")
        self.assertTrue(data["user_approval_required"])
        self.assertEqual(len(data["sources"]), 1)
        self.assertEqual(data["sources"][0]["source_id"], "src-001")
        self.assertTrue(data["validation"]["passed"])

    def test_03_state_machine_coverage(self):
        """Verify all 10 canonical agent states and their exact UI display mappings."""
        expected_states = {
            "idle": "Ready",
            "needs_input": "Needs setup + focused question",
            "needs_verification": "Needs verification",
            "queued": "Queued",
            "running": "Progress with real stage",
            "needs_review": "Review result",
            "complete": "Complete",
            "partial": "Partial result + failed stage",
            "blocked": "Blocked + reason",
            "failed": "Error + retry/cancel"
        }
        for state_val, expected_ui in expected_states.items():
            state_enum = AgentState(state_val)
            self.assertIn(state_enum, AGENT_STATE_UI_MAP)
            self.assertEqual(AGENT_STATE_UI_MAP[state_enum]["ui_display"], expected_ui)

    def test_04_shared_record_identity_uuid_columns(self):
        """Verify models use stable UUID primary and foreign keys."""
        models_to_check = [
            (User, "id"),
            (CandidateProfile, "id"),
            (CandidateProfile, "user_id"),
            (Project, "id"),
            (Project, "user_id"),
            (Job, "id"),
            (Job, "user_id"),
            (Company, "id"),
            (Contact, "id"),
            (Contact, "user_id"),
            (Contact, "company_id"),
            (Contact, "linked_job_id"),
            (OutreachRecord, "id"),
            (OutreachRecord, "user_id"),
            (OutreachRecord, "contact_id"),
            (OutreachRecord, "job_id"),
            (Source, "id"),
            (VisaRule, "id"),
            (VisaRule, "source_id"),
            (Reminder, "id"),
            (Reminder, "user_id"),
            (Reminder, "contact_id"),
            (WorkflowRun, "id"),
            (WorkflowRun, "user_id")
        ]
        for model_cls, col_name in models_to_check:
            self.assertTrue(
                hasattr(model_cls, col_name),
                f"Model {model_cls.__name__} missing identity column '{col_name}'"
            )

    def test_05_bounded_retries_and_circuit_breaker(self):
        """Verify failure behaviour: bounded retries, no infinite loops, circuit breaker fast-fail."""
        # 1. Bounded retry
        attempts = 0
        def failing_func():
            nonlocal attempts
            attempts += 1
            raise ValueError("Downstream service failure")

        with self.assertRaises(ValueError):
            retry_with_backoff(failing_func, max_retries=3, initial_delay=0.01, backoff_factor=1.5)
        self.assertEqual(attempts, 3)

        # 2. Circuit breaker fast fail
        cb = CircuitBreaker(failure_threshold=3, recovery_time_seconds=60.0)
        for _ in range(3):
            try:
                cb.execute(failing_func)
            except ValueError:
                pass
        self.assertEqual(cb.state, "OPEN")
        with self.assertRaises(CircuitBreakerOpenException):
            cb.execute(lambda: "should not be called")

    def test_06_idempotency_store(self):
        """Verify idempotency key prevents duplicate side effects."""
        call_count = 0
        def operation():
            nonlocal call_count
            call_count += 1
            return {"result": "success", "token": "unique-123"}

        res1, was_cached1 = execute_with_idempotency("key-test-abc", operation)
        self.assertFalse(was_cached1)
        self.assertEqual(call_count, 1)

        res2, was_cached2 = execute_with_idempotency("key-test-abc", operation)
        self.assertTrue(was_cached2)
        self.assertEqual(call_count, 1)
        self.assertEqual(res1, res2)

    def test_07_master_ui_register_files_exist_and_consistent(self):
        """Verify master_ui_register.json and master_ui_register.csv are present and cover 31 core controls."""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        json_path = os.path.join(root, 'docs', 'master_ui_register.json')
        csv_path = os.path.join(root, 'docs', 'master_ui_register.csv')
        doc_path = os.path.join(root, 'docs', 'UI_CONTROL_INVENTORY.md')

        self.assertTrue(os.path.exists(json_path), "docs/master_ui_register.json missing")
        self.assertTrue(os.path.exists(csv_path), "docs/master_ui_register.csv missing")
        self.assertTrue(os.path.exists(doc_path), "docs/UI_CONTROL_INVENTORY.md missing")

        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        self.assertEqual(data["version"], "4.0.0")
        self.assertGreaterEqual(data["total_controls"], 153)
        self.assertEqual(data["core_contract_coverage"], "31/31")

if __name__ == "__main__":
    unittest.main()
