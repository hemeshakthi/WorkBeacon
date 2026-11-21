"""
Phase 2 Tenant Isolation & RLS Proof Test Suite
Verifies that User A and User B cannot read, modify, or delete each other's records.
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
from backend.app.main import app

def make_test_jwt(user_id: str, email: str):
    payload = {
        "sub": user_id,
        "email": email,
        "role": "authenticated",
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(hours=2)
    }
    return jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

class TestTenantIsolation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

        # Tenant Alpha
        cls.user_a_id = "user-tenant-alpha-1111"
        cls.token_a = make_test_jwt(cls.user_a_id, "alpha@candidate.com")
        cls.headers_a = {"Authorization": f"Bearer {cls.token_a}"}

        # Tenant Beta (Adversary / Independent Tenant)
        cls.user_b_id = "user-tenant-beta-2222"
        cls.token_b = make_test_jwt(cls.user_b_id, "beta@candidate.com")
        cls.headers_b = {"Authorization": f"Bearer {cls.token_b}"}

    def test_01_project_isolation(self):
        # User A creates a proprietary project
        res_a = self.client.post(
            "/v1/projects",
            headers=self.headers_a,
            json={
                "name": "Secret Proprietary Core",
                "category": "Backend",
                "one_liner": "Confidential core engine",
                "contribution": "Core architecture",
                "technologies": ["Python"],
                "proof_links": [],
                "use_in_outreach": False
            }
        )
        self.assertEqual(res_a.status_code, 200)
        proj_a_id = res_a.json()["id"]

        # User B queries projects
        res_b = self.client.get("/v1/projects", headers=self.headers_b)
        self.assertEqual(res_b.status_code, 200)
        user_b_project_ids = [p["id"] for p in res_b.json()]

        # User A's project MUST NOT appear in User B's list
        self.assertNotIn(proj_a_id, user_b_project_ids, "CRITICAL LEAK: User B can see User A's project!")

    def test_02_contact_crm_isolation(self):
        # User A creates a sensitive networking contact
        res_a = self.client.post(
            "/v1/contacts",
            headers=self.headers_a,
            json={
                "name": "Confidential Hiring Partner",
                "role": "VP Engineering",
                "company": "Top Tier Tech",
                "notes": "Agreed to discuss confidential senior opportunity"
            }
        )
        self.assertEqual(res_a.status_code, 200)
        contact_a_id = res_a.json()["id"]

        # User B lists contacts
        res_b = self.client.get("/v1/contacts", headers=self.headers_b)
        self.assertEqual(res_b.status_code, 200)
        user_b_contact_ids = [c["id"] for c in res_b.json()]
        self.assertNotIn(contact_a_id, user_b_contact_ids, "CRITICAL LEAK: User B can view User A's contacts!")

        # User B attempts to maliciously update User A's contact stage
        attack_res = self.client.patch(
            f"/v1/contacts/{contact_a_id}/stage",
            headers=self.headers_b,
            json={"stage": "Closed"}
        )
        # Must return 404 Not Found (or 403 Forbidden)
        self.assertEqual(attack_res.status_code, 404, "SECURITY BREACH: User B modified User A's contact record!")

    def test_03_work_shifts_isolation(self):
        # User A records a student work shift
        shift_a = self.client.post(
            "/v1/work-rights/shifts",
            headers=self.headers_a,
            json={
                "employer_label": "Confidential Employer A",
                "shift_date": "2026-11-20",
                "hours": 8.0
            }
        )
        self.assertEqual(shift_a.status_code, 200)
        shift_a_id = shift_a.json()["id"]

        # User B queries shifts
        shifts_b = self.client.get("/v1/work-rights/shifts", headers=self.headers_b)
        self.assertEqual(shifts_b.status_code, 200)
        user_b_shift_ids = [s["id"] for s in shifts_b.json()]
        self.assertNotIn(shift_a_id, user_b_shift_ids, "CRITICAL LEAK: User B can view User A's private work shifts!")

    def test_04_data_deletion_scope(self):
        # User B requests full deletion of their data
        del_b = self.client.delete("/v1/me/data", headers=self.headers_b)
        self.assertEqual(del_b.status_code, 200)

        # User A's profile must remain completely intact
        prof_a = self.client.get("/v1/me/profile", headers=self.headers_a)
        self.assertEqual(prof_a.status_code, 200)
        self.assertEqual(prof_a.json()["user_id"], self.user_a_id, "User A's profile was affected by User B's deletion!")

if __name__ == "__main__":
    unittest.main()
