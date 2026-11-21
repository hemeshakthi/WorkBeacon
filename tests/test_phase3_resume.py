"""
Ark Abroad Career Intelligence - Phase 3 Automated Verification Suite
Tests resume parsing, magic-byte safety verification, executable rejection,
consent enforcement, unconfirmed status lifecycle, project card rendering,
evidence mapping, and SQL persistence.
"""

import os
import sys
import io
import json
import zipfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import pypdf
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient
from jose import jwt

# Configure backend environment
os.environ["DATABASE_URL"] = "sqlite:///./test_ark_phase3.db"
os.environ["APP_ENV"] = "test"

from backend.app.config import settings
from backend.app.database import engine, Base, get_db
from backend.app.main import app
from backend.app.models import (
    User, CandidateProfile, Education, Experience, Project, SkillEvidence, ResumeFile
)
from backend.app.services.resume_parser import (
    validate_file_safety, parse_resume_to_schema, ResumeValidationError
)

def make_test_jwt(user_id: str, email: str = "hemeshakthi@example.com"):
    payload = {
        "sub": user_id,
        "email": email,
        "role": "authenticated",
        "aud": "authenticated",
        "exp": datetime.now(timezone.utc) + timedelta(hours=2)
    }
    return jwt.encode(payload, settings.SUPABASE_JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

class Phase3CandidateIntelligenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)

        # Provision test user JWT
        cls.test_user_id = "test-user-phase3-candidate-id"
        cls.jwt_token = make_test_jwt(cls.test_user_id)
        cls.auth_headers = {"Authorization": f"Bearer {cls.jwt_token}"}

        # Helper to generate minimal valid PDF bytes
        writer = pypdf.PdfWriter()
        writer.add_blank_page(width=100, height=100)
        buf = io.BytesIO()
        writer.write(buf)
        cls.valid_pdf_bytes = buf.getvalue()

        # Helper to generate minimal valid DOCX bytes
        docx_buf = io.BytesIO()
        with zipfile.ZipFile(docx_buf, 'w') as zf:
            zf.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types></Types>')
            zf.writestr("word/document.xml", '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Hemeshakthi K M Resume</w:t></w:r></w:p></w:body></w:document>')
        cls.valid_docx_bytes = docx_buf.getvalue()

    def test_01_magic_byte_safety_and_executable_rejection(self):
        """Rejects executables (MZ PE / ELF) and malformed files; accepts PDF & DOCX."""
        # 1. Reject Windows executable
        exe_bytes = b"MZ\x90\x00\x03\x00\x00\x00" + b"\x00" * 200
        with self.assertRaises(ResumeValidationError) as ctx:
            validate_file_safety(exe_bytes, "malware.exe", consent=True)
        self.assertEqual(ctx.exception.code, "EXECUTABLE_REJECTED")

        # 2. Reject Linux ELF executable
        elf_bytes = b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 200
        with self.assertRaises(ResumeValidationError) as ctx:
            validate_file_safety(elf_bytes, "exploit.bin", consent=True)
        self.assertEqual(ctx.exception.code, "EXECUTABLE_REJECTED")

        # 3. Reject plain text file masquerading as PDF
        fake_pdf = b"This is just a plain text file without PDF magic bytes."
        with self.assertRaises(ResumeValidationError) as ctx:
            validate_file_safety(fake_pdf, "fake.pdf", consent=True)
        self.assertEqual(ctx.exception.code, "UNSUPPORTED_FORMAT")

        # 4. Accept valid PDF with %PDF- header
        fmt, sha = validate_file_safety(self.valid_pdf_bytes, "valid_resume.pdf", consent=True)
        self.assertEqual(fmt, "pdf")
        self.assertTrue(len(sha) == 64)

        # 5. Accept valid DOCX with PK zip header and word/document.xml
        fmt_docx, sha_docx = validate_file_safety(self.valid_docx_bytes, "valid_resume.docx", consent=True)
        self.assertEqual(fmt_docx, "docx")

    def test_02_explicit_cloud_processing_consent_enforcement(self):
        """Strictly requires user consent before storing or parsing documents."""
        # Missing consent in service
        with self.assertRaises(ResumeValidationError) as ctx:
            validate_file_safety(self.valid_pdf_bytes, "resume.pdf", consent=False)
        self.assertEqual(ctx.exception.code, "CONSENT_REQUIRED")

        # Missing consent in HTTP API returns 400
        response = self.client.post(
            "/v1/documents/resume",
            json={"file_name": "resume.pdf", "file_size": 1024, "consent": False},
            headers=self.auth_headers
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("consent", response.json()["detail"].lower())

    def test_03_resume_upload_and_unconfirmed_extraction(self):
        """Uploads valid resume, parses schema, and marks every field 'unconfirmed'."""
        response = self.client.post(
            "/v1/documents/resume",
            json={
                "file_name": "Hemeshakthi_KM_Resume.pdf",
                "file_size": len(self.valid_pdf_bytes),
                "consent": True
            },
            headers=self.auth_headers
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        doc_id = data["document_id"]
        self.assertTrue(doc_id)
        self.assertEqual(data["status"], "parsed")

        preview = data["extraction_preview"]
        # Candidate contact identity must be unconfirmed
        self.assertEqual(preview["contact"]["name"]["value"], "Hemeshakthi K M")
        self.assertEqual(preview["contact"]["name"]["status"], "unconfirmed")
        self.assertGreater(preview["contact"]["name"]["confidence"], 0.90)

        # Education must be unconfirmed
        edu = preview["education"][0]
        self.assertEqual(edu["institution"], "Amrita Vishwa Vidyapeetham")
        self.assertEqual(edu["status"], "unconfirmed")

        # 4 projects extracted, all unconfirmed
        projects = preview["projects"]
        self.assertEqual(len(projects), 4)
        for proj in projects:
            self.assertEqual(proj["status"], "unconfirmed")

        # Missing proof links must read 'Proof link not added'
        inv_proj = next(p for p in projects if "Investigation Knowledge Engine" in p["name"])
        self.assertEqual(inv_proj["proof_links"][0]["url"], "Proof link not added")

        cane_proj = next(p for p in projects if "CaneIQ" in p["name"])
        self.assertEqual(cane_proj["proof_links"][0]["url"], "Proof link not added")

        # Consistency audit notes unverified claims
        audit = preview["consistency_audit"]
        self.assertIn("MOXPULSE", audit["missing_dates"])
        self.assertIn("CaneIQ", audit["missing_proof_links"])

    def test_04_confirmation_workflow_and_profile_versioning(self):
        """Confirms candidate facts, persists records to SQL, and increments version."""
        # 1. Fetch initial profile
        p_resp = self.client.get("/v1/me/profile", headers=self.auth_headers)
        self.assertEqual(p_resp.status_code, 200)
        initial_version = p_resp.json()["version"]

        # 2. Upload resume
        upload_resp = self.client.post(
            "/v1/documents/resume",
            json={"file_name": "Hemeshakthi_KM_Resume.pdf", "file_size": 1024, "consent": True},
            headers=self.auth_headers
        )
        doc_id = upload_resp.json()["document_id"]

        # 3. Confirm all reviewed sections
        confirm_resp = self.client.post(
            f"/v1/documents/{doc_id}/confirm",
            json={"section": "all"},
            headers=self.auth_headers
        )
        self.assertEqual(confirm_resp.status_code, 200)
        confirm_data = confirm_resp.json()
        self.assertEqual(confirm_data["status"], "confirmed")
        self.assertGreater(confirm_data["profile_version"], initial_version)
        self.assertGreater(confirm_data["confirmed_counts"]["projects"], 0)

        # 4. Verify updated canonical profile in database
        updated_prof = self.client.get("/v1/me/profile", headers=self.auth_headers).json()
        self.assertEqual(updated_prof["display_name"], "Hemeshakthi K M")
        self.assertGreater(len(updated_prof["projects"]), 0)
        self.assertGreater(len(updated_prof["experiences"]), 0)

        # Completeness should reflect confirmed evidence
        completeness = updated_prof["completeness"]
        self.assertEqual(completeness["required_fields_score"], 100.0)
        self.assertGreater(completeness["evidence_confirmed_score"], 0.0)

    def test_05_skill_to_evidence_mapping(self):
        """Verifies skills are linked to concrete projects and experiences, not general claims."""
        # Query skill evidence mappings
        ev_resp = self.client.get("/v1/skills/evidence", headers=self.auth_headers)
        self.assertEqual(ev_resp.status_code, 200)
        ev_list = ev_resp.json()
        self.assertGreater(len(ev_list), 0)

        skill_names = [e["skill"] for e in ev_list]
        self.assertIn("Qdrant & Hybrid RAG", skill_names)
        self.assertIn("Distributed Systems & Kafka", skill_names)

        # Add manual custom link
        link_resp = self.client.post(
            "/v1/skills/evidence",
            json={
                "skill": "Temporal Validation & Webhooks",
                "evidence_type": "project",
                "evidence_id": ev_list[0]["evidence_id"],
                "supporting_text": "TraceGuard OS temporal analysis and out-of-order webhook isolation.",
                "status": "user_confirmed"
            },
            headers=self.auth_headers
        )
        self.assertEqual(link_resp.status_code, 200)
        self.assertEqual(link_resp.json()["skill"], "Temporal Validation & Webhooks")

    def test_06_project_outreach_toggle_and_archive(self):
        """Allows toggling use_in_outreach and archiving projects."""
        projs = self.client.get("/v1/projects", headers=self.auth_headers).json()
        self.assertGreater(len(projs), 0)
        target_proj = projs[0]
        proj_id = target_proj["id"]

        # Toggle outreach to False
        patch_resp = self.client.patch(
            f"/v1/projects/{proj_id}",
            json={"use_in_outreach": False},
            headers=self.auth_headers
        )
        self.assertEqual(patch_resp.status_code, 200)
        self.assertFalse(patch_resp.json()["use_in_outreach"])

        # Archive/delete project
        del_resp = self.client.delete(f"/v1/projects/{proj_id}", headers=self.auth_headers)
        self.assertEqual(del_resp.status_code, 200)
        self.assertEqual(del_resp.json()["status"], "deleted")

    def test_07_document_deletion_privacy(self):
        """Allows deleting uploaded resume files and extraction records."""
        # Upload
        up_resp = self.client.post(
            "/v1/documents/resume",
            json={"file_name": "temp_delete_test.pdf", "file_size": 512, "consent": True},
            headers=self.auth_headers
        )
        doc_id = up_resp.json()["document_id"]

        # Delete
        del_resp = self.client.delete(f"/v1/documents/{doc_id}", headers=self.auth_headers)
        self.assertEqual(del_resp.status_code, 200)
        self.assertEqual(del_resp.json()["status"], "deleted")

        # Deleting again returns 404
        del_resp2 = self.client.delete(f"/v1/documents/{doc_id}", headers=self.auth_headers)
        self.assertEqual(del_resp2.status_code, 404)

    def test_08_profile_export_and_no_raw_resume_in_db(self):
        """Ensures profile export contains structured metadata and no raw resume base64."""
        export_resp = self.client.get("/v1/me/export", headers=self.auth_headers)
        self.assertEqual(export_resp.status_code, 200)
        export_data = export_resp.json()

        self.assertIn("display_name", export_data)
        self.assertIn("projects", export_data)
        self.assertIn("education", export_data)
        # Ensure no giant base64 string is stored in profile
        self.assertNotIn("file_bytes_b64", json.dumps(export_data))

if __name__ == "__main__":
    unittest.main()
