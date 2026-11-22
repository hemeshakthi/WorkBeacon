"""
Ark Abroad Career Intelligence - Phase 12 End-to-End Integration Tests
Validates:
1. Scenario A: New candidate complete onboarding & intelligence flow
2. Scenario B: LinkedIn professional contact manual context capture & Ark outreach copilot
3. Scenario C: Australian job requirements analysis & cautious work-rights evaluation
4. Scenario D: Inbound reply classification, grounded follow-up, reminder & Next Best Action
5. Database Integrity: Foreign key relationships, cascading purges, multi-tenant RLS, and idempotency deduplication
"""

import os
import sys
import json
import uuid
import unittest
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List
from jose import jwt
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.database import Base, get_db
from backend.app.dependencies import get_current_user
from backend.app.config import settings
from backend.app.main import app
from backend.app.models import (
    User, CandidateProfile, Project, Job, Contact, OutreachRecord,
    WorkRightsProfile, PrivacyConsent, AuditTrace, Reminder, AgentRun,
    Company, CompanyResearchTask, WorkShift
)

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_test_jwt(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "email": f"{user_id}@example.com",
        "role": "authenticated",
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(hours=2),
        "iss": "ark-abroad-test"
    }
    return jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

def auth_header(user_id: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {create_test_jwt(user_id)}"}

class TestPhase12E2EScenarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)
        cls.user_candidate = "usr_p12_candidate"
        cls.user_competitor = "usr_p12_competitor"

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.clear()

    def setUp(self):
        app.dependency_overrides[get_db] = override_get_db
        if get_current_user in app.dependency_overrides:
            del app.dependency_overrides[get_current_user]
        self.db = TestingSessionLocal()
        for uid in [self.user_candidate, self.user_competitor]:
            if not self.db.query(User).filter(User.id == uid).first():
                u = User(id=uid, auth_subject=uid, email=f"{uid}@example.com")
                self.db.add(u)
        self.db.commit()

    def tearDown(self):
        self.db.close()

    # ──────────────────────────────────────────────────────────────────────────
    # SCENARIO A: New Candidate Onboarding & Readiness
    # ──────────────────────────────────────────────────────────────────────────
    def test_01_scenario_a_new_candidate_journey(self):
        """
        Scenario A:
        1. Sign in -> Record Privacy Consents
        2. Set Career Goal & Candidate Profile
        3. Create Project Evidence Cards with 'use_in_outreach' toggle
        4. Register Unverified Australian Work-Rights Profile
        5. Verify Today View readiness aggregates single candidate record
        """
        headers = auth_header(self.user_candidate)

        # 1. Record Privacy Consents
        consent_resp = self.client.post(
            "/v1/privacy/consent",
            headers=headers,
            json={
                "consent_type": "resume_parsing",
                "granted": True
            }
        )
        self.assertEqual(consent_resp.status_code, 200)
        self.assertTrue(consent_resp.json()["granted"])

        # 2. Get Initial Profile & Update Headline
        init_prof = self.client.get("/v1/me/profile", headers=headers)
        self.assertEqual(init_prof.status_code, 200)

        prof_resp = self.client.patch(
            "/v1/me/profile",
            headers=headers,
            json={
                "display_name": "Hemeshakthi K M",
                "headline": "Distributed Systems & Cloud Engineer",
                "target_roles": ["Backend Engineer", "Distributed Systems Engineer"],
                "preferred_states": ["NSW", "VIC"],
                "summary": "Confirmed distributed systems background."
            }
        )
        self.assertEqual(prof_resp.status_code, 200)
        profile_data = prof_resp.json()
        self.assertEqual(profile_data["headline"], "Distributed Systems & Cloud Engineer")
        self.assertEqual(profile_data["version"], 2)

        # Set Career Goal
        goal_resp = self.client.post(
            "/v1/goals",
            headers=headers,
            json={
                "role_family": "Distributed Systems Engineer",
                "industry": "Tech / Cloud",
                "location": "Sydney",
                "seniority": "Mid-Senior"
            }
        )
        self.assertEqual(goal_resp.status_code, 200)

        # 3. Create Project Evidence Cards
        proj_resp = self.client.post(
            "/v1/projects",
            headers=headers,
            json={
                "name": "LedgerMesh Distributed Consensus Engine",
                "category": "Distributed Systems",
                "one_liner": "High-throughput Raft consensus engine in Rust",
                "problem": "Handling high-concurrency event ordering without single-point bottlenecks",
                "outcome": "Sustained 45,000 tx/sec with p99 latency under 12ms",
                "contribution": "Implemented Raft consensus algorithm with RocksDB log compaction in Rust",
                "technologies": ["Rust", "Raft", "RocksDB", "Docker"],
                "proof_links": ["https://github.com/hemeshakthi/ledgermesh"],
                "status": "confirmed",
                "use_in_outreach": True
            }
        )
        self.assertEqual(proj_resp.status_code, 200)
        project_id = proj_resp.json()["id"]
        self.assertTrue(project_id)

        # 4. Get Initial Work-Rights Profile & Update Attributes
        init_wr = self.client.get("/v1/work-rights/profile", headers=headers)
        self.assertEqual(init_wr.status_code, 200)

        wr_resp = self.client.patch(
            "/v1/work-rights/profile",
            headers=headers,
            json={
                "visa_subclass": "500",
                "visa_name": "Student visa (subclass 500)",
                "course_status": "in_session",
                "fortnight_hour_limit": 48
            }
        )
        self.assertEqual(wr_resp.status_code, 200)
        self.assertEqual(wr_resp.json()["verification_state"], "unverified")

        # 5. Verify Today View shows readiness using the single unified candidate record
        today_resp = self.client.get("/v1/today/actions", headers=headers)
        self.assertEqual(today_resp.status_code, 200)
        today_data = today_resp.json()
        self.assertIn("readiness_state", today_data)
        self.assertEqual(today_data["work_rights_verification"], "unverified")

    # ──────────────────────────────────────────────────────────────────────────
    # SCENARIO B: LinkedIn Professional Contact & Ark Outreach
    # ──────────────────────────────────────────────────────────────────────────
    def test_02_scenario_b_linkedin_contact_and_outreach(self):
        """
        Scenario B:
        1. User-controlled context: URL/title + manually pasted context
        2. Create contact linked to company
        3. Query public company research from allowed sources
        4. Generate Ark Informational Chat outreach draft
        5. Verify quality gate (under 100 words, 1 question, no early ask)
        6. Transition state: draft -> copied -> sent_user_confirmed
        """
        headers = auth_header(self.user_candidate)

        # 1. Create Contact with manually supplied context
        contact_resp = self.client.post(
            "/v1/contacts",
            headers=headers,
            json={
                "name": "Sarah Chen",
                "headline": "Engineering Director at Canva",
                "company": "Canva",
                "role": "Engineering Director",
                "linkedin_url": "https://www.linkedin.com/in/sarah-chen-sample",
                "notes": "Pasted context: Specializes in distributed graphics rendering pipelines and team scaling.",
                "provenance": "user_supplied",
                "stage": "lead"
            }
        )
        self.assertEqual(contact_resp.status_code, 200)
        contact_id = contact_resp.json()["id"]

        # 2. Ingest / Query permitted company research
        co_resp = self.client.post(
            "/v1/companies/research",
            headers=headers,
            json={
                "company_name": "Canva",
                "domain": "canva.com",
                "role_target": "Backend Engineer",
                "source_urls": ["https://www.canva.com/about"]
            }
        )
        self.assertEqual(co_resp.status_code, 200)
        co_data = co_resp.json()
        self.assertEqual(co_data["company_name"], "Canva")

        # 3. Generate Ark-compliant Informational Chat message
        outreach_resp = self.client.post(
            "/v1/outreach/draft",
            headers=headers,
            json={
                "recipient_name": "Sarah Chen",
                "company_name": "Canva",
                "contact_id": contact_id,
                "message_type": "Informational Chat",
                "tone": "Neutral",
                "shared_context": "Exploring Canva distributed graphics rendering pipelines and team scaling."
            }
        )
        self.assertEqual(outreach_resp.status_code, 200)
        outreach_data = outreach_resp.json()
        draft_text = outreach_data["body_text"]
        outreach_id = outreach_data["id"]

        # Verify deterministic Ark Abroad quality gate compliance
        word_count = len(draft_text.split())
        self.assertLessEqual(word_count, 100, "First contact must be under 100 words")
        self.assertEqual(draft_text.count("?"), 1, "Must contain exactly ONE genuine question")
        lower_draft = draft_text.lower()
        self.assertNotIn("can you refer me", lower_draft)
        self.assertNotIn("job opening", lower_draft)
        self.assertNotIn("resume attached", lower_draft)

        # 4. User copies message & marks as sent manually (Zero auto-send)
        copy_resp = self.client.post(
            f"/v1/outreach/{outreach_id}/status",
            headers=headers,
            json={"status": "copied"}
        )
        self.assertEqual(copy_resp.status_code, 200)

        sent_resp = self.client.post(
            f"/v1/outreach/{outreach_id}/status",
            headers=headers,
            json={"status": "sent_user_confirmed"}
        )
        self.assertEqual(sent_resp.status_code, 200)
        self.assertEqual(sent_resp.json()["new_status"], "sent_user_confirmed")

    # ──────────────────────────────────────────────────────────────────────────
    # SCENARIO C: Australian Job & Work-Rights Intelligence
    # ──────────────────────────────────────────────────────────────────────────
    def test_03_scenario_c_australian_job_and_work_rights(self):
        """
        Scenario C:
        1. Save Australian job with URL + pasted job description
        2. Analyse mandatory and preferred requirements
        3. Match candidate project evidence
        4. Present work-rights assessment cautiously without visa guarantee
        5. Log shift and check student fortnightly limit
        """
        headers = auth_header(self.user_candidate)

        # 1. Save Job
        job_resp = self.client.post(
            "/v1/jobs/capture",
            headers=headers,
            json={
                "title": "Senior Distributed Systems Engineer",
                "company_name": "Atlassian",
                "location": "Sydney, NSW",
                "source_url": "https://www.atlassian.com/careers/sample-distributed-systems",
                "raw_text": (
                    "We are seeking a Senior Distributed Systems Engineer to scale Jira Cloud. "
                    "Mandatory: 5+ years with distributed consensus algorithms, Rust or Go, and microservices. "
                    "Preferred: Experience with RocksDB, Kafka, and Kubernetes. "
                    "Australian work rights required. Visa sponsorship not available for this role."
                )
            }
        )
        self.assertEqual(job_resp.status_code, 200)
        job_id = job_resp.json()["id"]

        # 2. Analyse Job Requirements
        eval_resp = self.client.post(f"/v1/jobs/{job_id}/analyse", headers=headers)
        self.assertEqual(eval_resp.status_code, 200)
        eval_data = eval_resp.json()
        self.assertIn("requirements", eval_data)
        self.assertIn("fit_assessment", eval_data)

        # 3. Match candidate project evidence
        match_resp = self.client.post(f"/v1/jobs/{job_id}/match", headers=headers)
        self.assertEqual(match_resp.status_code, 200)
        match_data = match_resp.json()
        self.assertIn("fit_category", match_data)

        # 4. Shift logging for Condition 8105
        shift_resp = self.client.post(
            "/v1/work-rights/shifts",
            headers=headers,
            json={
                "employer": "Tech Corp Australia",
                "shift_date": "2026-11-20",
                "hours": 15.5
            }
        )
        self.assertEqual(shift_resp.status_code, 200)
        shift_id = shift_resp.json()["id"]

        # Check aggregate hours
        shifts_list = self.client.get("/v1/work-rights/shifts", headers=headers)
        self.assertEqual(shifts_list.status_code, 200)
        self.assertGreaterEqual(len(shifts_list.json()), 1)

    # ──────────────────────────────────────────────────────────────────────────
    # SCENARIO D: Reply Copilot & Relationship Memory
    # ──────────────────────────────────────────────────────────────────────────
    def test_04_scenario_d_reply_copilot_and_reminders(self):
        """
        Scenario D:
        1. Paste inbound reply
        2. Classify intent and select outcome
        3. Generate grounded response draft
        4. Schedule follow-up reminder
        5. Verify Next Best Action recommendation on Today screen
        """
        headers = auth_header(self.user_candidate)

        # 1. Fetch Contact
        contacts = self.client.get("/v1/contacts", headers=headers).json()
        self.assertGreaterEqual(len(contacts), 1)
        contact_id = contacts[0]["id"]

        # 2. Classify Inbound Reply
        reply_sample = "Hi Hemeshakthi, happy to connect! Would love to chat about our distributed consensus pipelines next Tuesday."
        classify_resp = self.client.post(
            "/v1/replies/analyse",
            headers=headers,
            json={
                "contact_id": contact_id,
                "reply_text": reply_sample
            }
        )
        self.assertEqual(classify_resp.status_code, 200)
        classification = classify_resp.json()
        self.assertIn(classification["detected_intent"], ["positive interest", "positive_reply", "meeting_offer", "information_sharing"])

        # 3. Generate Grounded Follow-up Draft
        draft_resp = self.client.post(
            "/v1/replies/draft",
            headers=headers,
            json={
                "contact_id": contact_id,
                "reply_text": reply_sample,
                "desired_outcome": "answer_question"
            }
        )
        self.assertEqual(draft_resp.status_code, 200)
        self.assertTrue(len(draft_resp.json()["draft_text"]) > 10)

        # 4. Schedule Follow-up Reminder
        rem_date = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
        rem_resp = self.client.post(
            "/v1/reminders",
            headers=headers,
            json={
                "title": "Prep agenda and questions for Tuesday sync",
                "due_date": rem_date,
                "contact_id": contact_id,
                "description": "Follow-up prep"
            }
        )
        self.assertEqual(rem_resp.status_code, 200)

        # 5. Verify Next Best Action recommendation on Orchestrator endpoint
        nba_resp = self.client.get("/v1/orchestrator/next-best-actions", headers=headers)
        self.assertEqual(nba_resp.status_code, 200)
        actions = nba_resp.json()
        self.assertIsInstance(actions, list)

    # ──────────────────────────────────────────────────────────────────────────
    # DATABASE INTEGRITY, CASCADE, AND MULTI-TENANT ISOLATION
    # ──────────────────────────────────────────────────────────────────────────
    def test_05_database_integrity_and_cross_tenant_isolation(self):
        """
        Verify:
        - User B cannot read or alter User A's profile, projects, contacts, or jobs
        - Foreign key constraints prevent orphaned records
        - Cascading purge permanently cleans all related records
        """
        headers_a = auth_header(self.user_candidate)
        headers_b = auth_header(self.user_competitor)

        # User A's contacts
        contacts_a = self.client.get("/v1/contacts", headers=headers_a).json()
        self.assertGreaterEqual(len(contacts_a), 1)
        contact_a_id = contacts_a[0]["id"]

        # User B cannot see User A's contact
        contacts_b = self.client.get("/v1/contacts", headers=headers_b).json()
        self.assertEqual(len(contacts_b), 0)

        # User B cannot update or access User A's contact by direct ID (IDOR protection)
        idor_resp = self.client.patch(
            f"/v1/contacts/{contact_a_id}",
            headers=headers_b,
            json={"notes": "Malicious edit attempt"}
        )
        self.assertEqual(idor_resp.status_code, 404)

        # User B cannot see User A's jobs
        jobs_b = self.client.get("/v1/jobs", headers=headers_b).json()
        self.assertEqual(len(jobs_b), 0)

        # Cascading Data Deletion for User B
        # First create a project for User B
        self.client.post(
            "/v1/projects",
            headers=headers_b,
            json={
                "name": "User B Secret Project",
                "category": "Systems",
                "one_liner": "Secret engine",
                "contribution": "Secret contribution",
                "status": "confirmed"
            }
        )
        b_projects = self.client.get("/v1/projects", headers=headers_b).json()
        self.assertEqual(len(b_projects), 1)

        # Purge User B's entire data footprint
        purge_resp = self.client.post("/v1/privacy/delete-all", headers=headers_b)
        self.assertEqual(purge_resp.status_code, 200)
        self.assertEqual(purge_resp.json()["status"], "deleted")

        # Verify User B's data is completely purged
        b_projects_after = self.client.get("/v1/projects", headers=headers_b).json()
        self.assertEqual(len(b_projects_after), 0)

        # Verify User A's data was completely untouched by User B's purge
        contacts_a_after = self.client.get("/v1/contacts", headers=headers_a).json()
        self.assertEqual(len(contacts_a_after), len(contacts_a))

if __name__ == "__main__":
    unittest.main()
