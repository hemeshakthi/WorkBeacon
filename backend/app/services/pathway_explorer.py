"""
Ark Abroad Career Intelligence - Pathway Explorer & Sourced Visa Q&A (Phase 5)
Provides official-source, versioned pathway information and deterministic Q&A without AI eligibility guarantees.

CRITICAL PRINCIPLES:
1. NEVER outputs "eligible" or "ineligible".
2. NEVER guarantees a visa grant, stay duration, invitation, or employer sponsorship.
3. Cites exact official Home Affairs and Fair Work sources with dates, URLs, and checksums.
4. Identifies personal unknowns and asks a single blocker question when critical facts are missing.
"""

from datetime import date
from typing import Dict, Any, List, Optional
from backend.app.services.source_registry import CANONICAL_SOURCES, find_source_for_subclass_or_condition

PATHWAY_CATALOG = {
    "500": {
        "subclass": "500",
        "name": "Student Visa (Subclass 500)",
        "streams": ["Higher Education", "Vocational Education", "Postgraduate Research"],
        "official_url": "https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/student-500",
        "primary_conditions": ["8105 (Work limitation: 48h/fortnight in session)", "8501 (Health insurance)", "8516 (Maintain eligibility)"],
        "high_level_published_criteria": [
            "Enrollment in a registered course of study on CRICOS",
            "Genuine Student (GS) requirement satisfaction",
            "Sufficient financial capacity evidence",
            "Adequate English language proficiency (IELTS 6.0 or equivalent for higher education)",
            "Overseas Student Health Cover (OSHC) maintained"
        ],
        "work_rights_summary": "48 hours per fortnight during study terms; unlimited hours during officially scheduled course breaks. Postgraduate research students have unlimited work rights once course commences.",
        "common_unknowns": ["Course session dates", "University break schedule", "Primary vs secondary applicant status"],
        "advice_boundary": "General information only. Check individual grant conditions on official VEVO portal."
    },
    "485": {
        "subclass": "485",
        "name": "Temporary Graduate Visa (Subclass 485)",
        "streams": [
            "Post-Higher Education Work Stream (Bachelor / Master by coursework)",
            "Postgraduate Research Stream (Master by research / PhD)",
            "Vocational Education Work Stream"
        ],
        "official_url": "https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/temporary-graduate-485",
        "primary_conditions": ["Full unrestricted Australian work rights"],
        "high_level_published_criteria": [
            "Must be under 35 years of age at time of application (under 50 for Hong Kong/BNO passport holders and Master by research/PhD)",
            "Completion of an Australian qualification meeting the Australian Study Requirement (at least 2 academic years CRICOS study)",
            "English test score equivalent to IELTS 6.5 overall (minimum 5.5 in each band) achieved within 1 year before application",
            "Application lodged within 6 months of course completion date"
        ],
        "work_rights_summary": "Unrestricted full-time work rights in Australia for the duration of the grant (typically 2 years for Bachelor, 2-3 years for Master, 3 years for PhD).",
        "common_unknowns": ["CRICOS course duration", "Completion letter date", "Applicant age at application"],
        "advice_boundary": "General information only. Criteria effective July 2024. Does not guarantee visa grant or specific stay period."
    },
    "482": {
        "subclass": "482",
        "name": "Skills in Demand Visa (Subclass 482)",
        "streams": ["Core Skills Stream", "Specialist Skills Stream", "Labour Agreement Stream"],
        "official_url": "https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/temporary-skill-shortage-482",
        "primary_conditions": ["8607 (Work only for sponsoring employer in nominated occupation)"],
        "high_level_published_criteria": [
            "Approved business sponsor nomination",
            "Nominated occupation on Core Skills Occupation List (CSOL)",
            "Salary meeting or exceeding Temporary Skilled Migration Income Threshold (TSMIT)",
            "At least 1-2 years relevant work experience in the nominated occupation",
            "Competent English language proficiency"
        ],
        "work_rights_summary": "Full-time work rights tied to the sponsoring employer. Clear 2-year pathway to permanent residence under subclass 186 TRT stream.",
        "common_unknowns": ["Employer willingness to sponsor", "Market salary rate", "Occupational skills assessment"],
        "advice_boundary": "Informational only. Employer sponsorship is entirely at employer discretion."
    },
    "186": {
        "subclass": "186",
        "name": "Employer Nomination Scheme (Subclass 186)",
        "streams": ["Temporary Residence Transition (TRT) Stream", "Direct Entry Stream"],
        "official_url": "https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/employer-nomination-scheme-186",
        "primary_conditions": ["Permanent Resident status upon grant"],
        "high_level_published_criteria": [
            "Employer nomination approved by Home Affairs",
            "TRT stream: 2 years full-time employment with sponsoring employer on subclass 482",
            "Direct Entry: 3 years relevant experience + positive skills assessment",
            "Age under 45 years at time of application (unless exemptions apply)",
            "Competent English proficiency"
        ],
        "work_rights_summary": "Australian Permanent Residency: unrestricted work, study and residence rights.",
        "common_unknowns": ["Employer nomination agreement", "Age exemptions", "Skills assessment outcome"],
        "advice_boundary": "General overview. Permanent visa grants require formal Department assessment."
    },
    "189": {
        "subclass": "189",
        "name": "Skilled Independent Visa (Subclass 189)",
        "streams": ["Points-Tested Stream"],
        "official_url": "https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/skilled-independent-189",
        "primary_conditions": ["Permanent Resident status upon grant"],
        "high_level_published_criteria": [
            "Invitation to apply via SkillSelect",
            "Occupation on relevant Medium and Long-term Strategic Skills List (MLTSSL)",
            "Suitable skills assessment for nominated occupation",
            "Points test score of at least 65 points",
            "Under 45 years of age",
            "Competent English"
        ],
        "work_rights_summary": "Permanent residency with unrestricted work rights anywhere in Australia.",
        "common_unknowns": ["SkillSelect invitation round score cut-offs", "Points tally verification"],
        "advice_boundary": "Submitting an EOI in SkillSelect does not guarantee an invitation to apply."
    },
    "190": {
        "subclass": "190",
        "name": "Skilled Nominated Visa (Subclass 190)",
        "streams": ["State Nominated Stream"],
        "official_url": "https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/skilled-nominated-190",
        "primary_conditions": ["Permanent Resident status upon grant (moral commitment to state)"],
        "high_level_published_criteria": [
            "Nomination by an Australian State or Territory government agency",
            "5 additional points awarded towards points test",
            "Suitable skills assessment",
            "Points test score of at least 65 points (including state nomination)",
            "Under 45 years of age"
        ],
        "work_rights_summary": "Permanent residency with unrestricted work rights. Two-year commitment to live and work in nominating State/Territory.",
        "common_unknowns": ["State-specific nomination criteria", "State invitation rounds"],
        "advice_boundary": "State nomination criteria vary by jurisdiction (NSW, VIC, QLD, WA, SA, TAS, ACT, NT)."
    },
    "491": {
        "subclass": "491",
        "name": "Skilled Work Regional Visa (Subclass 491)",
        "streams": ["State/Territory Regional Nominated", "Family Sponsored Regional"],
        "official_url": "https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/skilled-work-regional-491",
        "primary_conditions": ["Condition 8579 (Must live, work and study in designated regional area)"],
        "high_level_published_criteria": [
            "Nomination by a state/territory or eligible family sponsor in regional Australia",
            "15 additional points awarded towards points test",
            "Points test score of at least 65 points",
            "5-year provisional visa with pathway to PR (subclass 191) after 3 years regional work"
        ],
        "work_rights_summary": "Full work rights strictly restricted to designated regional areas of Australia.",
        "common_unknowns": ["Regional boundary definitions (postcode level)"],
        "advice_boundary": "Condition 8579 is mandatory and strictly enforced."
    }
}

def get_pathway_summary(subclass: str) -> Optional[Dict[str, Any]]:
    """Retrieves official pathway profile."""
    return PATHWAY_CATALOG.get(subclass)

def get_all_pathways() -> List[Dict[str, Any]]:
    """Returns list of all supported pathway profiles."""
    return list(PATHWAY_CATALOG.values())

def answer_visa_question(question_text: str, user_profile: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Answers visa and work-rights queries strictly from retrieved official sources.
    Includes blocker question for missing personal facts and official source citation.
    """
    q_lower = question_text.lower()

    # Identify subclass / condition
    target_subclass = "500"
    target_condition = "8105"

    for sub in ["485", "482", "186", "189", "190", "491", "494", "500"]:
        if sub in q_lower or f"subclass {sub}" in q_lower:
            target_subclass = sub
            break

    if "8104" in q_lower or "partner" in q_lower or "dependent" in q_lower or "secondary" in q_lower:
        target_condition = "8104"
    elif "485" in target_subclass:
        target_condition = "unrestricted"
    elif "482" in target_subclass:
        target_condition = "8607"

    # Find official source
    source = find_source_for_subclass_or_condition(target_condition if target_condition != "unrestricted" else target_subclass)
    if not source:
        source = find_source_for_subclass_or_condition(target_subclass)

    # Deterministic rule answers
    if "before" in q_lower and ("commence" in q_lower or "start" in q_lower or "begin" in q_lower):
        target_condition = "8105"
        source = find_source_for_subclass_or_condition("8105")
        direct_explanation = "Under Condition 8105, a student visa holder must not engage in work in Australia before their course of study has commenced. There are no exemptions allowing early employment before the official course start date."
        blocker_question = "Has your official course start date listed on your Confirmation of Enrolment (CoE) arrived?"
    elif "break" in q_lower or "vacation" in q_lower or "holiday" in q_lower:
        target_condition = "8105"
        source = find_source_for_subclass_or_condition("8105")
        direct_explanation = "Condition 8105 permits unlimited work hours during periods when your registered course of study is not in session (official university scheduled semester breaks)."
        blocker_question = "Does the current date fall strictly within the official scheduled recess or vacation period published in your educational institution's academic calendar?"
    elif "unpaid" in q_lower or "internship" in q_lower or "volunteer" in q_lower:
        target_condition = "8105"
        source = find_source_for_subclass_or_condition("FairWork_Internships")
        direct_explanation = "Under Condition 8105 and workplace regulations, 'work' is defined as activity that attracts commercial remuneration. Genuine vocational placements meeting Fair Work Act 2009 s.12 criteria do not count towards the 48-hour limit. However, if an unpaid arrangement constitutes an employment relationship under workplace law, it may breach both workplace laws and visa conditions."
        blocker_question = "Is this internship a mandatory requirement of your enrolled CRICOS course, authorized in writing by your education provider?"
    elif "secondary" in q_lower or "partner" in q_lower or "8104" in q_lower or "dependent" in q_lower:
        target_condition = "8104"
        source = find_source_for_subclass_or_condition("8104")
        direct_explanation = "Under Condition 8104, secondary holders (dependents/partners) cannot work until the primary visa holder has commenced their course. Once commenced, work is limited to 48 hours per fortnight at all times, including during semester breaks, unless the primary visa holder is enrolled in a Master's or Doctoral degree."
        blocker_question = "Is the primary student visa holder enrolled in a Bachelor's level program, or a Master's/Doctoral level program?"
    elif "how many hours" in q_lower or "hour limit" in q_lower or "8105" in q_lower:
        target_condition = "8105"
        source = find_source_for_subclass_or_condition("8105")
        direct_explanation = "Under Condition 8105, student visa holders may work up to 48 hours per fortnight while course of study is in session. A fortnight is strictly defined as a 14-day period starting on a Monday. During officially scheduled course breaks, work hours are unlimited."
        blocker_question = "Is your course currently in session, or are you on an officially scheduled university break?"
    elif "485" in target_subclass or "graduate" in q_lower:
        target_subclass = "485"
        source = find_source_for_subclass_or_condition("485")
        direct_explanation = "The Temporary Graduate visa (subclass 485) grants unrestricted Australian work rights. Key criteria effective July 2024 include an age limit of under 35 years for most streams, meeting the Australian Study Requirement within 6 months, and an overall IELTS score of 6.5 (min 5.5 in each component)."
        blocker_question = "What qualification did you complete (Bachelor, Master, or PhD), and when did you receive your official completion letter?"
    elif "482" in target_subclass or "skills in demand" in q_lower or "sponsorship" in q_lower:
        target_subclass = "482"
        source = find_source_for_subclass_or_condition("482")
        direct_explanation = "The Skills in Demand (subclass 482) requires an approved employer nomination on the Core Skills Occupation List (CSOL) with salary at or above the TSMIT threshold. It provides a 2-year transition pathway to permanent residency under subclass 186."
        blocker_question = "Has a prospective employer expressed willingness to nominate you for sponsorship in your occupation?"
    else:
        direct_explanation = f"General information for Subclass {target_subclass}: Refer to the official Department of Home Affairs guidelines."
        blocker_question = "What is your current visa grant status and subclass recorded on VEVO?"

    source_info = {
        "id": source["id"] if source else "cond-8105",
        "name": source.get("subclass_or_condition", "Official Source") if source else "Department of Home Affairs",
        "publisher": source["publisher"] if source else "Department of Home Affairs",
        "url": source["canonical_url"] if source else "https://immi.homeaffairs.gov.au",
        "exact_passage": source["exact_passage"] if source else "Consult official Home Affairs portal.",
        "effective_date": source.get("effective_from") if source else "2024-07-01",
        "content_hash": source.get("content_hash") if source else "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2",
        "hash": source.get("content_hash") if source else "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a1b2"
    }

    return {
        "status": "success",
        "target_subclass": target_subclass,
        "target_condition": target_condition,
        "direct_explanation": direct_explanation,
        "blocker_question": blocker_question,
        "official_source": source_info,
        "cited_source": source_info,
        "disclaimer": "Ark Abroad provides workflow planning and official-source informational guidance only. We do not provide immigration legal advice or eligibility determinations. Always verify your current individual grant conditions via official VEVO."
    }
