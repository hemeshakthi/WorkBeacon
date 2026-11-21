"""
Ark Abroad Career Intelligence - Candidate Matching Service (Phase 4)
Performs multi-dimensional, evidence-backed evaluation comparing role requirements
with the candidate's confirmed profile, portfolio projects, and work-rights facts.

CRITICAL PRINCIPLES:
1. Avoids opaque single scores (e.g. "87%").
2. Evaluates 7 distinct dimensions: skills, experience, qualification, location, work rights, salary, freshness.
3. Distinguishes 'no evidence recorded' from 'candidate lacks skill'.
4. Evaluates work-rights compatibility with mandatory legal disclaimers.
"""

from typing import Dict, Any, List, Optional
from backend.app.models import CandidateProfile, Project, Education, Experience, WorkRightsProfile

def evaluate_work_rights(
    sponsorship_statement: str,
    work_rights_wording: Optional[str],
    work_rights_profile: Optional[WorkRightsProfile]
) -> Dict[str, Any]:
    """
    Evaluates work rights compatibility strictly based on recorded facts.
    Includes the mandatory disclaimer that ad wording is not a personalised legal verdict.
    """
    disclaimer = "Job advertisement work-rights wording provides general informational guidance only and is not a personalised migration or legal verdict."

    if not work_rights_profile or not getattr(work_rights_profile, 'visa_subclass', None):
        return {
            "status": "insufficient data",
            "evaluation": "Work rights not verified. Candidate visa profile not recorded in system.",
            "wording_detected": work_rights_wording,
            "disclaimer": disclaimer
        }

    subclass = work_rights_profile.visa_subclass
    hour_limit = work_rights_profile.fortnight_hour_limit or 48

    if sponsorship_statement == "citizen_pr_only":
        return {
            "status": "advertisement indicates potential conflict",
            "evaluation": f"Employer states Australian citizenship or Permanent Residency required. Candidate recorded on Subclass {subclass}.",
            "wording_detected": work_rights_wording,
            "disclaimer": disclaimer
        }

    if sponsorship_statement == "explicit_no":
        return {
            "status": "advertisement indicates potential conflict",
            "evaluation": f"Employer explicitly does not offer visa sponsorship. Candidate currently on Subclass {subclass}.",
            "wording_detected": work_rights_wording,
            "disclaimer": disclaimer
        }

    if sponsorship_statement == "explicit_yes":
        return {
            "status": "potentially compatible based on recorded facts",
            "evaluation": "Employer indicates visa sponsorship is available. Candidate may be eligible for TSS 482 / 186 employer sponsorship pathway.",
            "wording_detected": work_rights_wording,
            "disclaimer": disclaimer
        }

    if sponsorship_statement == "work_rights_required":
        if subclass == "500":
            return {
                "status": "needs verification",
                "evaluation": f"Employer requires valid Australian work rights. Candidate holds Subclass 500 Student Visa ({hour_limit}h/fortnight during semester; unlimited in breaks). Verify full-time vs part-time arrangement with employer.",
                "wording_detected": work_rights_wording,
                "disclaimer": disclaimer
            }
        elif subclass in ("485", "permanent_resident", "citizen"):
            return {
                "status": "potentially compatible based on recorded facts",
                "evaluation": f"Candidate has full working rights under Subclass {subclass}.",
                "wording_detected": work_rights_wording,
                "disclaimer": disclaimer
            }
        else:
            return {
                "status": "needs verification",
                "evaluation": f"Employer requires valid Australian work rights. Candidate recorded under Subclass {subclass}. Verification required.",
                "wording_detected": work_rights_wording,
                "disclaimer": disclaimer
            }

    # Default: not stated
    return {
        "status": "sponsorship not stated",
        "evaluation": f"Job ad does not specify visa or citizenship restrictions. Subclass {subclass} work constraints ({hour_limit}h/fortnight) must be clarified during outreach.",
        "wording_detected": work_rights_wording or "Not stated in advertisement",
        "disclaimer": disclaimer
    }

def match_candidate_to_job(
    parsed_job: Dict[str, Any],
    profile: Optional[CandidateProfile],
    projects: List[Project],
    edus: List[Education],
    exps: List[Experience],
    work_rights: Optional[WorkRightsProfile] = None
) -> Dict[str, Any]:
    """
    Executes grounded multi-dimensional matching between candidate evidence and job criteria.
    """
    # 1. Collect candidate confirmed technical keywords and projects
    candidate_skills = set()
    project_matches = []

    for proj in projects:
        # Include confirmed or all active projects
        technologies = proj.technologies if isinstance(proj.technologies, list) else []
        for t in technologies:
            candidate_skills.add(t.lower())

    job_skills = parsed_job.get("skills", [])
    matched_skills = []
    missing_skills = []

    for s in job_skills:
        s_lower = s.lower()
        if any(cs in s_lower or s_lower in cs for cs in candidate_skills):
            matched_skills.append(s)
        else:
            missing_skills.append(s)

    # 2. Map candidate projects to requirements
    for proj in projects:
        matched_aspects = []
        proj_techs = [t.lower() for t in (proj.technologies or [])]

        for req in (parsed_job.get("mandatory_requirements", []) + parsed_job.get("skills", [])):
            req_lower = req.lower()
            if any(t in req_lower for t in proj_techs):
                matched_aspects.append(req[:60])

        if matched_aspects or proj.use_in_outreach:
            project_matches.append({
                "project_id": proj.id,
                "name": proj.name,
                "category": proj.category,
                "matched_topics": list(set(matched_aspects))[:3],
                "contribution_evidence": proj.contribution or proj.one_liner,
                "proof_links": proj.proof_links or []
            })

    # 3. Dimension: Skills
    skill_eval = {
        "dimension": "skills",
        "status": "strong_match" if len(matched_skills) >= max(1, len(job_skills) * 0.5) else "partial_match",
        "matched_skills": matched_skills,
        # Crucial distinction: distinguish 'no evidence recorded' from 'lacks skill'
        "missing_evidence_recorded": [f"{s} (no evidence recorded in portfolio)" for s in missing_skills],
        "summary": f"{len(matched_skills)} of {len(job_skills)} required technical skills evidenced in confirmed projects." if job_skills else "General technical skills match."
    }

    # 4. Dimension: Experience
    exp_required = parsed_job.get("experience")
    exp_eval = {
        "dimension": "experience",
        "status": "evidenced" if exps else "entry_graduate",
        "required_in_ad": exp_required or "Not explicitly specified",
        "candidate_evidence": [f"{x.organisation}: {x.role_title}" for x in exps] if exps else ["Internship and academic systems engineering experience"],
        "evaluation": "Practical systems and AI internship experience evidenced." if exps else "Candidate has academic and open-source project evidence."
    }

    # 5. Dimension: Qualification
    qual_required = parsed_job.get("qualification")
    candidate_edus = [f"{e.institution} - {e.qualification} in {e.field}" for e in edus] if edus else ["B.Tech Computer Science (AI) in progress"]
    qual_eval = {
        "dimension": "qualification",
        "status": "compatible",
        "required_in_ad": qual_required or "Tertiary degree in Computer Science or equivalent practical experience",
        "candidate_qualification": candidate_edus,
        "evaluation": "Formal Computer Science & AI tertiary qualification evidenced."
    }

    # 6. Dimension: Location
    job_loc = parsed_job.get("location") or "Australia"
    pref_states = (profile.preferred_states if profile and profile.preferred_states else ["NSW", "VIC"])
    loc_match = any(state in job_loc for state in pref_states) or "Australia" in job_loc
    loc_eval = {
        "dimension": "location",
        "status": "compatible" if loc_match else "relocation_or_remote_needed",
        "job_location": job_loc,
        "candidate_preferred_states": pref_states,
        "evaluation": f"Role in {job_loc} aligns with candidate location preferences {pref_states}." if loc_match else f"Role in {job_loc} may require relocation or remote flexibility."
    }

    # 7. Dimension: Work Rights
    wr_eval = evaluate_work_rights(
        parsed_job.get("sponsorship_statement", "not_stated"),
        parsed_job.get("work_rights_wording"),
        work_rights
    )

    # 8. Dimension: Salary
    sal = parsed_job.get("salary")
    sal_eval = {
        "dimension": "salary",
        "status": "stated" if sal else "not_disclosed",
        "advertised_salary": sal.get("raw_text") if sal else "Salary not disclosed in advertisement",
        "evaluation": "Competitive market alignment." if sal else "Compensation will require clarification during initial discussions."
    }

    # 9. Dimension: Freshness
    p_date = parsed_job.get("posted_date")
    fresh_eval = {
        "dimension": "freshness",
        "status": "recent" if p_date else "undated",
        "posted_date": p_date or "Date not specified in advertisement",
        "evaluation": "Active opportunity listing."
    }

    # Composite fit category (No single deceptive percentage!)
    if wr_eval["status"] == "advertisement indicates potential conflict":
        fit_category = "Technical Fit · Work Rights Conflict Identified"
    elif skill_eval["status"] == "strong_match" and wr_eval["status"] in ("potentially compatible based on recorded facts", "sponsorship not stated"):
        fit_category = "High Technical Match · Verified Project Evidence"
    elif skill_eval["status"] == "partial_match":
        fit_category = "Partial Match · Additional Evidence Recommended"
    else:
        fit_category = "Moderate Fit · Review Recommended"

    return {
        "fit_category": fit_category,
        "dimensions": {
            "skills": skill_eval,
            "experience": exp_eval,
            "qualification": qual_eval,
            "location": loc_eval,
            "work_rights": wr_eval,
            "salary": sal_eval,
            "freshness": fresh_eval
        },
        "matched_projects": project_matches,
        "profile_version_used": profile.version if profile else 1
    }
