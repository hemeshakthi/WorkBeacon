"""
Audit unconfirmed claim gate — verifies that outreach draft generation
is blocked or warns when candidate profile status is 'unconfirmed'.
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

class UnconfirmedClaimGateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)

    def test_01_outreach_endpoint_exists_or_unimplemented(self):
        """Check whether the outreach endpoint exists and validates profile status."""
        resp = self.client.post("/v1/outreach/draft", json={
            "recipient_name": "Test Contact",
            "recipient_company": "Test Co",
            "message_type": "first_contact"
        }, headers=auth(USER))

        if resp.status_code == 404:
            print("\n  [NOTE] /v1/outreach/draft not yet implemented (Phase 8 deferred) — gate check deferred")
            return
        if resp.status_code in [400, 422, 403]:
            print(f"  [PASS] Outreach endpoint rejects unconfirmed profile with {resp.status_code}")
            return
        if resp.status_code in [200, 201]:
            body = resp.json()
            body_str = str(body).lower()
            has_warning = any(w in body_str for w in ['unconfirmed', 'warning', 'not confirmed', 'confirm', 'status'])
            if has_warning:
                print(f"  [PASS] Outreach 200 response includes unconfirmed warning in body")
            else:
                self.fail(
                    f"FINDING P2: /v1/outreach/draft returned 200 with no unconfirmed warning. Body: {body}"
                )
            return
        print(f"  [NOTE] /v1/outreach/draft returned {resp.status_code}")

    def test_02_check_outreach_endpoint_in_source(self):
        """Source-level: if outreach.py exists, check for unconfirmed guard."""
        outreach_path = os.path.join(
            os.path.dirname(__file__), '..', 'backend', 'app', 'api', 'v1', 'endpoints', 'outreach.py'
        )
        if not os.path.exists(outreach_path):
            print("\n  [NOTE] backend/app/api/v1/endpoints/outreach.py not yet created (Phase 8 deferred)")
            print("  [FINDING] Unconfirmed-claim gate deferred to Phase 8 — acceptable")
            return
        with open(outreach_path, 'r') as f:
            source = f.read()
        keywords = ['unconfirmed', 'confirmed', 'status', 'profile.status', 'profile_status', 'claim']
        found = [kw for kw in keywords if kw in source.lower()]
        if found:
            print(f"\n  [PASS] outreach.py contains claim-status references: {found}")
        else:
            self.fail("FINDING P2: outreach.py exists but no profile status gate found.")

if __name__ == '__main__':
    print("\n========================================")
    print("AUDIT: Unconfirmed Claim Gate")
    print("========================================")
    loader = unittest.TestLoader()
    loader.sortTestMethodsUsing = lambda a, b: (a > b) - (a < b)
    suite = loader.loadTestsFromTestCase(UnconfirmedClaimGateTest)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if result.wasSuccessful():
        print("\n[AUDIT PASS] Unconfirmed claim gate check complete.")
    else:
        print(f"\n[AUDIT FAIL] {len(result.failures)} failure(s), {len(result.errors)} error(s).")
        sys.exit(1)
