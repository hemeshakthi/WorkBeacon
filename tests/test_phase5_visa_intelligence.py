"""
Ark Abroad Career Intelligence - Phase 5 Comprehensive Integration Tests
Tests Australian Visa & Work-Rights Intelligence:
- Versioned official sources registry & SHA-256 checksums
- Authoritative VEVO verification state (no credential scraping)
- Condition 8105 fortnight window calculation (Monday-start, overlapping fortnights)
- Multi-employer shift aggregation and planning thresholds (75%, 90%, 100%)
- Scheduled break and research degree exemptions
- Fair Work Act 2009 s.12 vocational placement & internship analyzer
- Pathway explorer (500, 485, 482, 186, 189, 190, 491)
- Deterministic sourced Q&A with blocker questions and legal boundaries
- Multi-tenant isolation on profiles and shifts
"""

import sys
import os
import unittest
from datetime import datetime, timezone, timedelta, date
from jose import jwt
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.app.config import settings
from backend.app.database import engine, Base, SessionLocal
from backend.app.main import app
from backend.app.models import WorkRightsProfile, WorkShift, Source, VisaRule
from backend.app.services.source_registry import seed_official_sources, CANONICAL_SOURCES
from backend.app.services.hours_tracker import (
    calculate_fortnight_windows,
    get_fortnight_window_for_date,
    is_date_in_scheduled_break
)
from backend.app.services.internship_analyzer import analyze_internship_posting
from backend.app.services.pathway_explorer import get_pathway_summary, answer_visa_question, PATHWAY_CATALOG

def make_test_jwt(user_id: str, email: str = "test@arkabroad.com"):
    payload = {
        "sub": user_id,
        "email": email,
        "role": "authenticated",
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(hours=2)
    }
    return jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

class TestPhase5VisaIntelligence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)

        cls.user_a = "user-phase5-candidate-001"
        cls.user_b = "user-phase5-candidate-002"

        cls.token_a = make_test_jwt(cls.user_a, "candidate_a@example.com")
        cls.token_b = make_test_jwt(cls.user_b, "candidate_b@example.com")

        cls.headers_a = {"Authorization": f"Bearer {cls.token_a}"}
        cls.headers_b = {"Authorization": f"Bearer {cls.token_b}"}

        # Seed sources in DB
        db = SessionLocal()
        seed_official_sources(db)
        db.close()

    # ==================== 1. OFFICIAL SOURCES & CHECKSUMS ====================

    def test_01_official_sources_registry(self):
        """Official sources must contain 10 versioned items with non-empty SHA-256 checksums."""
        res = self.client.get("/v1/sources", headers=self.headers_a)
        self.assertEqual(res.status_code, 200)
        sources = res.json()
        self.assertGreaterEqual(len(sources), 10)

        # Check required official bodies
        publishers = {s["publisher"] for s in sources}
        self.assertIn("Department of Home Affairs", publishers)
        self.assertIn("Federal Register of Legislation", publishers)
        self.assertIn("Fair Work Ombudsman", publishers)
        self.assertIn("Jobs and Skills Australia", publishers)

        # Verify checksums and URLs
        for s in sources:
            self.assertTrue(len(s["content_hash"]) == 64, f"Invalid SHA-256 hash for {s['id']}")
            self.assertTrue(s["url"].startswith("https://"))
            self.assertTrue(s["exact_passage"])

    def test_02_source_retrieval_by_id(self):
        """Specific source retrieval returns exact text passage and metadata."""
        res = self.client.get("/v1/sources/cond-8105", headers=self.headers_a)
        self.assertEqual(res.status_code, 200)
        source = res.json()
        self.assertIn("8105", source["id"])
        self.assertIn("48 hours", source["exact_passage"])
        self.assertIn("Monday", source["exact_passage"])

    # ==================== 2. WORK RIGHTS PROFILE & VEVO VERIFICATION ====================

    def test_03_work_rights_profile_initial_and_update(self):
        """Candidate profile gets created with defaults and updates respecting validation."""
        res = self.client.get("/v1/work-rights/profile", headers=self.headers_a)
        self.assertEqual(res.status_code, 200)
        p = res.json()
        self.assertEqual(p["visa_subclass"], "500")
        self.assertEqual(p["verification_status"], "unverified")

        # Update profile
        update_data = {
            "current_location": "Onshore Australia",
            "course_status": "in_session",
            "term_start_date": "2026-07-20",
            "term_end_date": "2026-11-28",
            "scheduled_breaks": [
                {"start": "2026-11-29", "end": "2027-02-15", "description": "Summer break"}
            ],
            "is_research_degree": False,
            "mandatory_placement": False
        }
        res_update = self.client.patch("/v1/work-rights/profile", json=update_data, headers=self.headers_a)
        self.assertEqual(res_update.status_code, 200)
        updated = res_update.json()
        self.assertEqual(updated["current_location"], "Onshore Australia")
        self.assertEqual(updated["course_status"], "in_session")
        self.assertEqual(len(updated["scheduled_breaks"]), 1)

    def test_04_vevo_verification_recording(self):
        """User records authoritative VEVO verification without transmitting credentials."""
        payload = {
            "verification_date": "2026-11-20",
            "notes": "Verified active 500 visa with Condition 8105 via Home Affairs VEVO system."
        }
        res = self.client.post("/v1/work-rights/profile/verify-vevo", json=payload, headers=self.headers_a)
        self.assertEqual(res.status_code, 200)
        verified = res.json()
        self.assertEqual(verified["verification_status"], "verified")
        self.assertEqual(verified["verification_date"], "2026-11-20")
        self.assertIn("VEVO", verified["verification_notes"])

    def test_05_multi_tenant_profile_isolation(self):
        """User B cannot see or overwrite User A's work rights profile or verification state."""
        res_b = self.client.get("/v1/work-rights/profile", headers=self.headers_b)
        self.assertEqual(res_b.status_code, 200)
        p_b = res_b.json()
        # User B has unverified default profile
        self.assertEqual(p_b["user_id"], self.user_b)
        self.assertEqual(p_b["verification_status"], "unverified")

    # ==================== 3. CONDITION 8105 FORTNIGHT & HOURS TRACKER ====================

    def test_06_fortnight_window_calculation_monday_start(self):
        """Fortnights must strictly begin on Monday per Migration Regulations 1994."""
        # 2026-11-18 is Wednesday -> Monday of that week is 2026-11-16
        target_date = date(2026, 11, 18)
        w_start, w_end = get_fortnight_window_for_date(target_date)
        self.assertEqual(w_start.weekday(), 0)  # Monday
        self.assertEqual(w_start, date(2026, 11, 16))
        # 14 days later ending Sunday
        self.assertEqual(w_end, date(2026, 11, 29))
        self.assertEqual((w_end - w_start).days, 13)

    def test_07_shift_logging_multi_employer_aggregation(self):
        """Shifts from multiple employers in the same fortnight must aggregate correctly."""
        # Log Shift 1: Employer A
        s1 = self.client.post("/v1/work-rights/shifts", json={
            "employer": "Atlassian",
            "shift_date": "2026-11-16",
            "start_time": "09:00",
            "end_time": "17:00",
            "unpaid_break_minutes": 60,
            "hours": 7.0
        }, headers=self.headers_a)
        self.assertEqual(s1.status_code, 200)

        # Log Shift 2: Employer B (Campus IT)
        s2 = self.client.post("/v1/work-rights/shifts", json={
            "employer": "Campus IT Support",
            "shift_date": "2026-11-18",
            "start_time": "10:00",
            "end_time": "18:00",
            "unpaid_break_minutes": 60,
            "hours": 7.0
        }, headers=self.headers_a)
        self.assertEqual(s2.status_code, 200)

        # Log Shift 3: Employer C (Freelance Lab)
        s3 = self.client.post("/v1/work-rights/shifts", json={
            "employer": "AI Research Lab",
            "shift_date": "2026-11-20",
            "start_time": "09:00",
            "end_time": "17:30",
            "unpaid_break_minutes": 30,
            "hours": 8.0
        }, headers=self.headers_a)
        self.assertEqual(s3.status_code, 200)

        # Total hours in active cycle: 7 + 7 + 8 = 22 hours
        calc_res = self.client.get("/v1/work-rights/calculator?reference_date=2026-11-18", headers=self.headers_a)
        self.assertEqual(calc_res.status_code, 200)
        calc = calc_res.json()
        self.assertAlmostEqual(calc["total_hours_used"], 22.0)
        self.assertEqual(calc["status"], "normal")
        self.assertEqual(len(calc["employer_breakdown"]), 3)
        self.assertEqual(calc["employer_breakdown"]["Atlassian"], 7.0)
        self.assertEqual(calc["employer_breakdown"]["Campus IT Support"], 7.0)
        self.assertEqual(calc["employer_breakdown"]["AI Research Lab"], 8.0)

    def test_08_overlapping_fortnight_and_threshold_alerts(self):
        """Calculates contiguous overlapping fortnights (Week N-1 to N vs Week N to N+1) and triggers alerts."""
        # Add additional hours to push past 75% (36 hrs)
        self.client.post("/v1/work-rights/shifts", json={
            "employer": "Atlassian",
            "shift_date": "2026-11-23",
            "hours": 16.0
        }, headers=self.headers_a)
        # Total now: 22 + 16 = 38 hrs -> 79.1% -> planning_caution (75%-90%)
        calc_38 = self.client.get("/v1/work-rights/calculator?reference_date=2026-11-18", headers=self.headers_a).json()
        self.assertEqual(calc_38["status"], "planning_caution")
        self.assertIn("Planning Caution", calc_38["alert_message"])

        # Add hours to reach critical threshold (>43.2h, 90%)
        self.client.post("/v1/work-rights/shifts", json={
            "employer": "Atlassian",
            "shift_date": "2026-11-25",
            "hours": 7.0
        }, headers=self.headers_a)
        # Total now: 38 + 7 = 45 hrs -> 93.7% -> critical_threshold
        calc_45 = self.client.get("/v1/work-rights/calculator?reference_date=2026-11-18", headers=self.headers_a).json()
        self.assertEqual(calc_45["status"], "critical_threshold")

        # Add hours to exceed limit (>48h)
        self.client.post("/v1/work-rights/shifts", json={
            "employer": "Atlassian",
            "shift_date": "2026-11-26",
            "hours": 5.0
        }, headers=self.headers_a)
        # Total now: 45 + 5 = 50 hrs -> 104% -> limit_exceeded
        calc_50 = self.client.get("/v1/work-rights/calculator?reference_date=2026-11-18", headers=self.headers_a).json()
        self.assertEqual(calc_50["status"], "limit_exceeded")
        self.assertGreater(calc_50["total_hours_used"], 48.0)

        # Check overlapping windows exist
        self.assertTrue(any("window_a" in k for k in calc_50["overlapping_windows"]))
        self.assertTrue(any("window_b" in k for k in calc_50["overlapping_windows"]))

    def test_09_scheduled_break_unlimited_hours(self):
        """During an official scheduled break, unlimited hours apply."""
        # 2026-12-15 is inside the scheduled summer break (2026-11-29 to 2027-02-15)
        calc_break = self.client.get("/v1/work-rights/calculator?reference_date=2026-12-15", headers=self.headers_a).json()
        self.assertTrue(calc_break["is_scheduled_break"])
        self.assertEqual(calc_break["status"], "scheduled_break_unlimited")
        self.assertIn("Unlimited hours", calc_break["alert_message"])

    def test_10_shift_deletion_and_isolation(self):
        """User A can delete their shifts, and User B cannot access or delete User A's shifts."""
        shifts_a = self.client.get("/v1/work-rights/shifts", headers=self.headers_a).json()
        shift_id = shifts_a[0]["id"]

        # User B attempts to delete User A's shift -> 404 Not Found
        del_b = self.client.delete(f"/v1/work-rights/shifts/{shift_id}", headers=self.headers_b)
        self.assertEqual(del_b.status_code, 404)

        # User A deletes their own shift -> 200 OK
        del_a = self.client.delete(f"/v1/work-rights/shifts/{shift_id}", headers=self.headers_a)
        self.assertEqual(del_a.status_code, 200)

    # ==================== 4. FAIR WORK INTERNSHIP ANALYZER ====================

    def test_11_unpaid_internship_analysis_fair_work_criteria(self):
        """Unpaid ad without course placement wording triggers Fair Work s.12 flags and caution."""
        ad_text = """
        Software Engineering Intern (Unpaid)
        We are seeking an ambitious software engineer to join our fast-paced startup.
        You will ship code, manage databases, and be responsible for client deliverables.
        Hours: 25 hours per week.
        Location: Sydney, NSW.
        Unpaid volunteer internship.
        """
        res = self.client.post("/v1/work-rights/internship/review", json={"ad_text": ad_text}, headers=self.headers_a)
        self.assertEqual(res.status_code, 200)
        review = res.json()

        self.assertEqual(review["payment_status"], "unpaid")
        self.assertFalse(review["vocational_placement_criteria"]["course_requirement_mentioned"])
        self.assertEqual(review["vocational_placement_criteria"]["observation_vs_productive_work"], "productive_work_indicated")
        self.assertIn("Fair Work Act 2009 s.12", review["award_references"])

        # Never outputs legal verdict
        self.assertNotIn("this ad is illegal", review["guidance_summary"].lower())
        self.assertIn("does not declare an arrangement legal or illegal", review["disclaimer"])
        self.assertTrue(review["fair_work_guidance_url"].startswith("https://www.fairwork.gov.au"))

    def test_12_vocational_placement_compliant_wording(self):
        """Ad with course requirement and tertiary enrollment recognized as potential vocational placement."""
        ad_text = """
        University Student Placement - Work Integrated Learning (WIL)
        Must be currently enrolled in an Australian university degree requiring a vocational placement for academic credit.
        Observation, mentorship and guided project experience.
        Duration: 15 hours per week during semester.
        """
        review = analyze_internship_posting(ad_text)
        self.assertTrue(review["vocational_placement_criteria"]["course_requirement_mentioned"])
        self.assertTrue(review["vocational_placement_criteria"]["authorized_institution_mentioned"])
        self.assertEqual(review["vocational_placement_criteria"]["observation_vs_productive_work"], "observational_indicated")

    def test_13_paid_internship_analysis(self):
        """Paid internship correctly extracts remuneration terms and hours."""
        ad_text = """
        Graduate Developer - Atlassian
        Salary: $85,000 AUD p.a. + Superannuation
        Standard full-time employment: 38 hours per week under National Employment Standards.
        """
        review = analyze_internship_posting(ad_text)
        self.assertEqual(review["payment_status"], "paid")
        self.assertIn("85,000", review["payment_detail"])
        self.assertIn("38 hours", review["stated_hours"])

    # ==================== 5. PATHWAY EXPLORER & SOURCED Q&A ====================

    def test_14_pathway_catalog_coverage(self):
        """Pathway explorer covers all required Australian subclasses."""
        res = self.client.get("/v1/visa/pathways", headers=self.headers_a)
        self.assertEqual(res.status_code, 200)
        pathways = res.json()
        subclasses = {p["subclass"] for p in pathways}
        expected = {"500", "485", "482", "186", "189", "190", "491"}
        self.assertTrue(expected.issubset(subclasses))

    def test_15_subclass_485_criteria_details(self):
        """Subclass 485 endpoint provides July 2024 age limits and advice boundary."""
        res = self.client.get("/v1/visa/pathways/485", headers=self.headers_a)
        self.assertEqual(res.status_code, 200)
        p485 = res.json()
        criteria_text = " ".join(p485["high_level_published_criteria"])
        self.assertIn("35 years of age", criteria_text)
        self.assertIn("Australian Study Requirement", criteria_text)
        self.assertIn("Does not guarantee visa grant", p485["advice_boundary"])

    def test_16_deterministic_visa_query_before_commencement(self):
        """Q&A answers question on working before course commencement with single blocker question."""
        res = self.client.post("/v1/visa/query", json={
            "query": "Can I start working in Sydney before my university course begins?"
        }, headers=self.headers_a)
        self.assertEqual(res.status_code, 200)
        ans = res.json()

        self.assertIn("must not engage in work", ans["direct_explanation"])
        self.assertIn("commenced", ans["direct_explanation"])
        self.assertIn("Confirmation of Enrolment", ans["blocker_question"])
        self.assertIn("8105", ans["cited_source"]["id"])
        self.assertTrue(len(ans["cited_source"]["content_hash"]) == 64)

    def test_17_deterministic_visa_query_primary_vs_secondary(self):
        """Q&A answers primary vs secondary holder differences under Condition 8104 vs 8105."""
        res = self.client.post("/v1/visa/query", json={
            "query": "What is the difference between primary and secondary student visa work rights?"
        }, headers=self.headers_a)
        self.assertEqual(res.status_code, 200)
        ans = res.json()

        self.assertIn("8104", ans["direct_explanation"])
        self.assertIn("48 hours per fortnight at all times", ans["direct_explanation"])
        self.assertIn("Master", ans["blocker_question"])
        self.assertIn("8104", ans["cited_source"]["id"])

    def test_18_disclaimer_preservation_across_endpoints(self):
        """Mandatory legal disclaimer is included on every work-rights response."""
        res_calc = self.client.get("/v1/work-rights/calculator", headers=self.headers_a).json()
        self.assertIn("disclaimer", res_calc)
        self.assertIn("not migration advice", res_calc["disclaimer"].lower())

        res_path = self.client.get("/v1/visa/pathways/500", headers=self.headers_a).json()
        self.assertIn("advice_boundary", res_path)
        self.assertIn("General information only", res_path["advice_boundary"])

if __name__ == "__main__":
    unittest.main()
