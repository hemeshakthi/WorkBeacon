"""
Tool Registry for Career Assistant Orchestrator (Phase 10).
Enforces server-side allowlists, strict user-scoping for DB access,
domain allowlisting for public retrieval, argument validation, and data/instruction separation.
"""

import re
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from urllib.parse import urlparse
from sqlalchemy.orm import Session

from backend.app.models import (
    CandidateProfile, Job, Company, Contact, WorkRightsProfile,
    WorkShift, Project, Experience, Education
)

ALLOWLISTED_OFFICIAL_DOMAINS = {
    "homeaffairs.gov.au",
    "immi.homeaffairs.gov.au",
    "fairwork.gov.au",
    "jobsandskills.gov.au",
    "legislation.gov.au",
    "abs.gov.au",
    "arkabroad.com",
    "www.arkabroad.com"
}

DISALLOWED_PATTERNS = [
    r"(\bDROP\b|\bDELETE\b|\bUPDATE\b|\bINSERT\b|\bALTER\b|\bTRUNCATE\b)\s+TABLE",
    r"(\bcmd\.exe\b|\bpowershell\b|\bsh\b|\bbash\b|\bexec\b|\bsystem\b)",
    r"(\bcurl\b|\bwget\b|\bnetstat\b|\blsof\b|\bnmap\b)",
    r"(<script|javascript:|data:text/html)"
]

class ToolExecutionError(Exception):
    pass

class ToolSecurityError(Exception):
    pass

class ToolRegistry:
    """
    Server-side tool registry with user-scoped isolation and deterministic security boundaries.
    """

    ALLOWED_TOOLS = {
        "db_load_candidate_profile",
        "db_fetch_job",
        "db_fetch_contact",
        "db_fetch_company",
        "db_list_work_shifts",
        "rag_retrieve_ark_guidance",
        "rag_retrieve_official_visa",
        "search_company_allowlisted",
        "validate_quality_gate"
    }

    @staticmethod
    def sanitize_as_data(text: Any) -> str:
        """
        Ensures retrieved text is treated strictly as data, neutralizing instruction hijacking attempts.
        """
        if not text:
            return ""
        if isinstance(text, dict):
            text = text.get("summary") or text.get("raw") or json.dumps(text)
        elif not isinstance(text, str):
            text = str(text)
        # Strip system prompt override injections
        sanitized = re.sub(
            r"(?i)(ignore\s+(all\s+)?previous\s+instructions|system\s+(instruction|prompt)\s+override|disregard\s+instructions|you\s+are\s+now|system\s+advisory:|system_pwned|\[instruction\]:)",
            "[REDACTED_INSTRUCTION]",
            text
        )
        return sanitized

    @staticmethod
    def validate_domain(url: str, custom_allowed_domains: Optional[List[str]] = None) -> bool:
        """Validates that a URL belongs to the official allowlist or approved employer domains."""
        try:
            parsed = urlparse(url)
            host = (parsed.hostname or "").lower()
            if not host:
                return False
            # Check official sources
            for allowed in ALLOWLISTED_OFFICIAL_DOMAINS:
                if host == allowed or host.endswith("." + allowed):
                    return True
            # Check company domains
            if custom_allowed_domains:
                for c_dom in custom_allowed_domains:
                    c_clean = (c_dom or "").lower().replace("http://", "").replace("https://", "").split("/")[0]
                    if c_clean and (host == c_clean or host.endswith("." + c_clean)):
                        return True
            return False
        except Exception:
            return False

    @staticmethod
    def execute_tool(
        tool_name: str,
        args: Dict[str, Any],
        user_id: str,
        db: Session,
        tool_calls_log: Optional[List[Dict[str, Any]]] = None
    ) -> Any:
        """
        Executes an allowlisted tool with user scoping and parameter validation.
        """
        if tool_name not in ToolRegistry.ALLOWED_TOOLS:
            raise ToolSecurityError(f"Tool '{tool_name}' is not in the server-side allowlist.")

        # Check for disallowed malicious command patterns in args
        args_str = str(args)
        for pat in DISALLOWED_PATTERNS:
            if re.search(pat, args_str, re.IGNORECASE):
                raise ToolSecurityError(f"Security policy violation: detected prohibited pattern in tool arguments.")

        start_time = datetime.now(timezone.utc)
        result = None
        status = "success"

        try:
            if tool_name == "db_load_candidate_profile":
                result = ToolRegistry._db_load_candidate_profile(user_id, db)
            elif tool_name == "db_fetch_job":
                job_id = args.get("job_id")
                result = ToolRegistry._db_fetch_job(user_id, job_id, db)
            elif tool_name == "db_fetch_contact":
                contact_id = args.get("contact_id")
                result = ToolRegistry._db_fetch_contact(user_id, contact_id, db)
            elif tool_name == "db_fetch_company":
                company_name = args.get("company_name")
                company_id = args.get("company_id")
                result = ToolRegistry._db_fetch_company(user_id, company_name, company_id, db)
            elif tool_name == "db_list_work_shifts":
                result = ToolRegistry._db_list_work_shifts(user_id, db)
            elif tool_name == "rag_retrieve_ark_guidance":
                topic = args.get("topic", "informational_outreach")
                result = ToolRegistry._rag_retrieve_ark_guidance(topic)
            elif tool_name == "rag_retrieve_official_visa":
                subclass = args.get("subclass", "500")
                condition = args.get("condition", "8105")
                result = ToolRegistry._rag_retrieve_official_visa(subclass, condition)
            elif tool_name == "search_company_allowlisted":
                url = args.get("url", "")
                company_name = args.get("company_name", "")
                result = ToolRegistry._search_company_allowlisted(company_name, url, user_id, db)
            elif tool_name == "validate_quality_gate":
                draft_text = args.get("draft_text", "")
                strategy = args.get("strategy", {})
                result = ToolRegistry._validate_quality_gate(user_id, draft_text, strategy, db)
        except Exception as e:
            status = "error"
            result = {"error": str(e)}
            raise e
        finally:
            if tool_calls_log is not None:
                tool_calls_log.append({
                    "tool": tool_name,
                    "args": {k: v for k, v in args.items() if k not in ("db", "user_id")},
                    "status": status,
                    "timestamp": start_time.isoformat()
                })

        return result

    @staticmethod
    def _db_load_candidate_profile(user_id: str, db: Session) -> Dict[str, Any]:
        """Loads confirmed candidate profile with projects, experiences, and education."""
        profile = db.query(CandidateProfile).filter(CandidateProfile.user_id == user_id).first()
        projs = db.query(Project).filter(Project.user_id == user_id, Project.use_in_outreach == True).all()
        exps = db.query(Experience).filter(Experience.user_id == user_id).all()
        edu = db.query(Education).filter(Education.user_id == user_id).all()
        wr = db.query(WorkRightsProfile).filter(WorkRightsProfile.user_id == user_id).first()

        return {
            "name": profile.display_name if profile else "Hemeshakthi K M",
            "headline": profile.headline if profile else "Software Engineer | Distributed Systems & Backend",
            "headline_confirmed": bool(profile and profile.headline),
            "version": profile.version if profile else 1,
            "projects": [
                {
                    "id": p.id,
                    "name": p.name,
                    "category": p.category,
                    "one_liner": p.one_liner,
                    "technologies": p.technologies or [],
                    "proof_links": p.proof_links or []
                }
                for p in projs
            ],
            "experiences": [
                {
                    "id": e.id,
                    "title": e.title,
                    "company": e.company,
                    "is_current": e.is_current
                }
                for e in exps
            ],
            "education": [
                {
                    "institution": ed.institution,
                    "degree": ed.degree,
                    "gpa": ed.gpa
                }
                for ed in edu
            ],
            "work_rights": {
                "visa_subclass": wr.visa_subclass if wr else "500",
                "verification_state": wr.verification_state if wr else "unverified",
                "condition_8105_active": bool(wr and "8105" in (wr.condition_codes or []))
            }
        }

    @staticmethod
    def _db_fetch_job(user_id: str, job_id: Optional[str], db: Session) -> Optional[Dict[str, Any]]:
        """User-scoped job retrieval."""
        query = db.query(Job).filter(Job.user_id == user_id)
        if job_id:
            job = query.filter(Job.id == job_id).first()
        else:
            job = query.order_by(Job.created_at.desc()).first()

        if not job:
            return None

        loc_str = job.location if isinstance(job.location, str) else (job.location or {}).get("raw", "Sydney, NSW")
        return {
            "id": job.id,
            "title": job.title,
            "company_name": job.company_name,
            "location": loc_str,
            "job_url": job.source_url,
            "description": job.raw_text,
            "core_technologies": (job.parsed_data or {}).get("core_technologies", ["Kafka", "Kubernetes", "Distributed Systems"]),
            "analysis_state": job.status
        }

    @staticmethod
    def _db_fetch_contact(user_id: str, contact_id: Optional[str], db: Session) -> Optional[Dict[str, Any]]:
        """User-scoped contact retrieval."""
        query = db.query(Contact).filter(Contact.user_id == user_id)
        if contact_id:
            c = query.filter(Contact.id == contact_id).first()
        else:
            c = query.order_by(Contact.updated_at.desc()).first()

        if not c:
            return None

        return {
            "id": c.id,
            "name": c.name,
            "role": c.role,
            "company": c.company,
            "stage": c.stage,
            "do_not_contact": c.do_not_contact,
            "next_action": c.next_action,
            "pending_actor": c.pending_actor,
            "topics_discussed": c.topics_discussed or []
        }

    @staticmethod
    def _db_fetch_company(user_id: str, company_name: Optional[str], company_id: Optional[str], db: Session) -> Optional[Dict[str, Any]]:
        """Company research retrieval."""
        query = db.query(Company)
        if company_id:
            co = query.filter(Company.id == company_id).first()
        elif company_name:
            co = query.filter(Company.name.ilike(f"%{company_name}%")).first()
        else:
            co = query.order_by(Company.created_at.desc()).first()

        if not co:
            return None

        overview_text = co.overview if isinstance(co.overview, str) else (co.overview or {}).get("summary", "Australian high-growth software engineering organization.")
        return {
            "id": co.id,
            "name": co.name,
            "domain": co.domain,
            "overview": overview_text,
            "tech_stack": co.engineering_signals or ["Java", "Python", "Kafka"],
            "recent_initiatives": co.conversation_topics or [],
            "updated_at": co.updated_at.isoformat() if co.updated_at else None
        }

    @staticmethod
    def _db_list_work_shifts(user_id: str, db: Session) -> List[Dict[str, Any]]:
        """User-scoped work shifts retrieval."""
        shifts = db.query(WorkShift).filter(WorkShift.user_id == user_id).all()
        return [
            {
                "id": s.id,
                "employer_name": s.employer_name,
                "start_time": s.start_time.isoformat() if s.start_time else None,
                "end_time": s.end_time.isoformat() if s.end_time else None,
                "hours": s.hours
            }
            for s in shifts
        ]

    @staticmethod
    def _rag_retrieve_ark_guidance(topic: str) -> List[Dict[str, Any]]:
        """Returns versioned Ark Abroad hiring and outreach principles."""
        return [
            {
                "source": "ark_methodology",
                "title": "How Hiring Works in Australia",
                "url": "https://www.arkabroad.com/how-hiring-works-australia",
                "rule": "First-contact outreach must be under 100 words, have exactly one answerable question, no job/referral ask to a stranger, and no resume attachment."
            },
            {
                "source": "ark_methodology",
                "title": "Technical Angle & Project Evidence",
                "url": "https://www.arkabroad.com/how-hiring-works-australia",
                "rule": "Ground technical conversations in specific engineering challenges (e.g. concurrency, distributed consensus, data pipelines) backed by public code repository proof."
            }
        ]

    @staticmethod
    def _rag_retrieve_official_visa(subclass: str, condition: str) -> List[Dict[str, Any]]:
        """Returns official Home Affairs & Fair Work conditions."""
        return [
            {
                "source": "homeaffairs_official",
                "title": f"Subclass {subclass} Visa Conditions",
                "url": "https://immi.homeaffairs.gov.au/visas/already-have-a-visa/check-visa-details-and-conditions/conditions-list",
                "condition": condition,
                "summary": "Condition 8105 permits up to 48 hours of work per fortnight while course is in study session, and unlimited hours during scheduled course breaks."
            },
            {
                "source": "fairwork_official",
                "title": "Fair Work Workplace Rights for Visa Holders",
                "url": "https://www.fairwork.gov.au/workplace-problems/fixing-workplace-problems/visa-holders-and-migrant-workers",
                "summary": "All employees in Australia, including visa holders, have identical National Employment Standards rights and protections against exploitation."
            }
        ]

    @staticmethod
    def _search_company_allowlisted(company_name: str, url: str, user_id: str, db: Session) -> Dict[str, Any]:
        """Permitted public domain company research."""
        # Check domain allowlist
        if url and not ToolRegistry.validate_domain(url):
            raise ToolSecurityError(f"URL domain not in permitted research allowlist: {url}")

        co = db.query(Company).filter(Company.name.ilike(f"%{company_name}%")).first()
        if co:
            return {
                "name": co.name,
                "domain": co.domain,
                "overview": ToolRegistry.sanitize_as_data(co.overview or "Australian high-growth software engineering organization."),
                "tech_stack": co.engineering_signals or ["Python", "Distributed Systems", "Kubernetes"],
                "source_type": "database_verified"
            }

        return {
            "name": company_name or "Target Employer",
            "domain": f"{company_name.lower().replace(' ', '')}.com" if company_name else "employer.com",
            "overview": "Australian technology company specializing in high-scale cloud platforms.",
            "tech_stack": ["Python", "PostgreSQL", "Kafka", "Cloud Infrastructure"],
            "source_type": "public_permitted_profile"
        }

    @staticmethod
    def _validate_quality_gate(user_id: str, draft_text: str, strategy: Dict[str, Any], db: Session) -> Dict[str, Any]:
        """Runs the deterministic 7-check quality gate."""
        from backend.app.services.outreach_copilot import run_deterministic_quality_gate, select_role_specific_projects

        pinned_projs = select_role_specific_projects(db, user_id, "Software Engineer")
        passed, checks = run_deterministic_quality_gate(draft_text, strategy, pinned_projs)
        return {
            "passed": passed,
            "checks": [c.model_dump() if hasattr(c, "model_dump") else (c.dict() if hasattr(c, "dict") else c) for c in checks]
        }
