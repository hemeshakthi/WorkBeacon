"""
Phase 2 Backend Integration Test Suite
Tests FastAPI versioned endpoints with Supabase JWT authentication.
"""

import sys
import os
import unittest
from datetime import datetime, timezone, timedelta
from jose import jwt
from fastapi.testclient import TestClient

# Ensure workspace root is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.app.config import settings
from backend.app.database import engine, Base
from backend.app.main import app

def make_test_jwt(user_id: str, email: str = "test@arkabroad.com"):
    payload = {
        "sub": user_id,
        "email": email,
        "role": "authenticated",
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(hours=2)
    }
    return jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

class TestPhase2Backend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reset database tables to ensure clean, isolated test environment
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)
        cls.user_id = "user-test-hemeshakthi-001"
        cls.token = make_test_jwt(cls.user_id, "hemeshakthi@example.com")
        cls.headers = {"Authorization": f"Bearer {cls.token}"}

    def test_01_health_check(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "healthy")

    def test_02_unauthenticated_request_rejected(self):
        res = self.client.get("/v1/me/profile")
        self.assertEqual(res.status_code, 401)

    def test_03_profile_lifecycle(self):
        # GET profile
        res = self.client.get("/v1/me/profile", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["user_id"], self.user_id)
        self.assertEqual(data["display_name"], "Hemeshakthi K M")

        # PATCH profile
        patch_res = self.client.patch(
            "/v1/me/profile",
            headers=self.headers,
            json={"headline": "Updated Staff Backend Engineer"}
        )
        self.assertEqual(patch_res.status_code, 200)
        self.assertEqual(patch_res.json()["headline"], "Updated Staff Backend Engineer")
        self.assertEqual(patch_res.json()["version"], 2)

    def test_04_project_evidence_creation(self):
        proj_payload = {
            "name": "TraceGuard OS",
            "category": "Transaction Integrity & Forensic Platform",
            "one_liner": "Forensic webhook event ordering and idempotency engine",
            "contribution": "Engineered point-in-time event replay and temporal validation",
            "technologies": ["Python", "FastAPI", "PostgreSQL"],
            "proof_links": ["https://github.com/hemeshakthi/traceguard-os"],
            "use_in_outreach": True
        }
        res = self.client.post("/v1/projects", headers=self.headers, json=proj_payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["name"], "TraceGuard OS")
        self.assertEqual(data["user_id"], self.user_id)

    def test_05_work_rights_and_shift_logging(self):
        # GET work rights
        res = self.client.get("/v1/work-rights/profile", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["visa_subclass"], "500")
        self.assertEqual(res.json()["fortnight_hour_limit"], 48)

        # POST shift under Condition 8105
        shift_payload = {
            "employer_label": "Campus Research Assistant",
            "shift_date": "2026-11-15",
            "hours": 12.5
        }
        shift_res = self.client.post("/v1/work-rights/shifts", headers=self.headers, json=shift_payload)
        self.assertEqual(shift_res.status_code, 200)
        self.assertEqual(shift_res.json()["hours"], 12.5)

    def test_06_job_capture_and_analysis(self):
        job_payload = {
            "title": "Backend Platform Engineer",
            "company_name": "Canva",
            "raw_text": "We need a backend engineer proficient in Python, PostgreSQL, and distributed streaming."
        }
        res = self.client.post("/v1/jobs/capture", headers=self.headers, json=job_payload)
        self.assertEqual(res.status_code, 200)
        job_id = res.json()["job_id"]

        # Analyse job
        analysis_res = self.client.post(f"/v1/jobs/{job_id}/analyse", headers=self.headers)
        self.assertEqual(analysis_res.status_code, 200)
        data = analysis_res.json()
        self.assertEqual(data["sponsorship_statement"], "not_stated")
        self.assertTrue(len(data["requirements"]) >= 3)

    def test_07_contact_crm_lifecycle(self):
        contact_payload = {
            "name": "Sarah Chen",
            "role": "Engineering Lead",
            "company": "Atlassian",
            "notes": "Discussed distributed consensus and Kubernetes coordinator"
        }
        res = self.client.post("/v1/contacts", headers=self.headers, json=contact_payload)
        self.assertEqual(res.status_code, 200)
        contact_id = res.json()["id"]
        self.assertEqual(res.json()["stage"], "Researched")

        # Advance stage
        stage_res = self.client.patch(
            f"/v1/contacts/{contact_id}/stage",
            headers=self.headers,
            json={"stage": "Contacted"}
        )
        self.assertEqual(stage_res.status_code, 200)
        self.assertEqual(stage_res.json()["stage"], "Contacted")

    def test_08_outreach_draft_with_quality_gate(self):
        draft_payload = {
            "recipient_name": "Sarah Chen",
            "company_name": "Atlassian",
            "message_type": "Informational first contact",
            "tone": "Neutral",
            "shared_context": "distributed consensus coordinator"
        }
        res = self.client.post("/v1/outreach/draft", headers=self.headers, json=draft_payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["validation_passed"])
        self.assertEqual(data["question_count"], 1)
        self.assertTrue(40 <= data["word_count"] <= 120)

    def test_09_today_actions_queue(self):
        res = self.client.get("/v1/today/actions", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(len(data["cards"]) >= 3)
        self.assertEqual(data["cards"][0]["priority"], 1)

if __name__ == "__main__":
    unittest.main()
