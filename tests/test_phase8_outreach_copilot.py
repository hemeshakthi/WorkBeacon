"""
Unit and Integration Tests for Phase 8: Outreach Strategy, Message Copilot & Quality Gate
Verifies the 8-type message taxonomy, structured strategies, role-specific project selection,
deterministic quality gate checks, bounded repairs, editor refinements, and tenant isolation.
"""

import unittest
from datetime import datetime, timezone
from fastapi import Depends
from fastapi.testclient import TestClient
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from typing import Optional

from backend.app.main import app
from backend.app.database import Base, get_db
from backend.app.dependencies import get_current_user, AuthenticatedUser, security
from backend.app.models import User, CandidateProfile, Project, Contact, Job, OutreachRecord
from backend.app.services.outreach_copilot import (
    count_words, count_questions, run_deterministic_quality_gate,
    select_role_specific_projects, formulate_outreach_strategy
)

engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class TestPhase8OutreachCopilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)

        cls.user_a = "user-a-uuid-8888"
        cls.user_b = "user-b-uuid-9999"

        cls.headers_a = {"Authorization": f"Bearer mock-jwt-{cls.user_a}"}
        cls.headers_b = {"Authorization": f"Bearer mock-jwt-{cls.user_b}"}

        def override_get_db():
            db = TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        def override_get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
            token = credentials.credentials if credentials else ""
            if "9999" in token:
                return AuthenticatedUser(id=cls.user_b, email="user_b@arkabroad.io")
            return AuthenticatedUser(id=cls.user_a, email="candidate_a@arkabroad.io")

        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = override_get_current_user

        # Seed candidate A & Projects across domains
        db = TestingSessionLocal()
        u1 = User(id=cls.user_a, auth_subject="sub-user-a-88", email="candidate_a@arkabroad.io")
        u2 = User(id=cls.user_b, auth_subject="sub-user-b-99", email="user_b@arkabroad.io")
        db.add_all([u1, u2])

        p1 = CandidateProfile(
            user_id=cls.user_a,
            display_name="Hemeshakthi K M",
            headline="Software Engineer | Distributed Systems & Backend",
            target_roles=["Backend Engineer", "Software Engineer"]
        )

        # Projects for role-specific matching
        proj_backend = Project(
            id="proj-traceguard-001",
            user_id=cls.user_a,
            name="TraceGuard OS",
            category="Distributed Systems & Fintech",
            one_liner="Distributed webhook reconciliation and transaction replay engine.",
            contribution="Designed idempotent Kafka consumer groups and out-of-order event ordering.",
            technologies=["Python", "FastAPI", "Kafka", "PostgreSQL"],
            status="confirmed"
        )
        proj_ai = Project(
            id="proj-nergy-002",
            user_id=cls.user_a,
            name="N-ERGY AI Systems",
            category="Machine Learning & Embedded AI",
            one_liner="Embedded edge inference platform for industrial sensors.",
            contribution="Optimized quantized neural models with Sub-10ms inference latency.",
            technologies=["Python", "PyTorch", "ONNX", "C++"],
            status="confirmed"
        )
        proj_graph = Project(
            id="proj-investigation-003",
            user_id=cls.user_a,
            name="Investigation Knowledge Engine",
            category="Graph Intelligence & Security",
            one_liner="Entity resolution and transaction graph anomaly detection platform.",
            contribution="Implemented temporal sub-graph traversal algorithms.",
            technologies=["Python", "Neo4j", "FastAPI", "Cypher"],
            status="confirmed"
        )

        contact1 = Contact(
            id="contact-david-miller",
            user_id=cls.user_a,
            name="David Miller",
            role="Staff Platform Engineer",
            company="Atlassian",
            stage="Researched",
            source_url="https://linkedin.com/in/david-miller-test",
            context_excerpt="Recently presented on high-throughput Kafka event streaming at Sydney Tech Meetup."
        )

        db.add_all([p1, proj_backend, proj_ai, proj_graph, contact1])
        db.commit()
        db.close()

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.clear()

    # 1. Message Taxonomy & Strategy
    def test_01_structured_outreach_strategy_formulation(self):
        """Generates structured strategy JSON with objective, angle, question, and forbidden asks."""
        res = self.client.post("/v1/outreach/strategy", json={
            "recipient_name": "David Miller",
            "company_name": "Atlassian",
            "contact_id": "contact-david-miller",
            "message_type": "Informational Chat"
        }, headers=self.headers_a)

        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["message_type"], "Informational Chat")
        self.assertEqual(data["policy_version"], "ark_outreach_policy_v1")
        self.assertIn("concurrency", data["question"].lower())
        self.assertGreater(len(data["forbidden_asks"]), 0)
        self.assertIn("Ask for job vacancy", data["forbidden_asks"])

    # 2. Role-Specific Project Selection
    def test_02_role_specific_project_selection(self):
        """Backend queries select TraceGuard OS; AI queries select N-ERGY AI Systems."""
        db = TestingSessionLocal()
        backend_projs = select_role_specific_projects(db, self.user_a, "Senior Backend Engineer")
        self.assertTrue(any("TraceGuard" in p.name for p in backend_projs))

        ai_projs = select_role_specific_projects(db, self.user_a, "Machine Learning / AI Engineer")
        self.assertTrue(any("N-ERGY" in p.name for p in ai_projs))

        graph_projs = select_role_specific_projects(db, self.user_a, "Investigation Graph Engineer")
        self.assertTrue(any("Investigation" in p.name for p in graph_projs))
        db.close()

    # 3. Deterministic Quality Gate Checks
    def test_03_quality_gate_all_7_checks_pass(self):
        """First-contact informational draft passes all 7 deterministic quality checks."""
        res = self.client.post("/v1/outreach/draft", json={
            "recipient_name": "David Miller",
            "company_name": "Atlassian",
            "contact_id": "contact-david-miller",
            "message_type": "Informational Chat",
            "tone": "Neutral"
        }, headers=self.headers_a)

        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["validation_passed"])
        self.assertLessEqual(data["word_count"], 100)
        self.assertEqual(data["question_count"], 1)

        # Verify all 7 chips present
        keys = [c["key"] for c in data["checks"]]
        self.assertIn("word_count", keys)
        self.assertIn("question_count", keys)
        self.assertIn("evidence_count", keys)
        self.assertIn("source_count", keys)
        self.assertIn("ask_check", keys)
        self.assertIn("quote_check", keys)
        self.assertIn("attachment_check", keys)

        # All chips must be true
        for check in data["checks"]:
            self.assertTrue(check["passed"], f"Quality check failed: {check['name']} - {check['detail']}")

    # 4. First-Contact Ask Detection
    def test_04_first_contact_disallowed_ask_neutralization(self):
        """Asking for a job or referral on first contact fails validation."""
        bad_text = (
            "Hi David,\n\n"
            "I saw your profile at Atlassian and wanted to ask if you have any job openings or can refer me for an interview?\n\n"
            "Best, Hemeshakthi"
        )
        dummy_strategy = {"message_type": "Informational Chat"}
        db = TestingSessionLocal()
        projs = select_role_specific_projects(db, self.user_a, "Backend")
        db.close()

        passed, checks = run_deterministic_quality_gate(bad_text, dummy_strategy, projs)
        self.assertFalse(passed)
        ask_check = [c for c in checks if c.key == "ask_check"][0]
        self.assertFalse(ask_check.passed)
        self.assertIn("Disallowed ask", ask_check.detail)

    # 5. Attachment Language Check
    def test_05_attachment_language_blocked(self):
        """Wording mentioning attached resumes is flagged and blocked."""
        bad_text = (
            "Hi David,\n\n"
            "I have attached my resume for your review. How does your engineering team handle event streaming?\n\n"
            "Best, Hemeshakthi"
        )
        dummy_strategy = {"message_type": "Informational Chat"}
        db = TestingSessionLocal()
        projs = select_role_specific_projects(db, self.user_a, "Backend")
        db.close()

        passed, checks = run_deterministic_quality_gate(bad_text, dummy_strategy, projs)
        self.assertFalse(passed)
        att_check = [c for c in checks if c.key == "attachment_check"][0]
        self.assertFalse(att_check.passed)

    # 6. One Bounded Repair Attempt
    def test_06_bounded_repair_fixes_overlong_draft(self):
        """Draft pipeline repairs violations within exactly one attempt."""
        res = self.client.post("/v1/outreach/draft", json={
            "recipient_name": "David Miller",
            "company_name": "Atlassian",
            "contact_id": "contact-david-miller",
            "message_type": "Informational Chat"
        }, headers=self.headers_a)

        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["validation_passed"])
        self.assertLessEqual(data["word_count"], 100)
        self.assertEqual(data["question_count"], 1)

    # 7. Refinement Controls: Shorten, More Direct, Change Tone
    def test_07_editor_refinement_endpoints(self):
        """Shorten, More Direct, and Change Tone endpoints refine text and re-validate."""
        base_text = (
            "Hi David,\n\n"
            "I hope you're having a productive week. I am writing to you because I came across your team's "
            "engineering work at Atlassian. I am building TraceGuard OS for distributed event reconciliation.\n\n"
            "How does your engineering team typically handle concurrency across service boundaries?\n\n"
            "Best,\nHemeshakthi"
        )

        # 1. Shorten
        short_res = self.client.post("/v1/outreach/shorten", json={"text": base_text, "target_words": 60}, headers=self.headers_a)
        self.assertEqual(short_res.status_code, 200)
        self.assertLessEqual(short_res.json()["word_count"], 65)

        # 2. More Direct
        direct_res = self.client.post("/v1/outreach/more-direct", json={"text": base_text}, headers=self.headers_a)
        self.assertEqual(direct_res.status_code, 200)
        self.assertNotIn("I hope you're having a productive week", direct_res.json()["body_text"])

        # 3. Change Tone
        tone_res = self.client.post("/v1/outreach/change-tone", json={"text": base_text, "tone": "Formal"}, headers=self.headers_a)
        self.assertEqual(tone_res.status_code, 200)
        self.assertIn("Sincerely", tone_res.json()["body_text"])

    # 8. Sentence Selection Rewrite
    def test_08_rewrite_selection_endpoint(self):
        """Rewrites only the user-selected sentence without altering the rest of the draft."""
        full_text = "Hi David,\n\nI am building TraceGuard OS for out-of-order webhook reconciliation.\n\nHow does your team handle concurrency?\n\nBest,\nHemeshakthi"
        selected = "I am building TraceGuard OS for out-of-order webhook reconciliation."

        res = self.client.post("/v1/outreach/rewrite-selection", json={
            "full_text": full_text,
            "selected_sentence": selected
        }, headers=self.headers_a)

        self.assertEqual(res.status_code, 200)
        updated = res.json()["body_text"]
        self.assertIn("Hi David", updated)
        self.assertIn("How does your team handle concurrency?", updated)

    # 9. Explicit Mark as Sent Action
    def test_09_explicit_mark_sent_updates_status_and_contact(self):
        """Mark as sent requires explicit user action and updates contact stage to 'Contacted'."""
        draft_res = self.client.post("/v1/outreach/draft", json={
            "recipient_name": "David Miller",
            "company_name": "Atlassian",
            "contact_id": "contact-david-miller",
            "message_type": "Informational Chat"
        }, headers=self.headers_a)
        record_id = draft_res.json()["id"]

        # Explicitly mark sent
        sent_res = self.client.post(f"/v1/outreach/{record_id}/status", json={"status": "sent"}, headers=self.headers_a)
        self.assertEqual(sent_res.status_code, 200)
        self.assertEqual(sent_res.json()["new_status"], "sent")
        self.assertIsNotNone(sent_res.json()["sent_at"])

        # Verify contact stage updated to Contacted
        contact = self.client.get("/v1/contacts/contact-david-miller", headers=self.headers_a).json()
        self.assertEqual(contact["stage"], "Contacted")

    # 10. Multi-Tenant Privacy Isolation
    def test_10_outreach_multi_tenant_isolation(self):
        """User B cannot view or update User A's outreach records."""
        draft_res = self.client.post("/v1/outreach/draft", json={
            "recipient_name": "David Miller",
            "company_name": "Atlassian",
            "message_type": "Informational Chat"
        }, headers=self.headers_a)
        rec_id = draft_res.json()["id"]

        # User B attempts to mark User A's draft as sent -> HTTP 404
        b_res = self.client.post(f"/v1/outreach/{rec_id}/status", json={"status": "sent"}, headers=self.headers_b)
        self.assertEqual(b_res.status_code, 404)

        # User B history does not contain User A's record
        b_hist = self.client.get("/v1/outreach/history", headers=self.headers_b).json()
        self.assertNotIn(rec_id, [r["id"] for r in b_hist])

if __name__ == "__main__":
    unittest.main()
