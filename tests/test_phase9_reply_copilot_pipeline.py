"""
Ark Abroad Career Intelligence - Phase 9 Reply Copilot & Pipeline Tests
Tests 11-intent classification with exact evidence span, reply drafting with confirmation boundaries,
relationship memory, durable reminders, outreach states, duplicate detection, and pipeline filtering.
"""

import unittest
from datetime import datetime, timezone, timedelta
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.main import app
from backend.app.database import Base, get_db
from backend.app.dependencies import get_current_user, AuthenticatedUser, security
from backend.app.models import User, CandidateProfile, Project, Contact, OutreachRecord, Reminder
from backend.app.services.reply_copilot import classify_reply_intent, generate_grounded_reply_draft

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

TEST_USER_ID = "usr_phase9_tester"


class TestPhase9ReplyCopilotPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)
        cls.headers = {"Authorization": "Bearer mock-token-phase9"}

        def override_get_db():
            db = TestingSessionLocal()
            try:
                yield db
            finally:
                db.close()

        def override_get_current_user(credentials=Depends(security)):
            return AuthenticatedUser(id=TEST_USER_ID, email="hemeshakthi@example.com")

        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_current_user] = override_get_current_user

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.clear()

    def setUp(self):
        self.db = TestingSessionLocal()
        u = self.db.query(User).filter(User.id == TEST_USER_ID).first()
        if not u:
            u = User(id=TEST_USER_ID, auth_subject="sub_phase9_tester", email="hemeshakthi@example.com")
            self.db.add(u)

        p = self.db.query(CandidateProfile).filter(CandidateProfile.user_id == TEST_USER_ID).first()
        if not p:
            p = CandidateProfile(
                user_id=TEST_USER_ID,
                display_name="Hemeshakthi K M",
                headline="Software Engineer | Distributed Systems & Backend"
            )
            self.db.add(p)

        proj = self.db.query(Project).filter(Project.user_id == TEST_USER_ID).first()
        if not proj:
            proj = Project(
                id="proj-tg-01",
                user_id=TEST_USER_ID,
                name="TraceGuard OS",
                category="Distributed Systems",
                one_liner="Distributed transaction integrity & forensic coordinator",
                problem="Forensic anomaly resolution in distributed transactions",
                contribution="Built distributed Raft consensus state machine and idempotency pipeline",
                technologies=["Go", "Raft", "PostgreSQL"],
                proof_links=["github.com/hemeshakthi/traceguard-os"],
                use_in_outreach=True,
                status="confirmed"
            )
            self.db.add(proj)

        self.db.commit()

    def tearDown(self):
        self.db.query(Reminder).filter(Reminder.user_id == TEST_USER_ID).delete()
        self.db.query(OutreachRecord).filter(OutreachRecord.user_id == TEST_USER_ID).delete()
        self.db.query(Contact).filter(Contact.user_id == TEST_USER_ID).delete()
        self.db.commit()
        self.db.close()

    def test_01_canonical_11_intent_classification(self):
        """Tests deterministic classification across all 11 canonical reply intents."""
        scenarios = [
            ("I am out of the office on annual leave until next Monday.", "auto-reply", "none"),
            ("Please unsubscribe me and stop messaging me.", "do-not-contact", "none"),
            ("Unfortunately I have no capacity to mentor or chat right now.", "decline", "none"),
            ("We are not hiring at the moment, headcount is frozen.", "no current opportunity", "candidate"),
            ("I am looping in my colleague Sarah Chen who leads backend.", "introduces another person", "candidate"),
            ("Send me your details and I can refer you internally.", "possible referral offer", "candidate"),
            ("Can you send through your resume and a link to your github?", "requests resume/portfolio", "candidate"),
            ("Please apply through our careers portal at careers.canva.com", "suggests applying", "candidate"),
            ("What is your experience with distributed consensus and what visa do you hold?", "asks background", "candidate"),
            ("I would love to chat! How about next Tuesday at 2pm?", "positive interest", "candidate"),
            ("Thanks, noted.", "ambiguous", "candidate"), # CRITICAL: Ambiguous is NOT positive!
            ("ok received", "ambiguous", "candidate"),
        ]

        for text, expected_intent, expected_actor in scenarios:
            res = classify_reply_intent(text)
            self.assertEqual(
                res["detected_intent"], expected_intent,
                f"Failed intent classification for '{text}': got {res['detected_intent']} instead of {expected_intent}"
            )
            self.assertEqual(
                res["next_actor"], expected_actor,
                f"Failed actor assignment for '{text}': got {res['next_actor']} instead of {expected_actor}"
            )
            self.assertTrue(
                len(res["exact_evidence_span"]) > 0,
                f"Must extract non-empty exact evidence span for '{text}'"
            )

    def test_02_ambiguous_is_never_positive_interest(self):
        """Explicitly tests that short/unclear acknowledgments are classified as ambiguous, not positive."""
        short_replies = ["Thanks", "Noted", "Ok", "Cool", "Will see", "Acknowledged"]
        for r in short_replies:
            res = classify_reply_intent(r)
            self.assertNotEqual(res["detected_intent"], "positive interest", f"'{r}' must NOT be positive interest")
            self.assertEqual(res["detected_intent"], "ambiguous", f"'{r}' must be classified as ambiguous")

    def test_03_reply_draft_confirmation_boundary(self):
        """Verifies reply drafting never claims attachment or link was sent unless user confirms."""
        # Unconfirmed attachment
        res_unconf = self.client.post("/v1/replies/draft", json={
            "reply_text": "Could you share your resume and project link?",
            "desired_outcome": "share_portfolio",
            "confirmed_attachment": False
        }, headers=self.headers)
        self.assertEqual(res_unconf.status_code, 200)
        draft_unconf = res_unconf.json()["draft_text"]
        self.assertNotIn("attached my confirmed resume", draft_unconf.lower())
        self.assertIn("would be delighted to share", draft_unconf.lower())

        # Confirmed attachment
        res_conf = self.client.post("/v1/replies/draft", json={
            "reply_text": "Could you share your resume and project link?",
            "desired_outcome": "share_portfolio",
            "confirmed_attachment": True
        }, headers=self.headers)
        self.assertEqual(res_conf.status_code, 200)
        draft_conf = res_conf.json()["draft_text"]
        self.assertIn("attached my confirmed resume", draft_conf.lower())
        self.assertIn("github.com/hemeshakthi/traceguard-os", draft_conf.lower())

    def test_04_reply_analysis_updates_relationship_memory(self):
        """Tests that pasting a reply persists topics, commitments, next action and stage into PostgreSQL."""
        c = Contact(
            id="c-reply-test-01",
            user_id=TEST_USER_ID,
            name="Alex Turner",
            company="Canva",
            role="Engineering Lead",
            stage="sent_user_confirmed"
        )
        self.db.add(c)
        self.db.commit()

        incoming_reply = "I would love to chat! Would next Tuesday at 2pm work to discuss your Raft consensus project?"
        res = self.client.post("/v1/replies/analyse", json={
            "reply_text": incoming_reply,
            "contact_id": "c-reply-test-01",
            "desired_outcome": "schedule_chat"
        }, headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["detected_intent"], "positive interest")
        self.assertIn("would love to chat", data["exact_evidence_span"].lower())

        # Verify DB contact state
        updated_c = self.db.query(Contact).filter(Contact.id == "c-reply-test-01").first()
        self.assertEqual(updated_c.stage, "replied_user_confirmed")
        self.assertEqual(updated_c.pending_actor, "candidate")
        self.assertIsNotNone(updated_c.last_interaction_at)
        self.assertIsNotNone(updated_c.next_action_due)
        self.assertTrue(any("chat" in t.lower() or "meeting" in t.lower() for t in updated_c.topics_discussed))

    def test_05_outreach_pipeline_filtering_without_truncation(self):
        """Tests full pipeline listing with filtering across all stages and no last-five truncation."""
        stages = [
            ("Alice", "draft"),
            ("Bob", "sent_user_confirmed"),
            ("Charlie", "replied_user_confirmed"),
            ("David", "conversation"),
            ("Eve", "referral_discussion"),
            ("Frank", "closed"),
            ("Grace", "do_not_contact")
        ]
        for name, stage in stages:
            ct = Contact(
                id=f"c-{name.lower()}",
                user_id=TEST_USER_ID,
                name=name,
                company="TechCorp",
                stage=stage,
                do_not_contact=(stage == "do_not_contact")
            )
            self.db.add(ct)
        self.db.commit()

        # All non-archived contacts
        res_all = self.client.get("/v1/outreach/pipeline?filter_stage=all", headers=self.headers)
        self.assertEqual(res_all.status_code, 200)
        items_all = res_all.json()
        self.assertEqual(len(items_all), 7)
        grace_item = next(i for i in items_all if i["name"] == "Grace")
        self.assertTrue(grace_item["do_not_contact"])

        # Filter: sent
        res_sent = self.client.get("/v1/outreach/pipeline?filter_stage=sent", headers=self.headers)
        self.assertEqual(res_sent.status_code, 200)
        self.assertEqual(len(res_sent.json()), 1)
        self.assertEqual(res_sent.json()[0]["name"], "Bob")

        # Filter: DNC
        res_dnc = self.client.get("/v1/outreach/pipeline?filter_stage=dnc", headers=self.headers)
        self.assertEqual(res_dnc.status_code, 200)
        self.assertEqual(len(res_dnc.json()), 1)
        self.assertEqual(res_dnc.json()[0]["name"], "Grace")

    def test_06_copy_is_not_sent_and_weekly_progress_counts_confirmed_only(self):
        """Verifies copying does not advance to sent, and weekly progress only counts user-confirmed sent."""
        rec = OutreachRecord(
            id="outreach-prog-test",
            user_id=TEST_USER_ID,
            message_type="Informational Chat",
            draft_text="Hi Alex, how do you handle concurrency?",
            status="draft"
        )
        self.db.add(rec)
        self.db.commit()

        # Update to copied
        res_copy = self.client.post("/v1/outreach/outreach-prog-test/status", json={"status": "copied"}, headers=self.headers)
        self.assertEqual(res_copy.status_code, 200)
        self.assertEqual(res_copy.json()["new_status"], "copied")

        # Check weekly progress: copied must NOT count
        res_prog1 = self.client.get("/v1/outreach/weekly-progress", headers=self.headers)
        self.assertEqual(res_prog1.status_code, 200)
        self.assertEqual(res_prog1.json()["sent_user_confirmed_count"], 0)

        # Explicitly mark sent_user_confirmed
        res_sent = self.client.post("/v1/outreach/outreach-prog-test/status", json={"status": "sent_user_confirmed"}, headers=self.headers)
        self.assertEqual(res_sent.status_code, 200)
        self.assertEqual(res_sent.json()["new_status"], "sent_user_confirmed")

        # Check weekly progress: now it counts 1
        res_prog2 = self.client.get("/v1/outreach/weekly-progress", headers=self.headers)
        self.assertEqual(res_prog2.status_code, 200)
        self.assertEqual(res_prog2.json()["sent_user_confirmed_count"], 1)

    def test_07_reminders_durability_and_dnc_suppression(self):
        """Tests reminder creation with timezone and suppression on DNC contacts."""
        c_norm = Contact(id="c-norm-rem", user_id=TEST_USER_ID, name="Normal Contact", do_not_contact=False)
        c_dnc = Contact(id="c-dnc-rem", user_id=TEST_USER_ID, name="DNC Contact", do_not_contact=True)
        self.db.add_all([c_norm, c_dnc])
        self.db.commit()

        due = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()

        # Allowed for normal contact
        res_ok = self.client.post("/v1/reminders", json={
            "title": "Follow up on TraceGuard Raft consensus discussion",
            "due_date": due,
            "contact_id": "c-norm-rem",
            "timezone": "Australia/Sydney"
        }, headers=self.headers)
        self.assertEqual(res_ok.status_code, 200)
        self.assertEqual(res_ok.json()["timezone"], "Australia/Sydney")

        # Suppressed for DNC contact
        res_blocked = self.client.post("/v1/reminders", json={
            "title": "Should be blocked",
            "due_date": due,
            "contact_id": "c-dnc-rem"
        }, headers=self.headers)
        self.assertEqual(res_blocked.status_code, 400)
        self.assertIn("Do Not Contact", res_blocked.json()["detail"])

    def test_08_duplicate_detection_strong_and_soft_matches(self):
        """Tests strong duplicate matches (email, profile_url) vs soft match (name+company)."""
        existing = Contact(
            id="c-dup-existing",
            user_id=TEST_USER_ID,
            name="Sarah Connor",
            company="Cyberdyne",
            email="sarah@cyberdyne.com",
            profile_url="https://linkedin.com/in/sarah-connor"
        )
        self.db.add(existing)
        self.db.commit()

        # 1. Strong match: email
        res_email = self.client.post("/v1/contacts/check-duplicate", json={
            "email": "sarah@cyberdyne.com"
        }, headers=self.headers)
        self.assertEqual(res_email.status_code, 200)
        data = res_email.json()
        self.assertTrue(data["is_duplicate"])
        self.assertEqual(data["match_type"], "strong")
        self.assertFalse(data["requires_user_confirmation"])

        # 2. Strong match: profile_url
        res_url = self.client.post("/v1/contacts/check-duplicate", json={
            "profile_url": "https://linkedin.com/in/sarah-connor/"
        }, headers=self.headers)
        self.assertEqual(res_url.status_code, 200)
        self.assertTrue(res_url.json()["is_duplicate"])
        self.assertEqual(res_url.json()["match_type"], "strong")

        # 3. Soft match: name + company
        res_soft = self.client.post("/v1/contacts/check-duplicate", json={
            "name": "Sarah Connor",
            "company": "Cyberdyne"
        }, headers=self.headers)
        self.assertEqual(res_soft.status_code, 200)
        self.assertTrue(res_soft.json()["is_duplicate"])
        self.assertEqual(res_soft.json()["match_type"], "soft")
        self.assertTrue(res_soft.json()["requires_user_confirmation"])

    def test_09_merge_duplicate_preserves_relationship_history(self):
        """Tests merging duplicate contact preserves notes, relationship memory, and re-links reminders."""
        target = Contact(
            id="c-target-merge",
            user_id=TEST_USER_ID,
            name="Marcus Vance",
            company="Atlassian",
            topics_discussed=["Kafka"],
            notes_history=[{"text": "Met at meetup"}]
        )
        source = Contact(
            id="c-source-merge",
            user_id=TEST_USER_ID,
            name="Marcus Vance",
            company="Atlassian",
            topics_discussed=["Event Sourcing"],
            notes_history=[{"text": "Discussed Raft consensus"}],
            next_action="Review architecture paper"
        )
        self.db.add_all([target, source])
        self.db.commit()

        rem = Reminder(
            id="rem-merge-test",
            user_id=TEST_USER_ID,
            title="Follow up with Marcus",
            due_date=datetime.now(timezone.utc) + timedelta(days=1),
            contact_id="c-source-merge"
        )
        self.db.add(rem)
        self.db.commit()

        # Merge
        res_merge = self.client.post("/v1/contacts/merge", json={
            "target_contact_id": "c-target-merge",
            "source_contact_id": "c-source-merge",
            "confirmed": True
        }, headers=self.headers)
        self.assertEqual(res_merge.status_code, 200)

        merged = self.db.query(Contact).filter(Contact.id == "c-target-merge").first()
        self.assertIn("Kafka", merged.topics_discussed)
        self.assertIn("Event Sourcing", merged.topics_discussed)
        self.assertEqual(len(merged.notes_history), 2)
        self.assertEqual(merged.next_action, "Review architecture paper")

        updated_rem = self.db.query(Reminder).filter(Reminder.id == "rem-merge-test").first()
        self.assertEqual(updated_rem.contact_id, "c-target-merge")

        deleted = self.db.query(Contact).filter(Contact.id == "c-source-merge").first()
        self.assertIsNone(deleted)

    def test_10_contact_deletion_cascades_and_cleans_reminders(self):
        """Verifies contact deletion removes linked reminders and unlinks outreach records."""
        c = Contact(id="c-del-test", user_id=TEST_USER_ID, name="Temp Contact")
        self.db.add(c)
        rem = Reminder(
            id="rem-del-test",
            user_id=TEST_USER_ID,
            title="Temp Reminder",
            due_date=datetime.now(timezone.utc) + timedelta(days=1),
            contact_id="c-del-test"
        )
        outreach = OutreachRecord(
            id="outreach-del-test",
            user_id=TEST_USER_ID,
            contact_id="c-del-test",
            message_type="Informational Chat",
            draft_text="Testing link"
        )
        self.db.add_all([rem, outreach])
        self.db.commit()

        res_del = self.client.delete("/v1/contacts/c-del-test", headers=self.headers)
        self.assertEqual(res_del.status_code, 200)

        self.assertIsNone(self.db.query(Contact).filter(Contact.id == "c-del-test").first())
        self.assertIsNone(self.db.query(Reminder).filter(Reminder.id == "rem-del-test").first())
        out_rec = self.db.query(OutreachRecord).filter(OutreachRecord.id == "outreach-del-test").first()
        self.assertIsNotNone(out_rec)
        self.assertIsNone(out_rec.contact_id)


if __name__ == "__main__":
    unittest.main()
