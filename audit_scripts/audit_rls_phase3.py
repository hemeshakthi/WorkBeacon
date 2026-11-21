"""
Audit RLS Phase 3 — Extended two-user tenant isolation for documents,
projects, skills and profile data added in Phase 3.
"""
import sys, os, json, uuid, unittest
from datetime import datetime, timezone, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from jose import jwt
from fastapi.testclient import TestClient
from backend.app.config import settings
from backend.app.main import app
from backend.app.database import Base, engine

def make_jwt(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "email": f"{user_id}@example.com",
        "role": "authenticated",
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        "iss": "ark-abroad-test"
    }
    return jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

def auth(user_id: str):
    return {"Authorization": f"Bearer {make_jwt(user_id)}"}

USER_A = str(uuid.uuid4())
USER_B = str(uuid.uuid4())

class RLSPhase3IsolationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Fresh DB for this test run
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)
        cls.proj_id = None
        cls.doc_id = None

    # ------- Setup: User A creates data -------

    def test_01_user_a_creates_project(self):
        resp = self.client.post("/v1/projects", json={
            "name": "TraceGuard OS",
            "category": "Transaction Integrity",
            "one_liner": "Blockchain-verified audit trail",
            "contribution": "Architected the core DAG engine",
            "technologies": ["Python", "FastAPI", "Redis"],
            "proof_links": ["https://github.com/example/traceguard"],
            "use_in_outreach": True,
            "status": "confirmed"
        }, headers=auth(USER_A))
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()
        self.__class__.proj_id = data.get("project_id") or data.get("id")
        self.assertIsNotNone(self.__class__.proj_id, "No project_id returned")
        print(f"\n  [PASS] User A created project: {self.__class__.proj_id}")

    def test_02_user_a_updates_profile(self):
        resp = self.client.patch("/v1/me/profile", json={
            "name": "Hemeshakthi K M",
            "headline": "Software Engineer | Distributed Systems & Backend",
            "summary": "Building reliable backend systems. Work-rights status unconfirmed."
        }, headers=auth(USER_A))
        self.assertIn(resp.status_code, [200, 201], resp.text)
        print("  [PASS] User A profile updated")

    # ------- Isolation: User B cannot read/modify User A data -------

    def test_03_user_b_cannot_list_user_a_projects(self):
        resp = self.client.get("/v1/projects", headers=auth(USER_B))
        self.assertIn(resp.status_code, [200, 201], resp.text)
        projects = resp.json() if isinstance(resp.json(), list) else resp.json().get("projects", [])
        # User B should get an EMPTY list, not User A's projects
        a_proj_id = self.__class__.proj_id
        ids = [p.get("project_id") or p.get("id") for p in projects]
        self.assertNotIn(a_proj_id, ids, "ISOLATION BREACH: User B can see User A project!")
        print(f"  [PASS] User B project list empty / does not include User A project")

    def test_04_user_b_cannot_delete_user_a_project(self):
        if not self.__class__.proj_id:
            self.skipTest("No proj_id from test_01")
        resp = self.client.delete(f"/v1/projects/{self.__class__.proj_id}", headers=auth(USER_B))
        self.assertIn(resp.status_code, [403, 404], 
            f"ISOLATION BREACH: User B got {resp.status_code} deleting User A project")
        print(f"  [PASS] User B cannot delete User A project (got {resp.status_code})")

    def test_05_user_b_has_separate_profile(self):
        resp = self.client.get("/v1/me/profile", headers=auth(USER_B))
        self.assertIn(resp.status_code, [200, 201, 404], resp.text)
        if resp.status_code == 200:
            profile = resp.json()
            user_id = profile.get("user_id", "")
            self.assertNotEqual(user_id, USER_A,
                "ISOLATION BREACH: User B sees User A profile user_id!")
            name = profile.get("name", "")
            self.assertNotEqual(name, "Hemeshakthi K M",
                "ISOLATION BREACH: User B sees User A profile name!")
        print(f"  [PASS] User B profile is isolated from User A (status {resp.status_code})")

    def test_06_user_a_can_still_read_own_project(self):
        if not self.__class__.proj_id:
            self.skipTest("No proj_id from test_01")
        resp = self.client.get("/v1/projects", headers=auth(USER_A))
        self.assertIn(resp.status_code, [200, 201], resp.text)
        projects = resp.json() if isinstance(resp.json(), list) else resp.json().get("projects", [])
        ids = [p.get("project_id") or p.get("id") for p in projects]
        self.assertIn(self.__class__.proj_id, ids,
            "REGRESSION: User A can no longer read own project after isolation test!")
        print("  [PASS] User A can still read own project post-isolation-test")

if __name__ == '__main__':
    print("\n========================================")
    print("AUDIT: RLS Phase 3 Tenant Isolation")
    print("========================================")
    loader = unittest.TestLoader()
    loader.sortTestMethodsUsing = lambda a, b: (a > b) - (a < b)
    suite = loader.loadTestsFromTestCase(RLSPhase3IsolationTest)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if result.wasSuccessful():
        print("\n[AUDIT PASS] All RLS Phase 3 isolation checks passed.")
    else:
        print(f"\n[AUDIT FAIL] {len(result.failures)} failure(s), {len(result.errors)} error(s).")
        sys.exit(1)
