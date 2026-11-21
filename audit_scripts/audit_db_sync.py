"""
Audit DB round-trip sync — verifies that UI-layer API calls persist to DB
and reload correctly with correct profile versioning and stable IDs.
"""
import sys, os, uuid, unittest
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

USER = str(uuid.uuid4())

class DBRoundTripTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)
        cls.proj_id = None
        cls.initial_version = None
        cls.post_update_version = None

    def test_01_create_profile_returns_version(self):
        resp = self.client.patch("/v1/me/profile", json={
            "display_name": "Audit User",
            "headline": "QA Engineer",
            "summary": "Round-trip test subject"
        }, headers=auth(USER))
        self.assertIn(resp.status_code, [200, 201], resp.text)
        data = resp.json()
        version = data.get("version")
        self.assertIsNotNone(version, f"No version in profile response: {data}")
        self.__class__.initial_version = version
        print(f"\n  [PASS] Profile created with version={version}")

    def test_02_get_profile_returns_persisted_data(self):
        resp = self.client.get("/v1/me/profile", headers=auth(USER))
        self.assertIn(resp.status_code, [200, 201], resp.text)
        data = resp.json()
        self.assertEqual(data.get("display_name"), "Audit User",
            f"Display name not persisted. Got: {data.get('display_name')}")
        self.assertEqual(data.get("headline"), "QA Engineer",
            f"Headline not persisted. Got: {data.get('headline')}")
        print(f"  [PASS] GET /v1/me/profile returns persisted display_name and headline")

    def test_03_update_profile_increments_version(self):
        resp = self.client.patch("/v1/me/profile", json={
            "summary": "Updated summary for version increment test"
        }, headers=auth(USER))
        self.assertIn(resp.status_code, [200, 201], resp.text)
        data = resp.json()
        new_version = data.get("version")
        self.assertIsNotNone(new_version, "No version after update")
        self.assertGreater(new_version, self.__class__.initial_version,
            f"Version did not increment: was {self.__class__.initial_version}, now {new_version}")
        self.__class__.post_update_version = new_version
        print(f"  [PASS] Profile version incremented: {self.__class__.initial_version} → {new_version}")

    def test_04_create_project_returns_stable_uuid(self):
        resp = self.client.post("/v1/projects", json={
            "name": "LedgerMesh",
            "category": "Distributed Ledger",
            "one_liner": "Multi-party settlement mesh",
            "contribution": "Designed consensus layer",
            "technologies": ["Go", "gRPC"],
            "proof_links": [],
            "use_in_outreach": True,
            "status": "confirmed"
        }, headers=auth(USER))
        self.assertIn(resp.status_code, [200, 201], resp.text)
        data = resp.json()
        proj_id = data.get("project_id") or data.get("id")
        self.assertIsNotNone(proj_id, f"No project_id in response: {data}")
        # Validate it looks like a stable ID (UUID or prefixed string)
        self.assertTrue(len(str(proj_id)) >= 8,
            f"project_id looks unstable or too short: {proj_id}")
        self.__class__.proj_id = proj_id
        print(f"  [PASS] Project created with stable ID: {proj_id}")

    def test_05_project_persists_in_list(self):
        if not self.__class__.proj_id:
            self.skipTest("No proj_id from test_04")
        resp = self.client.get("/v1/projects", headers=auth(USER))
        self.assertIn(resp.status_code, [200, 201], resp.text)
        data = resp.json()
        projects = data if isinstance(data, list) else data.get("projects", [])
        ids = [p.get("project_id") or p.get("id") for p in projects]
        self.assertIn(self.__class__.proj_id, ids,
            f"Project not found in GET /v1/projects list. Got IDs: {ids}")
        print(f"  [PASS] Project appears in GET /v1/projects list")

    def test_06_profile_version_consistent_across_reads(self):
        resp1 = self.client.get("/v1/me/profile", headers=auth(USER))
        resp2 = self.client.get("/v1/me/profile", headers=auth(USER))
        self.assertIn(resp1.status_code, [200, 201])
        self.assertIn(resp2.status_code, [200, 201])
        v1 = resp1.json().get("version")
        v2 = resp2.json().get("version")
        self.assertEqual(v1, v2, f"Profile version inconsistent across reads: {v1} vs {v2}")
        print(f"  [PASS] Profile version consistent across reads: {v1}")

    def test_07_project_id_stable_across_multiple_requests(self):
        if not self.__class__.proj_id:
            self.skipTest("No proj_id from test_04")
        # Request projects list twice, verify same ID both times
        for i in range(2):
            resp = self.client.get("/v1/projects", headers=auth(USER))
            data = resp.json()
            projects = data if isinstance(data, list) else data.get("projects", [])
            ids = [p.get("project_id") or p.get("id") for p in projects]
            self.assertIn(self.__class__.proj_id, ids,
                f"[Request {i+1}] Project ID not stable: {self.__class__.proj_id}")
        print(f"  [PASS] project_id {self.__class__.proj_id} stable across multiple requests")

if __name__ == '__main__':
    print("\n========================================")
    print("AUDIT: Database Round-Trip Sync")
    print("========================================")
    loader = unittest.TestLoader()
    loader.sortTestMethodsUsing = lambda a, b: (a > b) - (a < b)
    suite = loader.loadTestsFromTestCase(DBRoundTripTest)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if result.wasSuccessful():
        print("\n[AUDIT PASS] All DB round-trip checks passed.")
    else:
        print(f"\n[AUDIT FAIL] {len(result.failures)} failure(s), {len(result.errors)} error(s).")
        sys.exit(1)
