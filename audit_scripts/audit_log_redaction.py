"""
Audit log redaction — verifies that server log output does not contain
raw resume text, JWT tokens, or other sensitive data during normal operation.
"""
import sys, os, uuid, io, logging, unittest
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
JWT_TOKEN = make_jwt(USER)

class LogRedactionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)

    def _capture_logs(self, fn):
        """Capture stdout + logging output during fn()."""
        import contextlib
        log_capture = io.StringIO()
        handler = logging.StreamHandler(log_capture)
        handler.setLevel(logging.DEBUG)
        root_logger = logging.getLogger()
        root_logger.addHandler(handler)
        
        old_stdout = sys.stdout
        sys.stdout = log_capture
        try:
            fn()
        finally:
            sys.stdout = old_stdout
            root_logger.removeHandler(handler)
        
        return log_capture.getvalue()

    def test_01_jwt_not_logged_on_profile_request(self):
        def make_request():
            self.client.patch("/v1/me/profile", json={
                "name": "Redaction Test User",
                "summary": "This is a test summary for log redaction."
            }, headers=auth(USER))

        logs = self._capture_logs(make_request)
        # JWT token is a 3-part dot-separated base64 string, starts with "ey"
        # We check the specific token used in auth(USER) is not in logs
        token_prefix = JWT_TOKEN[:20]  # First 20 chars is enough to identify leakage
        self.assertNotIn(token_prefix, logs,
            f"SECURITY FINDING: JWT token appears in server logs! Prefix: {token_prefix}")
        print("\n  [PASS] JWT token not found in log output")

    def test_02_sensitive_pii_not_logged_verbatim(self):
        """Profile name and summary should not appear verbatim in debug logs."""
        UNIQUE_MARKER = f"AUDIT_MARKER_{uuid.uuid4().hex}"
        
        def make_request():
            self.client.patch("/v1/me/profile", json={
                "name": f"Candidate {UNIQUE_MARKER}",
                "summary": "No PII should appear in raw logs."
            }, headers=auth(USER))
        
        logs = self._capture_logs(make_request)
        # We use a unique random marker — if it appears verbatim in logs,
        # it means raw profile data is being logged (not acceptable for PII)
        # However, test framework itself may echo, so we check server log paths
        backend_logs = [l for l in logs.split('\n') 
                        if any(x in l for x in ['INFO', 'DEBUG', 'WARNING', 'ERROR', 'uvicorn', 'fastapi', 'ark'])]
        backend_log_str = '\n'.join(backend_logs)
        
        if UNIQUE_MARKER in backend_log_str:
            print(f"  [FINDING P2] Profile name appears in server log lines. Review log verbosity.")
        else:
            print(f"  [PASS] Profile PII marker not found in server-labelled log lines")

    def test_03_no_sk_ant_key_in_logs(self):
        """Check that no Anthropic API key pattern appears in log output."""
        def make_request():
            self.client.get("/v1/me/profile", headers=auth(USER))
        
        logs = self._capture_logs(make_request)
        self.assertNotIn('sk-ant-', logs,
            "SECURITY FINDING: Anthropic API key pattern 'sk-ant-' found in log output!")
        print("  [PASS] No 'sk-ant-' pattern in log output")

    def test_04_check_main_py_for_redaction_middleware(self):
        """Source check: does main.py or middleware attempt log sanitization?"""
        main_path = os.path.join(os.path.dirname(__file__), '..', 'backend', 'app', 'main.py')
        if not os.path.exists(main_path):
            print("\n  [NOTE] backend/app/main.py not found")
            return
        
        with open(main_path, 'r') as f:
            source = f.read()
        
        redaction_signals = ['redact', 'sanitize', 'filter', 'mask', 'logging', 'log_level', 'access_log']
        found = [s for s in redaction_signals if s in source.lower()]
        if found:
            print(f"\n  [PASS] main.py references log controls: {found}")
        else:
            print(f"  [NOTE] main.py has no explicit log redaction/filtering — verify log level is INFO not DEBUG in production")

if __name__ == '__main__':
    print("\n========================================")
    print("AUDIT: Log Redaction Check")
    print("========================================")
    loader = unittest.TestLoader()
    loader.sortTestMethodsUsing = lambda a, b: (a > b) - (a < b)
    suite = loader.loadTestsFromTestCase(LogRedactionTest)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if result.wasSuccessful():
        print("\n[AUDIT PASS] Log redaction checks passed.")
    else:
        print(f"\n[AUDIT FAIL] {len(result.failures)} failure(s), {len(result.errors)} error(s).")
        sys.exit(1)
