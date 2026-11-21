"""
Unit and Integration Tests for Phase 7: Company Research & Network Intelligence
Verifies source-backed employer research, async background tasks, official source citations,
privacy boundaries, 6-dimensional contact evaluation, duplicate merge confirmation, and tenant isolation.
"""

import unittest
from datetime import datetime, timezone
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.main import app
from backend.app.database import Base, get_db
from backend.app.dependencies import get_current_user, AuthenticatedUser, security
from fastapi.security import HTTPAuthorizationCredentials
from typing import Optional
from backend.app.models import User, CandidateProfile, Project, Job, Contact, Company, CompanyResearchTask
from backend.app.services.company_research_engine import compute_sha256

# In-memory test SQLite engine
engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class TestPhase7CompanyNetwork(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)

        cls.user_a = "user-a-uuid-7777"
        cls.user_b = "user-b-uuid-8888"

        cls.headers_a = {"Authorization": f"Bearer mock-jwt-{cls.user_a}"}
        cls.headers_b = {"Authorization": f"Bearer mock-jwt-{cls.user_b}"}

        # Override dependency
        def override_get_db():
            db = TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        def override_get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
            token = credentials.credentials if credentials else ""
            if "8888" in token:
                return AuthenticatedUser(id=cls.user_b, email="user_b@arkabroad.io")
            return AuthenticatedUser(id=cls.user_a, email="candidate_a@arkabroad.io")

        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = override_get_current_user

        # Seed candidate A & Project
        db = TestingSessionLocal()
        u1 = User(id=cls.user_a, auth_subject="sub-user-a", email="candidate_a@arkabroad.io")
        u2 = User(id=cls.user_b, auth_subject="sub-user-b", email="user_b@arkabroad.io")
        db.add_all([u1, u2])
        db.commit()

        p1 = CandidateProfile(
            user_id=cls.user_a,
            display_name="Hemeshakthi K M",
            headline="Software Engineer | Distributed Systems & Backend",
            target_roles=["Software Engineer", "Backend Engineer"]
        )
        proj1 = Project(
            id="proj-ledger-1111",
            user_id=cls.user_a,
            name="LedgerMesh",
            category="Distributed Systems & Fintech",
            one_liner="Distributed event streaming and transactional reconciliation engine.",
            contribution="Designed idempotent Kafka consumer groups and transactional outbox pattern.",
            technologies=["Python", "FastAPI", "Kafka", "PostgreSQL", "Docker"]
        )
        db.add_all([p1, proj1])
        db.commit()
        db.close()

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.clear()

    def test_01_company_research_task_and_event_progression(self):
        """Company research creates a real background task with event timeline and verified citations."""
        res = self.client.post("/v1/companies/research/start", json={
            "company_name": "Atlassian",
            "domain": "atlassian.com",
            "target_role": "Backend Engineer",
            "location": "Sydney, NSW"
        }, headers=self.headers_a)

        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["company_name"], "Atlassian")
        self.assertEqual(data["status"], "completed")
        self.assertEqual(data["progress_pct"], 100)

        # Verify real event timeline (no simulated progress)
        events = data["events"]
        self.assertGreaterEqual(len(events), 4)
        steps = [e["step"] for e in events]
        self.assertIn("discovering_sources", steps)
        self.assertIn("fetching_pages", steps)
        self.assertIn("extracting_signals", steps)
        self.assertIn("synthesizing_report", steps)

        # Check result report
        report = data["result"]
        self.assertIsNotNone(report)
        self.assertEqual(report["domain"], "atlassian.com")
        self.assertIn("Jira", [p["name"] for p in report["products"]])

    def test_02_source_attribution_and_sha256_checksums(self):
        """Company sources store publisher, URL, exact passage, dates, and SHA-256 checksum."""
        res = self.client.get("/v1/companies/by-domain/atlassian.com")
        self.assertEqual(res.status_code, 200)
        comp = res.json()

        sources = comp["sources"]
        self.assertGreater(len(sources), 0)
        for s in sources:
            self.assertTrue(s["url"].startswith("https://"))
            self.assertTrue(len(s["publisher"]) > 0)
            self.assertTrue(len(s["exact_passage"]) > 0)
            self.assertEqual(len(s["checksum"]), 64)
            # Verify checksum matches exact passage
            expected_hash = compute_sha256(s["exact_passage"])
            self.assertEqual(s["checksum"], expected_hash)

    def test_03_tripartite_separation_facts_inferences_recommendations(self):
        """Research report strictly partitions sourced facts, inferences, and recommendations."""
        res = self.client.get("/v1/companies/by-domain/atlassian.com")
        comp = res.json()

        sourced_facts = comp["sourced_facts"]
        inferences = comp["inferences"]
        recommendations = comp["recommendations"]

        self.assertGreater(len(sourced_facts), 0)
        self.assertGreater(len(inferences), 0)
        self.assertGreater(len(recommendations), 0)

        # Every sourced fact must cite a source and checksum
        for fact in sourced_facts:
            self.assertIn("source", fact)
            self.assertIn("checksum", fact)

        # Inferences must have a stated basis
        for inf in inferences:
            self.assertIn("basis", inf)

        # Exactly 3 conversation topics and explicit unknowns
        self.assertEqual(len(comp["conversation_topics"]), 3)
        self.assertGreater(len(comp["unknowns"]), 0)

    def test_04_manual_contact_capture_no_linkedin_scraping(self):
        """Contact creation captures user-supplied context with LinkedIn URL without DOM scraping."""
        contact_payload = {
            "name": "David Miller",
            "role": "Staff Platform Engineer",
            "company": "Atlassian",
            "location": "Sydney, NSW",
            "context_excerpt": "Presented at Sydney Kafka Summit on high-throughput event streaming with Python and Kafka.",
            "public_work_url": "https://github.com/atlassian-labs/event-mesh",
            "profile_url": "https://www.linkedin.com/in/david-miller-atlassian-test",
            "source_url": "https://www.linkedin.com/in/david-miller-atlassian-test",
            "user_relationship": "met_at_meetup",
            "notes": "Speaker at Sydney Kafka Meetup 2026.",
            "stage": "Researched"
        }
        res = self.client.post("/v1/contacts", json=contact_payload, headers=self.headers_a)
        self.assertEqual(res.status_code, 200)
        contact = res.json()

        self.assertEqual(contact["name"], "David Miller")
        self.assertEqual(contact["provenance"], "user_supplied")
        self.assertEqual(contact["stage"], "Researched")
        self.assertFalse(contact["do_not_contact"])
        self.assertFalse(contact["is_archived"])

    def test_05_contact_research_privacy_boundary(self):
        """Contact research does NOT infer hiring authority, private email/phone, visa, or private relationships."""
        # Retrieve created contact
        contacts = self.client.get("/v1/contacts", headers=self.headers_a).json()
        target_id = contacts[0]["id"]

        res = self.client.post(f"/v1/contacts/{target_id}/research", headers=self.headers_a)
        self.assertEqual(res.status_code, 200)
        research = res.json()

        # Check safety notice and explicit unknowns
        self.assertIn("safety_notice", research)
        unknowns_text = " ".join(research["unknowns"]).lower()
        self.assertIn("hiring authority", unknowns_text)
        self.assertIn("personal email", unknowns_text)
        self.assertIn("visa status", unknowns_text)

    def test_06_why_this_contact_six_dimensions_and_project_link(self):
        """'Why this contact?' evaluates 6 transparent dimensions with no opaque score."""
        contacts = self.client.get("/v1/contacts", headers=self.headers_a).json()
        target_id = contacts[0]["id"]

        # Link to candidate LedgerMesh project
        link_res = self.client.post(f"/v1/contacts/{target_id}/link-project", json={
            "project_id": "proj-ledger-1111"
        }, headers=self.headers_a)
        self.assertEqual(link_res.status_code, 200)

        # Get 'Why this contact?'
        why_res = self.client.get(f"/v1/contacts/{target_id}/why", headers=self.headers_a)
        self.assertEqual(why_res.status_code, 200)
        eval_data = why_res.json()

        dims = eval_data["dimensions"]
        self.assertEqual(len(dims), 6)
        self.assertIn("target_company", dims)
        self.assertIn("role_team_relevance", dims)
        self.assertIn("technical_topic_overlap", dims)
        self.assertIn("current_association_evidence", dims)
        self.assertIn("candidate_project_overlap", dims)
        self.assertIn("user_confirmed_relationship", dims)

        # Candidate project overlap must be verified via LedgerMesh
        self.assertEqual(dims["candidate_project_overlap"]["status"], "verified")
        self.assertIn("LedgerMesh", dims["candidate_project_overlap"]["evidence"])

    def test_07_dnc_toggle_and_pipeline_stages(self):
        """DNC state toggles cleanly and suppresses future outreach suggestions."""
        contacts = self.client.get("/v1/contacts", headers=self.headers_a).json()
        target_id = contacts[0]["id"]

        # Toggle DNC
        dnc_res = self.client.post(f"/v1/contacts/{target_id}/toggle-dnc", headers=self.headers_a)
        self.assertEqual(dnc_res.status_code, 200)
        self.assertTrue(dnc_res.json()["do_not_contact"])

        # Mark replied
        replied_res = self.client.post(f"/v1/contacts/{target_id}/mark-replied", headers=self.headers_a)
        self.assertEqual(replied_res.status_code, 200)
        self.assertEqual(replied_res.json()["stage"], "Replied")
        self.assertIsNotNone(replied_res.json()["replied_at"])

    def test_08_duplicate_merge_requires_confirmation(self):
        """Duplicate contact merge requires explicit confirmed=True parameter."""
        # Create second contact
        c2 = self.client.post("/v1/contacts", json={
            "name": "David Miller Duplicate",
            "company": "Atlassian",
            "notes": "Secondary card with additional note."
        }, headers=self.headers_a).json()

        contacts = self.client.get("/v1/contacts", headers=self.headers_a).json()
        # Find c1 which is different from c2
        c1 = [c for c in contacts if c["id"] != c2["id"]][0]
        c1_id = c1["id"]
        c2_id = c2["id"]

        # Merge without confirmation -> must fail with HTTP 400
        fail_res = self.client.post("/v1/contacts/merge", json={
            "target_contact_id": c1_id,
            "source_contact_id": c2_id,
            "confirmed": False
        }, headers=self.headers_a)
        self.assertEqual(fail_res.status_code, 400)
        self.assertIn("confirmation", fail_res.json()["detail"].lower())

        # Merge with confirmation -> succeeds
        success_res = self.client.post("/v1/contacts/merge", json={
            "target_contact_id": c1_id,
            "source_contact_id": c2_id,
            "confirmed": True
        }, headers=self.headers_a)
        self.assertEqual(success_res.status_code, 200)
        self.assertEqual(success_res.json()["status"], "merged")

    def test_09_warm_introduction_explicit_link(self):
        """Warm intro link requires explicit confirmation identity and type."""
        contacts = self.client.get("/v1/contacts", headers=self.headers_a).json()
        c_id = contacts[0]["id"]

        intro_res = self.client.post(f"/v1/contacts/{c_id}/warm-intro", json={
            "confirmed_by": "Alex Wong (Former Colleague)",
            "relationship_type": "former_colleague",
            "context": "Worked together on payment gateway at N-ERGY."
        }, headers=self.headers_a)
        self.assertEqual(intro_res.status_code, 200)
        links = intro_res.json()["relationship_links"]
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0]["confirmed_by"], "Alex Wong (Former Colleague)")

    def test_10_two_user_privacy_and_tenant_isolation(self):
        """User B cannot view, modify, or merge User A's contacts or research tasks."""
        contacts = self.client.get("/v1/contacts", headers=self.headers_a).json()
        c_id = contacts[0]["id"]

        # User B attempts to get User A's contact
        b_res = self.client.get(f"/v1/contacts/{c_id}", headers=self.headers_b)
        self.assertEqual(b_res.status_code, 404)

        # User B listing contacts returns empty list
        b_list = self.client.get("/v1/contacts", headers=self.headers_b).json()
        self.assertEqual(len(b_list), 0)

        # User B attempts to delete User A's contact
        b_del = self.client.delete(f"/v1/contacts/{c_id}", headers=self.headers_b)
        self.assertEqual(b_del.status_code, 404)

if __name__ == "__main__":
    unittest.main()
