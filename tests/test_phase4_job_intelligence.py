"""
Ark Abroad Career Intelligence - Phase 4 Comprehensive Integration Tests
Tests User-Controlled Browser Context Capture, Job Intelligence, Multi-Dimensional Matching,
Company Linking, Work-Rights Compatibility, and LinkedIn Policy Boundaries.
"""

import sys
import os
import unittest
from datetime import datetime, timezone, timedelta
from jose import jwt
from fastapi.testclient import TestClient

# Ensure workspace root is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.app.config import settings
from backend.app.database import engine, Base
from backend.app.main import app
from backend.app.models import CandidateProfile, Project, WorkRightsProfile, Job, Contact, Company
from backend.app.services.job_parser import parse_job_description
from backend.app.services.candidate_matcher import match_candidate_to_job, evaluate_work_rights

def make_test_jwt(user_id: str, email: str = "test@arkabroad.com"):
    payload = {
        "sub": user_id,
        "email": email,
        "role": "authenticated",
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(hours=2)
    }
    return jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

class TestPhase4JobIntelligence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)

        cls.user_a = "user-phase4-candidate-001"
        cls.user_b = "user-phase4-candidate-002"

        cls.token_a = make_test_jwt(cls.user_a, "candidate_a@example.com")
        cls.token_b = make_test_jwt(cls.user_b, "candidate_b@example.com")

        cls.headers_a = {"Authorization": f"Bearer {cls.token_a}"}
        cls.headers_b = {"Authorization": f"Bearer {cls.token_b}"}

        # Seed candidate A profile and projects
        cls.client.get("/v1/me/profile", headers=cls.headers_a)
        cls.client.post("/v1/projects", json={
            "name": "TraceGuard OS",
            "category": "Distributed Backend",
            "one_liner": "Forensic transaction integrity and verification engine",
            "contribution": "Architected the core DAG verification and PostgreSQL modeling",
            "technologies": ["Python", "FastAPI", "PostgreSQL", "Docker"],
            "proof_links": ["https://github.com/example/traceguard"],
            "use_in_outreach": True,
            "status": "confirmed"
        }, headers=cls.headers_a)

        cls.client.post("/v1/projects", json={
            "name": "LedgerMesh",
            "category": "Event Streaming",
            "one_liner": "Multi-party consensus and high-throughput streaming settlement",
            "contribution": "Engineered distributed Kafka event pipeline with idempotent consumer groups",
            "technologies": ["Kafka", "Go", "Redis", "Distributed Systems"],
            "proof_links": ["https://github.com/example/ledgermesh"],
            "use_in_outreach": True,
            "status": "confirmed"
        }, headers=cls.headers_a)

    # 1. Job Parser Schema & Grounded Extraction Tests
    def test_01_job_parser_extracts_structured_schema(self):
        """Verify job parser extracts title, company, salary, work arrangement, and skills without hallucination."""
        sample_ad = """
        Backend Platform Engineer
        Company: Canva
        Location: Sydney, NSW
        Work Arrangement: Hybrid (3 days in Surry Hills office)
        Employment Type: Full-time
        Salary: $130,000 - $150,000 + super per annum

        About the Role:
        We are seeking a Backend Platform Engineer to build scalable distributed microservices.

        Requirements:
        • 3+ years of professional experience building backend services in Python or Go
        • Strong proficiency in PostgreSQL and relational database optimization
        • Experience with distributed messaging systems such as Kafka or RabbitMQ
        • Bachelor's degree in Computer Science or related STEM field

        Nice to have:
        • Kubernetes and AWS cloud infrastructure knowledge
        • Familiarity with event sourcing patterns

        Work Rights:
        Must have full Australian work rights. Visa sponsorship is not available for this role.
        """
        parsed = parse_job_description(sample_ad, "https://careers.canva.com/jobs/backend-platform-engineer")

        self.assertEqual(parsed["title"], "Backend Platform Engineer")
        self.assertEqual(parsed["employer"], "Canva")
        self.assertEqual(parsed["work_arrangement"], "hybrid")
        self.assertEqual(parsed["employment_type"], "full-time")
        self.assertIn("Sydney", parsed["location"])
        self.assertEqual(parsed["country"], "Australia")
        self.assertIsNotNone(parsed["salary"])
        self.assertEqual(parsed["salary"]["currency"], "AUD")
        self.assertTrue(parsed["salary"]["includes_super"])

        # Check skills
        skills = [s.lower() for s in parsed["skills"]]
        self.assertIn("python", skills)
        self.assertIn("postgresql", skills)
        self.assertIn("kafka", skills)
        self.assertIn("kubernetes", skills)
        self.assertIn("aws", skills)

        # Check sponsorship and work rights
        self.assertEqual(parsed["sponsorship_statement"], "explicit_no")
        self.assertIn("sponsorship is not", parsed["work_rights_wording"].lower())

        # Check confidence and source spans
        self.assertGreaterEqual(parsed["confidence"], 0.7)
        self.assertGreater(len(parsed["source_spans"]), 3)

    def test_02_job_parser_preserves_nulls_for_missing_fields(self):
        """Unknown values MUST be null, never guesses or hallucinated text."""
        sparse_ad = "Software Developer needed. Apply at jobs@example.com."
        parsed = parse_job_description(sparse_ad)

        self.assertIsNone(parsed["salary"], "Salary should be None when not stated")
        self.assertIsNone(parsed["posted_date"], "Posted date should be None when not stated")
        self.assertIsNone(parsed["closing_date"], "Closing date should be None when not stated")
        self.assertIsNone(parsed["work_arrangement"], "Work arrangement should be None when not stated")
        self.assertEqual(parsed["sponsorship_statement"], "not_stated")
        self.assertIsNone(parsed["work_rights_wording"])

    def test_03_sponsorship_statement_detection_variants(self):
        """Verify accurate classification of sponsorship statements."""
        # 1. Explicit Yes
        ad_yes = "Software Engineer. Visa sponsorship provided for eligible overseas candidates (TSS 482)."
        p_yes = parse_job_description(ad_yes)
        self.assertEqual(p_yes["sponsorship_statement"], "explicit_yes")

        # 2. Citizen / PR only
        ad_pr = "DevOps Engineer. Australian Citizen only due to government baseline security clearance."
        p_pr = parse_job_description(ad_pr)
        self.assertEqual(p_pr["sponsorship_statement"], "citizen_pr_only")

        # 3. Work rights required
        ad_wr = "Full Stack Engineer. Applicants must have full Australian work rights to be considered."
        p_wr = parse_job_description(ad_wr)
        self.assertEqual(p_wr["sponsorship_statement"], "work_rights_required")

        # 4. Ambiguous
        ad_amb = "Visa sponsorship available, but applicants must be Australian Citizens."
        p_amb = parse_job_description(ad_amb)
        self.assertEqual(p_amb["sponsorship_statement"], "ambiguous")

    # 2. Multi-Dimensional Candidate Matching Tests
    def test_04_multi_dimensional_candidate_matching(self):
        """Verify candidate matching evaluates 7 distinct dimensions without a single opaque score."""
        parsed_job = {
            "title": "Distributed Systems Engineer",
            "employer": "Atlassian",
            "location": "Sydney, NSW",
            "skills": ["Python", "PostgreSQL", "Kafka", "Rust"],
            "mandatory_requirements": ["Python services", "Kafka streaming pipelines"],
            "sponsorship_statement": "work_rights_required",
            "work_rights_wording": "Valid Australian work rights required."
        }

        # Match against candidate A
        profile = CandidateProfile(
            user_id=self.user_a,
            display_name="Hemeshakthi K M",
            headline="Backend Engineer",
            preferred_states=["NSW", "VIC"],
            version=2
        )
        projects = [
            Project(id="p1", name="TraceGuard OS", technologies=["Python", "FastAPI", "PostgreSQL"], use_in_outreach=True),
            Project(id="p2", name="LedgerMesh", technologies=["Kafka", "Go", "Distributed Systems"], use_in_outreach=True)
        ]
        work_rights = WorkRightsProfile(
            user_id=self.user_a,
            visa_subclass="500",
            fortnight_hour_limit=48
        )

        match_out = match_candidate_to_job(parsed_job, profile, projects, [], [], work_rights)

        # 1. Dimensions check
        dims = match_out["dimensions"]
        self.assertIn("skills", dims)
        self.assertIn("experience", dims)
        self.assertIn("qualification", dims)
        self.assertIn("location", dims)
        self.assertIn("work_rights", dims)
        self.assertIn("salary", dims)
        self.assertIn("freshness", dims)

        # 2. Distinguishes 'no evidence recorded' from lacking skill
        skills_eval = dims["skills"]
        self.assertIn("Python", skills_eval["matched_skills"])
        self.assertIn("Kafka", skills_eval["matched_skills"])
        # Rust is missing, but marked as 'no evidence recorded'
        rust_missing = [s for s in skills_eval["missing_evidence_recorded"] if "Rust" in s]
        self.assertTrue(len(rust_missing) > 0, "Missing skill must be labeled as 'no evidence recorded'")

        # 3. Work rights evaluation contains disclaimer
        wr_eval = dims["work_rights"]
        self.assertIn("disclaimer", wr_eval)
        self.assertIn("general information", wr_eval["disclaimer"].lower())
        self.assertEqual(wr_eval["status"], "needs verification")

        # 4. Matched projects linked
        matched_names = [p["name"] for p in match_out["matched_projects"]]
        self.assertIn("TraceGuard OS", matched_names)
        self.assertIn("LedgerMesh", matched_names)

        # 5. Profile version used is preserved
        self.assertEqual(match_out["profile_version_used"], 2)

    def test_05_work_rights_compatibility_statuses(self):
        """Verify work rights compatibility evaluations."""
        wr_student = WorkRightsProfile(visa_subclass="500", fortnight_hour_limit=48)
        wr_pr = WorkRightsProfile(visa_subclass="permanent_resident", fortnight_hour_limit=None)

        # Conflict on PR/Citizen required
        ev1 = evaluate_work_rights("citizen_pr_only", "Citizen only", wr_student)
        self.assertEqual(ev1["status"], "advertisement indicates potential conflict")

        # Compatible on TSS sponsorship
        ev2 = evaluate_work_rights("explicit_yes", "Sponsorship available", wr_student)
        self.assertEqual(ev2["status"], "potentially compatible based on recorded facts")

        # Needs verification on student visa
        ev3 = evaluate_work_rights("work_rights_required", "Work rights needed", wr_student)
        self.assertEqual(ev3["status"], "needs verification")

        # Compatible for PR holder
        ev4 = evaluate_work_rights("work_rights_required", "Work rights needed", wr_pr)
        self.assertEqual(ev4["status"], "potentially compatible based on recorded facts")

        # Insufficient data if no profile
        ev5 = evaluate_work_rights("not_stated", None, None)
        self.assertEqual(ev5["status"], "insufficient data")

    # 3. Job Persistence, Company Linking & Lifecycle Endpoints
    def test_06_job_capture_endpoint_creates_job_and_links_company(self):
        """POST /v1/jobs/capture persists opportunity, links company directory, and returns stable IDs."""
        payload = {
            "title": "Senior Distributed Engineer",
            "company_name": "Atlassian",
            "source_url": "https://www.atlassian.com/careers/jobs/senior-distributed-engineer",
            "work_arrangement": "hybrid",
            "raw_text": "We need a Senior Distributed Engineer with Kafka and Python experience."
        }
        resp = self.client.post("/v1/jobs/capture", json=payload, headers=self.headers_a)
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()

        self.assertIsNotNone(data.get("id"))
        self.assertIsNotNone(data.get("company_id"))
        self.assertEqual(data["company_name"], "Atlassian")
        self.assertEqual(data["status"], "saved")

        # Store for subsequent tests
        self.__class__.captured_job_id = data["id"]
        self.__class__.captured_company_id = data["company_id"]

    def test_07_job_lifecycle_status_updates(self):
        """PATCH /v1/jobs/{id}/status transitions through lifecycle."""
        job_id = getattr(self.__class__, "captured_job_id", None)
        self.assertIsNotNone(job_id)

        valid_statuses = ["reviewing", "preparing", "applied_user_confirmed", "interview", "archived"]
        for s in valid_statuses:
            resp = self.client.patch(f"/v1/jobs/{job_id}/status", json={"status": s}, headers=self.headers_a)
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.json()["status"], s)

        # Invalid status should return 400
        resp_bad = self.client.patch(f"/v1/jobs/{job_id}/status", json={"status": "invalid_random_status"}, headers=self.headers_a)
        self.assertEqual(resp_bad.status_code, 400)

    def test_08_job_matching_endpoint(self):
        """POST /v1/jobs/{id}/match returns multi-dimensional matching against candidate."""
        job_id = getattr(self.__class__, "captured_job_id", None)
        self.assertIsNotNone(job_id)

        resp = self.client.post(f"/v1/jobs/{job_id}/match", headers=self.headers_a)
        self.assertEqual(resp.status_code, 200, resp.text)
        match_res = resp.json()

        self.assertEqual(match_res["job_id"], job_id)
        self.assertIn("dimensions", match_res)
        self.assertIn("skills", match_res["dimensions"])
        self.assertIn("work_rights", match_res["dimensions"])
        self.assertIn("matched_projects", match_res)

    def test_09_manual_recipient_contact_form(self):
        """POST /v1/contacts captures 9 fields + user_supplied provenance and links company."""
        contact_payload = {
            "name": "Sarah Chen",
            "role": "Engineering Lead",
            "company": "Atlassian",
            "location": "Sydney, NSW",
            "context_excerpt": "Published talk on Kafka consumer lag and partition consensus.",
            "public_work_url": "https://github.com/example/kafka-consensus",
            "why_contacting": "Explore distributed backend architectures and team expansion in Sydney.",
            "stage": "Researched",
            "profile_url": "https://www.linkedin.com/in/sarah-chen-demo",
            "source_url": "https://www.linkedin.com/in/sarah-chen-demo",
            "notes": "Shared interest in distributed transaction integrity.",
            "provenance": "user_supplied"
        }

        resp = self.client.post("/v1/contacts", json=contact_payload, headers=self.headers_a)
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()

        self.assertEqual(data["name"], "Sarah Chen")
        self.assertEqual(data["provenance"], "user_supplied")
        self.assertIsNotNone(data["company_id"])
        self.assertEqual(data["stage"], "Researched")

        # Test listing contacts
        resp_list = self.client.get("/v1/contacts", headers=self.headers_a)
        self.assertEqual(resp_list.status_code, 200)
        contacts = resp_list.json()
        self.assertTrue(any(c["name"] == "Sarah Chen" for c in contacts))

    def test_10_tenant_isolation_on_jobs_and_contacts(self):
        """User B cannot see or manipulate User A's jobs or contacts."""
        job_id = getattr(self.__class__, "captured_job_id", None)
        self.assertIsNotNone(job_id)

        # User B cannot get User A's job
        resp_job = self.client.get(f"/v1/jobs/{job_id}", headers=self.headers_b)
        self.assertEqual(resp_job.status_code, 404)

        # User B cannot update User A's job status
        resp_update = self.client.patch(f"/v1/jobs/{job_id}/status", json={"status": "rejected"}, headers=self.headers_b)
        self.assertEqual(resp_update.status_code, 404)

        # User B cannot delete User A's job
        resp_delete = self.client.delete(f"/v1/jobs/{job_id}", headers=self.headers_b)
        self.assertEqual(resp_delete.status_code, 404)

        # User B's job list is empty
        resp_list = self.client.get("/v1/jobs", headers=self.headers_b)
        self.assertEqual(resp_list.status_code, 200)
        b_jobs = resp_list.json()
        self.assertNotIn(job_id, [j["id"] for j in b_jobs])

        # User B's contacts list does not include User A's contact
        resp_contacts = self.client.get("/v1/contacts", headers=self.headers_b)
        self.assertEqual(resp_contacts.status_code, 200)
        b_contacts = resp_contacts.json()
        self.assertNotIn("Sarah Chen", [c["name"] for c in b_contacts])

    def test_11_public_company_research_endpoint(self):
        """POST /v1/companies/research returns verified public engineering signals without prohibited scraping."""
        resp = self.client.post("/v1/companies/research", json={
            "domain": "atlassian.com.au",
            "target_role": "Backend Platform Engineer"
        }, headers=self.headers_a)
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()

        self.assertIn("engineering_signals", data)
        self.assertIn("hiring_signals", data)
        self.assertIn("suggested_technical_angles", data)

if __name__ == '__main__':
    unittest.main()
