"""
Backend Integration & Unit Tests for Phase 10:
Career Assistant Orchestrator and Next Best Action Engine.
"""

import unittest
from datetime import datetime, timezone, timedelta
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from backend.app.database import Base, get_db
from backend.app.main import app
from backend.app.models import (
    User, CandidateProfile, Job, Company, Contact,
    WorkRightsProfile, WorkShift, Reminder, Project, WorkflowRun, NextBestAction, OutreachRecord
)
from backend.app.dependencies import get_current_user, AuthenticatedUser
from backend.app.services.orchestrator.tool_registry import ToolRegistry, ToolSecurityError
from backend.app.services.orchestrator.next_best_actions import generate_next_best_actions

TEST_USER_ID = "user_phase10_test_123"

class TestPhase10Orchestrator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite:///:memory:",
            echo=False,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )
        cls.TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=cls.engine)
        Base.metadata.create_all(bind=cls.engine)

        def override_get_db():
            db = cls.TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        def override_get_current_user():
            return AuthenticatedUser(id=TEST_USER_ID, email="hemeshakthi@example.com")

        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = override_get_current_user
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=cls.engine)

    def setUp(self):
        self.db = self.TestingSessionLocal()
        # Clean existing test data
        self.db.query(WorkflowRun).delete()
        self.db.query(NextBestAction).delete()
        self.db.query(Reminder).delete()
        self.db.query(Contact).delete()
        self.db.query(Job).delete()
        self.db.query(Company).delete()
        self.db.query(WorkShift).delete()
        self.db.query(Project).delete()
        self.db.query(WorkRightsProfile).delete()
        self.db.query(CandidateProfile).delete()
        self.db.query(User).delete()
        self.db.commit()

        # Seed primary user & candidate profile
        user = User(id=TEST_USER_ID, auth_subject="sub_p10_tester", email="hemeshakthi@example.com")
        self.db.add(user)

        profile = CandidateProfile(
            user_id=TEST_USER_ID,
            display_name="Hemeshakthi K M",
            headline="Software Engineer | Distributed Systems & Backend",
            version=1
        )
        self.db.add(profile)

        proj = Project(
            user_id=TEST_USER_ID,
            name="LedgerMesh",
            category="Distributed Systems",
            one_liner="Raft-backed distributed transaction log with high-concurrency throughput",
            contribution="Architected multi-raft replication and state machine replication",
            technologies=["Go", "Raft", "gRPC", "Kafka"],
            proof_links=["https://github.com/hemeshakthi/ledgermesh"],
            use_in_outreach=True
        )
        self.db.add(proj)

        wr = WorkRightsProfile(
            user_id=TEST_USER_ID,
            visa_subclass="500",
            visa_name="Student visa (subclass 500)",
            verification_state="verified_vevo",
            condition_codes=["8105"]
        )
        self.db.add(wr)

        # Seed sample job
        job = Job(
            user_id=TEST_USER_ID,
            title="Senior Data Platform Engineer",
            company_name="Canva",
            source_url="https://www.canva.com/careers/data-platform-engineer",
            raw_text="Build scalable distributed event stream pipelines using Kafka, Kubernetes, and distributed state machines.",
            status="saved"
        )
        self.db.add(job)

        # Seed sample company
        company = Company(
            name="Canva",
            domain="canva.com",
            overview={"summary": "Australian visual communications platform serving millions of global users."},
            engineering_signals=["Java", "Python", "Kafka", "Kubernetes", "AWS"]
        )
        self.db.add(company)

        self.db.commit()

    def tearDown(self):
        self.db.close()

    # --- Test 1: Intent Classification & Context Snapshot ---
    def test_01_classify_intent_and_context_snapshot(self):
        resp = self.client.post("/v1/orchestrator/classify", json={
            "query": "Help me approach a data platform engineer at Canva where I saved a role"
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["intent"], "message")
        self.assertEqual(data["complexity"], "multi_step")
        self.assertTrue(data["readiness_passed"])
        self.assertIn("context_snapshot", data)
        self.assertEqual(data["context_snapshot"]["candidate_name"], "Hemeshakthi K M")
        self.assertTrue(data["context_snapshot"]["headline_confirmed"])
        self.assertEqual(data["context_snapshot"]["visa_subclass"], "500")

    # --- Test 2: Blocker Detection on Missing Target ---
    def test_02_blocker_detection_when_target_missing(self):
        resp = self.client.post("/v1/orchestrator/classify", json={
            "query": "Draft an outreach note"
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["intent"], "message")
        self.assertFalse(data["readiness_passed"])
        self.assertIsNotNone(data["blocker_question"])
        self.assertIn("target role or company", data["blocker_question"])

    # --- Test 3: Fast-path Simple Direct Execution ---
    def test_03_fast_path_direct_simple_rewrite(self):
        query = "Make this more concise: Hi Sarah, I saw your post and I wanted to know if you might have time to speak."
        resp = self.client.post("/v1/orchestrator/run", json={"query": query})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["complexity"], "direct")
        self.assertEqual(data["status"], "completed")
        self.assertIn("direct_rewrite", data["result_payload"]["type"])
        # Multi-agent RAG nodes must NOT have run
        self.assertNotIn("fetch_job", data["completed_nodes"])
        self.assertNotIn("retrieve_ark_guidance", data["completed_nodes"])
        self.assertNotIn("research_company", data["completed_nodes"])

    # --- Test 4: Multi-Step LangGraph Execution across 3+ Specialist Nodes ---
    def test_04_multi_step_workflow_crosses_specialist_nodes_with_shared_ids(self):
        resp = self.client.post("/v1/orchestrator/run", json={
            "query": "Help me approach a data platform engineer at the employer where I saved a role",
            "company_name": "Canva"
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        # Crossed specialist nodes: fetch_job, research_company, retrieve_ark_guidance,
        # match_candidate_evidence, choose_outreach_strategy, draft, validate
        completed = data["completed_nodes"]
        self.assertIn("load_user_context", completed)
        self.assertIn("classify_intent", completed)
        self.assertIn("check_readiness", completed)
        self.assertIn("fetch_job", completed)
        self.assertIn("research_company", completed)
        self.assertIn("retrieve_ark_guidance", completed)
        self.assertIn("match_candidate_evidence", completed)
        self.assertIn("draft", completed)
        self.assertIn("validate", completed)

        # Shared IDs persisted
        self.assertIn("job_id", data["shared_entity_ids"])
        self.assertEqual(data["shared_entity_ids"]["company_name"], "Canva")

        # Interrupted at human approval checkpoint
        self.assertEqual(data["status"], "interrupted_awaiting_review")
        self.assertTrue(data["awaiting_approval"])
        self.assertIsNotNone(data["approval_payload_hash"])
        self.assertIsNotNone(data["draft_output"])
        self.assertIn("LedgerMesh", data["draft_output"]["body_text"])

    # --- Test 5: Human Approval Checkpoint Resumption ---
    def test_05_human_approval_resume_persists_draft_and_reminder(self):
        # Step 1: Run to checkpoint
        run_res = self.client.post("/v1/orchestrator/run", json={
            "query": "Help me approach a data platform engineer at Canva",
            "company_name": "Canva"
        })
        run_id = run_res.json()["run_id"]
        self.assertEqual(run_res.json()["status"], "interrupted_awaiting_review")

        # Step 2: User approves
        resume_res = self.client.post("/v1/orchestrator/resume", json={
            "run_id": run_id,
            "decision": "approved",
            "actor": "user"
        })
        self.assertEqual(resume_res.status_code, 200)
        res_data = resume_res.json()
        self.assertEqual(res_data["status"], "completed")
        self.assertIn("persist_result", res_data["completed_nodes"])
        self.assertIn("create_reminder", res_data["completed_nodes"])
        self.assertIn("record_id", res_data["result_payload"])

        # Verify DB records created
        outreach_rec = self.db.query(OutreachRecord).filter(OutreachRecord.user_id == TEST_USER_ID).first()
        self.assertIsNotNone(outreach_rec)
        self.assertEqual(outreach_rec.status, "draft") # Never auto-sent

        reminder = self.db.query(Reminder).filter(Reminder.user_id == TEST_USER_ID).first()
        self.assertIsNotNone(reminder)
        self.assertIn("Canva", reminder.title)

    # --- Test 6: Forced Node Failure and Resumption without Repeating Work ---
    def test_06_forced_failure_and_resume_without_repeating_work(self):
        # Step 1: Run with forced failure at 'fetch_job'
        run_res = self.client.post("/v1/orchestrator/run", json={
            "query": "Help me approach a data platform engineer at Canva",
            "company_name": "Canva",
            "force_node_failure": "fetch_job"
        })
        self.assertEqual(run_res.status_code, 200)
        run_data = run_res.json()
        self.assertEqual(run_data["status"], "failed")
        self.assertIn("Forced failure", run_data["error_message"])

        # Completed nodes before failure were saved
        nodes_before_failure = run_data["completed_nodes"]
        self.assertIn("load_user_context", nodes_before_failure)
        self.assertIn("classify_intent", nodes_before_failure)
        self.assertIn("check_readiness", nodes_before_failure)
        self.assertNotIn("fetch_job", nodes_before_failure)

        # Step 2: Resume without failure
        resume_res = self.client.post("/v1/orchestrator/resume", json={
            "run_id": run_data["run_id"],
            "decision": "approved"
        })
        self.assertEqual(resume_res.status_code, 200)
        res_data = resume_res.json()
        self.assertEqual(res_data["status"], "completed")

        # Proves fetch_job and subsequent nodes completed without repeating load_user_context count
        self.assertIn("fetch_job", res_data["completed_nodes"])
        self.assertEqual(res_data["completed_nodes"].count("load_user_context"), 1)
        self.assertEqual(res_data["completed_nodes"].count("classify_intent"), 1)

    # --- Test 7: Tool Registry Security & Allowlisting ---
    def test_07_tool_registry_security_and_domain_allowlist(self):
        # Disallowed tool name
        with self.assertRaises(ToolSecurityError):
            ToolRegistry.execute_tool("arbitrary_exec_tool", {}, TEST_USER_ID, self.db)

        # Prohibited SQL pattern in arguments
        with self.assertRaises(ToolSecurityError):
            ToolRegistry.execute_tool("search_company_allowlisted", {
                "company_name": "Canva; DROP TABLE users;"
            }, TEST_USER_ID, self.db)

        # Prohibited domain
        self.assertFalse(ToolRegistry.validate_domain("https://malicious-scraping-proxy.com/api"))
        self.assertTrue(ToolRegistry.validate_domain("https://immi.homeaffairs.gov.au/visas"))
        self.assertTrue(ToolRegistry.validate_domain("https://www.arkabroad.com/how-hiring-works-australia"))

    # --- Test 8: Next Best Action Engine Evaluation ---
    def test_08_next_best_action_engine(self):
        # Add a due reminder and a pending reply contact
        due_date = datetime.now(timezone.utc) + timedelta(hours=12)
        rem = Reminder(
            user_id=TEST_USER_ID,
            title="Follow up with Sarah Chen regarding Raft consensus",
            due_date=due_date,
            timezone="Australia/Sydney",
            status="active"
        )
        self.db.add(rem)

        contact = Contact(
            user_id=TEST_USER_ID,
            name="Alex Rivera",
            company="Atlassian",
            stage="replied_user_confirmed",
            pending_actor="candidate",
            next_action="Provide TraceGuard repository link",
            do_not_contact=False,
            is_archived=False
        )
        self.db.add(contact)
        self.db.commit()

        actions = generate_next_best_actions(self.db, TEST_USER_ID)
        self.assertGreaterEqual(len(actions), 3)
        self.assertLessEqual(len(actions), 5)

        action_types = [a.action_type for a in actions]
        self.assertIn("reminder_due", action_types)
        self.assertIn("pending_reply", action_types)

        # Check action fields
        for act in actions:
            self.assertIsNotNone(act.title)
            self.assertIsNotNone(act.why_rationale)
            self.assertIsNotNone(act.action_button_label)
            self.assertIsNotNone(act.target_view)

if __name__ == "__main__":
    unittest.main()
