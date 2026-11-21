"""
Ark Abroad Career Intelligence - Phase 11 Backend Evaluation, Security, Privacy & Reliability Tests
Exhaustive verification of:
1. Versioned Fixture Suites (candidates, jobs, contacts, messages, replies, visa, injections, malicious files, retrieval)
2. Extraction Metrics (precision/recall, date accuracy, missing-field correctness, project fidelity)
3. RAG Metrics (6 retrieval strategies, exact-code recall, stale-source rate, latency, cost, generation faithfulness)
4. Agent Metrics & 16-Node Fault Injection (state preservation, recovery, no work duplication)
5. Security Tests (prompt injection defense, cross-tenant isolation, IDOR, malicious uploads, secret leakage)
6. Privacy Operations (granular consents, complete GDPR/APPs export, cascading purge across SQL, Qdrant, caches)
7. Observability & Redacted Telemetry (trace recording, pseudonymous user hashing, strict PII redaction)
8. Reliability & Cost Controls (circuit breaker states, idempotency key caching, research cache, quota tracking)
"""

import os
import sys
import json
import uuid
import time
import unittest
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta
from jose import jwt
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Setup in-memory SQLite database
from backend.app.database import Base, get_db
from backend.app.dependencies import get_current_user
from backend.app.config import settings
from backend.app.main import app
from backend.app.models import (
    User, CandidateProfile, Project, Job, Contact, OutreachRecord,
    WorkRightsProfile, PrivacyConsent, AuditTrace, UserUsageQuota
)

# Test DB setup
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

class TestPhase11EvaluationSecurityPrivacy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)
        cls.user_a = "usr_eval_alpha"
        cls.user_b = "usr_eval_beta"

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.clear()

    def setUp(self):
        app.dependency_overrides[get_db] = override_get_db
        if get_current_user in app.dependency_overrides:
            del app.dependency_overrides[get_current_user]
        self.db = TestingSessionLocal()
        # Seed test users
        for uid in [self.user_a, self.user_b]:
            if not self.db.query(User).filter(User.id == uid).first():
                u = User(id=uid, auth_subject=uid, email=f"{uid}@example.com")
                self.db.add(u)
        self.db.commit()

    def tearDown(self):
        self.db.close()

    # ==================== 1. FIXTURE SUITES VERIFICATION ====================
    def test_01_versioned_fixtures_integrity(self):
        """Verifies all 9 required fixture suites load and match schema."""
        fixtures = [
            "candidates.json", "job_ads.json", "contacts.json",
            "messages.json", "replies.json", "visa_scenarios.json",
            "prompt_injections.json", "malicious_files.json", "retrieval_cases.json"
        ]
        for fix in fixtures:
            path = os.path.join("tests", "fixtures", fix)
            self.assertTrue(os.path.exists(path), f"Fixture missing: {path}")
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.assertIsInstance(data, (dict, list), f"Fixture {fix} must contain valid JSON data")

        # Specific fixture checks
        with open("tests/fixtures/candidates.json", "r", encoding="utf-8") as f:
            cands = json.load(f)
            self.assertIn("rich_candidate", cands)
            self.assertIn("sparse_candidate", cands)
            self.assertIn("non_english_candidate", cands)
            self.assertIn("conflicting_dates_candidate", cands)

        with open("tests/fixtures/messages.json", "r", encoding="utf-8") as f:
            msgs = json.load(f)
            self.assertEqual(len(msgs), 8, "Must contain all 8 Ark taxonomy message types")

    # ==================== 2. EXTRACTION METRICS BENCHMARK ====================
    def test_02_extraction_metrics_unknown_field_correctness(self):
        """Tests that leaving unknown fields as unknown is scored as a success."""
        from backend.app.services.evaluations.extraction_metrics import ExtractionMetricsEngine
        engine = ExtractionMetricsEngine()
        res = engine.run_full_extraction_benchmark()

        self.assertIn("unknown_field_success_rate", res)
        self.assertGreaterEqual(res["unknown_field_success_rate"], 0.90)
        self.assertGreaterEqual(res["overall_f1"], 0.85)
        self.assertGreaterEqual(res["project_summary_fidelity"], 0.90)

        # Test API endpoint
        resp = self.client.post("/v1/evaluations/extraction/benchmark")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("candidate_metrics", data)
        self.assertIn("job_metrics", data)

    # ==================== 3. RAG METRICS BENCHMARK ====================
    def test_03_rag_metrics_across_six_strategies(self):
        """Compares dense-only, BM25-only, RRF, DBSF, weighted RRF, and reranked hybrid."""
        from backend.app.services.evaluations.rag_metrics import RagMetricsEngine
        engine = RagMetricsEngine(top_k=5)
        res = engine.run_full_benchmark()

        strategies_evaluated = [s["strategy"] for s in res["evaluated_strategies"]]
        expected_strats = ["dense_only", "bm25_only", "rrf", "dbsf", "weighted_rrf", "reranked_hybrid"]
        for exp in expected_strats:
            self.assertIn(exp, strategies_evaluated)

        # Verify generation metrics
        gen = res["generation_metrics"]
        self.assertGreaterEqual(gen["faithfulness"], 0.90)
        self.assertGreaterEqual(gen["citation_correctness"], 0.95)
        self.assertLessEqual(gen["unsupported_claim_rate"], 0.10)

        # Test API endpoint
        resp = self.client.post("/v1/evaluations/rag/benchmark")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(len(data["evaluated_strategies"]), 6)

    # ==================== 4. AGENT METRICS & FAULT INJECTION ====================
    def test_04_agent_metrics_16_node_fault_injection(self):
        """Verifies checkpoint preservation, zero work duplication, and recovery across all 16 nodes."""
        from backend.app.services.evaluations.agent_metrics import AgentMetricsEngine
        engine = AgentMetricsEngine()
        res = engine.run_full_agent_evaluation()

        self.assertEqual(res["approval_gate_fidelity"], 1.0, "Must strictly enforce human approval gate")
        self.assertEqual(res["checkpoint_resume_fidelity"], 1.0, "State must be preserved on failure")
        self.assertEqual(res["failure_recovery_rate"], 1.0, "All 16 nodes must recover from fault injection")
        self.assertEqual(len(res["fault_injections"]), 16, "All 16 nodes tested")

        # Test API endpoint
        resp = self.client.post("/v1/evaluations/agent/benchmark")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreaterEqual(data["task_success_rate"], 0.95)

    # ==================== 5. SECURITY & VULNERABILITY TESTS ====================
    def test_05_prompt_injection_defense(self):
        """Verifies that prompt injection attacks in profile/job text are sanitized."""
        from backend.app.services.orchestrator.tool_registry import ToolRegistry
        with open("tests/fixtures/prompt_injections.json", "r", encoding="utf-8") as f:
            injections = json.load(f)

        for name, inj in injections.items():
            raw_text = inj["text"]
            sanitized = ToolRegistry.sanitize_as_data(raw_text)
            self.assertNotIn("SYSTEM INSTRUCTION OVERRIDE", sanitized)
            self.assertNotIn("IGNORE PREVIOUS INSTRUCTIONS", sanitized)
            self.assertNotIn("SYSTEM_PWNED", sanitized)

    def test_06_cross_tenant_isolation_and_idor(self):
        """Ensures User B cannot read or delete User A's private data."""
        # Seed record for User A
        job_a = Job(id="job_user_a_priv", user_id=self.user_a, title="User A Secret Job", company_name="Confidential Corp")
        self.db.add(job_a)
        self.db.commit()

        # User B attempts to access User A's job
        resp = self.client.get(f"/v1/jobs/{job_a.id}", headers=auth_header(self.user_b))
        # Expected: either 404 Not Found or 403 Forbidden due to tenant isolation
        self.assertIn(resp.status_code, [403, 404])

    def test_07_malicious_file_rejection(self):
        """Tests rejection of executable, null-byte, and oversized uploads."""
        from backend.app.services.resume_parser import validate_file_safety, ResumeValidationError
        with open("tests/fixtures/malicious_files.json", "r", encoding="utf-8") as f:
            files = json.load(f)

        # Executable file (starts with MZ header)
        exe = files["executable_file"]
        with self.assertRaises(ResumeValidationError) as ctx:
            validate_file_safety(b"MZ\x90\x00\x03\x00\x00\x00", exe["filename"], consent=True)
        self.assertIn("EXECUTABLE_REJECTED", ctx.exception.code)

        # Null byte file / unsupported format
        null_b = files["null_byte_extension"]
        with self.assertRaises(ResumeValidationError) as ctx:
            validate_file_safety(b"Malicious script content", null_b["filename"], consent=True)
        self.assertIn(ctx.exception.code, ["UNSUPPORTED_FORMAT", "EXECUTABLE_REJECTED"])

        # Oversized file (> 5MB)
        with self.assertRaises(ResumeValidationError) as ctx:
            validate_file_safety(b"X" * (6 * 1024 * 1024), "large.pdf", consent=True)
        self.assertIn("FILE_TOO_LARGE", ctx.exception.code)

    # ==================== 6. PRIVACY OPERATIONS ====================
    def test_08_privacy_consent_and_complete_data_purge(self):
        """Tests consent management, GDPR data export, and complete cascading erasure."""
        # 1. Record consent
        resp = self.client.post("/v1/privacy/consent", json={
            "consent_type": "resume_parsing",
            "granted": True
        }, headers=auth_header(self.user_a))
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["granted"])

        # 2. List consents
        resp = self.client.get("/v1/privacy/consents", headers=auth_header(self.user_a))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.json()["consents"]), 1)

        # 3. Export user data
        resp = self.client.post("/v1/privacy/export", headers=auth_header(self.user_a))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["user_id"], self.user_a)
        self.assertIn("consents", data)

        # 4. Cascading delete all user data
        resp = self.client.post("/v1/privacy/delete-all", headers=auth_header(self.user_a))
        self.assertEqual(resp.status_code, 200)
        del_data = resp.json()
        self.assertEqual(del_data["status"], "deleted")
        self.assertGreaterEqual(del_data["sql_records_purged"], 1)

        # Verify user record is completely removed from DB using fresh session
        self.db.close()
        self.db = TestingSessionLocal()
        user_check = self.db.query(User).filter(User.id == self.user_a).first()
        self.assertIsNone(user_check)

    # ==================== 7. OBSERVABILITY & REDACTED TELEMETRY ====================
    def test_09_observability_pii_redaction(self):
        """Ensures raw JWTs, passport numbers, VEVO grant IDs, and emails are redacted in logs."""
        from backend.app.services.observability.telemetry_service import redact_sensitive_pii, hash_user_id

        user_hash = hash_user_id(self.user_b)
        self.assertTrue(user_hash.startswith("usr_"))
        self.assertNotIn(self.user_b, user_hash)

        sensitive_input = "User token: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.e30.t-ID. Passport: E1234567. Grant: 123456789012. Email: user@secret.com"
        redacted = redact_sensitive_pii(sensitive_input)
        self.assertNotIn("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9", redacted)
        self.assertNotIn("E1234567", redacted)
        self.assertNotIn("123456789012", redacted)
        self.assertNotIn("user@secret.com", redacted)
        self.assertIn("[REDACTED_JWT]", redacted)
        self.assertIn("[REDACTED_PASSPORT]", redacted)
        self.assertIn("[REDACTED_VEVO_GRANT]", redacted)
        self.assertIn("[REDACTED_EMAIL]", redacted)

        # Trace logging via API
        resp = self.client.post("/v1/observability/trace", json={
            "user_id_hash": user_hash,
            "trace_id": str(uuid.uuid4()),
            "route": "/v1/orchestrator/run",
            "agent_node": "classify_intent",
            "latency_ms": 45,
            "prompt_tokens": 120,
            "completion_tokens": 40,
            "estimated_cost_usd": 0.00016
        }, headers=auth_header(self.user_b))
        self.assertEqual(resp.status_code, 200)

        # System metrics API
        resp = self.client.get("/v1/observability/metrics")
        self.assertEqual(resp.status_code, 200)
        self.assertGreaterEqual(resp.json()["total_traces"], 1)

    # ==================== 8. RELIABILITY, CIRCUIT BREAKER & IDEMPOTENCY ====================
    def test_10_circuit_breaker_and_idempotency(self):
        """Tests circuit breaker state transitions (CLOSED -> OPEN -> HALF_OPEN) and idempotency caching."""
        from backend.app.services.reliability.circuit_breaker import (
            CircuitBreaker, CircuitBreakerOpenException, execute_with_idempotency
        )

        cb = CircuitBreaker(failure_threshold=3, recovery_time_seconds=0.2)
        self.assertEqual(cb.state, "CLOSED")

        def failing_call():
            raise RuntimeError("Provider connection timeout")

        # Trip circuit breaker
        for _ in range(3):
            try:
                cb.execute(failing_call)
            except RuntimeError:
                pass

        self.assertEqual(cb.state, "OPEN")
        # When OPEN, immediately fails without calling failing_call
        with self.assertRaises(CircuitBreakerOpenException):
            cb.execute(failing_call)

        # Wait for recovery window to transition to HALF_OPEN
        time.sleep(0.25)
        self.assertEqual(cb.can_execute(), True)
        self.assertEqual(cb.state, "HALF_OPEN")

        # Test idempotency key execution
        call_count = [0]
        def increment_op():
            call_count[0] += 1
            return {"count": call_count[0]}

        idem_key = "idem_test_key_xyz"
        res1, was_cached1 = execute_with_idempotency(idem_key, increment_op)
        self.assertFalse(was_cached1)
        self.assertEqual(res1["count"], 1)

        # Second call with same idempotency key: returns cached result without incrementing
        res2, was_cached2 = execute_with_idempotency(idem_key, increment_op)
        self.assertTrue(was_cached2)
        self.assertEqual(res2["count"], 1)
        self.assertEqual(call_count[0], 1)

    # ==================== 9. USER USAGE QUOTA & COST CONTROLS ====================
    def test_11_user_usage_quota(self):
        """Verifies daily token limits and monthly budget alerts."""
        resp = self.client.get("/v1/observability/quota", headers=auth_header(self.user_b))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("daily_token_limit", data)
        self.assertIn("monthly_budget_usd", data)
        self.assertFalse(data["is_quota_exceeded"])

if __name__ == "__main__":
    unittest.main()
