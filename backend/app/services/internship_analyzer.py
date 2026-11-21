"""
Ark Abroad Career Intelligence - Internship & Work Rights Analyzer (Phase 5)
Analyzes employment, graduate, and internship advertisements against Fair Work Ombudsman principles.

CRITICAL PRINCIPLES:
1. NEVER declares an unpaid internship definitively "legal" or "illegal".
2. Distinguishes approved vocational placement criteria from potential employment relationships.
3. Identifies missing terms (e.g. lack of award reference, missing pay rate, unspecified hours).
4. Directs candidate to Fair Work Ombudsman student placement resources.
"""

import re
from typing import Dict, Any, List

def analyze_internship_posting(raw_text: str) -> Dict[str, Any]:
    """
    Evaluates internship text against Fair Work criteria.
    Extracts payment status, stated hours, vocational placement wording,
    award references, and missing contract terms.
    """
    if not raw_text or not raw_text.strip():
        return {
            "payment_status": "unclear",
            "payment_detail": "No text provided",
            "duties": [],
            "stated_hours": None,
            "vocational_placement_criteria": {
                "course_requirement_mentioned": False,
                "authorized_institution_mentioned": False,
                "observation_vs_productive_work": "unclear"
            },
            "award_references": [],
            "missing_terms": ["Remuneration", "Hours", "Duties"],
            "guidance_summary": "Compensation terms are unspecified. Clarify before applying whether this position is paid or an authorized course placement.",
            "fair_work_guidance_url": "https://www.fairwork.gov.au/starting-employment/unpaid-work/student-placements",
            "disclaimer": "Ark Abroad provides workplace informational guidance only and does not declare an arrangement legal or illegal. Consult the Fair Work Ombudsman or an employment law specialist for binding determinations."
        }

    text = raw_text.strip()
    lower_text = text.lower()

    # 1. Paid vs Unpaid classification
    payment_status = "unclear"
    payment_detail = "Compensation terms not explicitly stated in advertisement"

    if re.search(r'\bunpaid\b|\bvoluntary\b|\bvolunteer\b|\bexpenses only\b|\bstipend only\b', lower_text):
        payment_status = "unpaid"
        payment_detail = "Explicitly advertised as unpaid or volunteer/expenses-only arrangement."
    elif re.search(r'\bpaid\b|\$\s*\d+|\baud\b|\bhourly rate\b|\bsalary\b|\baward rate\b|\bper hour\b|\bp\.a\.\b', lower_text):
        payment_status = "paid"
        sal_match = re.search(r'(?:\$|AUD\s*)\s*(\d+(?:,\d{3})*(?:\.\d{2})?(?:\s*[-–to]+\s*\$?\s*\d+(?:,\d{3})*)?)', text, re.IGNORECASE)
        detail = sal_match.group(0) if sal_match else "Paid remuneration mentioned"
        payment_detail = f"Advertised as paid: {detail}"

    # 2. Vocational Placement Wording Check (Fair Work Act 2009 s.12)
    course_req = bool(re.search(r'\b(?:vocational placement|course requirement|academic credit|university credit|for credit|wil|work integrated learning)\b', lower_text))
    institution_req = bool(re.search(r'\b(?:university|enrolled in|tertiary|cricos|education provider)\b', lower_text))

    observation_vs_work = "productive_work_indicated" if any(w in lower_text for w in [
        "responsible for", "deliver", "ship code", "production", "daily tasks", "client work", "manage"
    ]) else "observational_indicated"

    # 3. Stated Hours
    hours_match = re.search(r'(\d{1,2}(?:\s*[-–to]+\s*\d{1,2})?\s*hours?\s*(?:per\s*week|\/week|\/wk|a week|fortnight))', text, re.IGNORECASE)
    stated_hours = hours_match.group(0) if hours_match else None

    # 4. Award & Contract References
    award_refs = []
    for award in ["Modern Award", "Professional Employees Award", "Clerks Private Sector Award", "Fair Work Act", "National Employment Standards", "NES"]:
        if award.lower() in lower_text:
            award_refs.append(award)
    if payment_status == "unpaid" and "Fair Work Act 2009 s.12" not in award_refs:
        award_refs.append("Fair Work Act 2009 s.12")

    # 5. Missing Essential Terms
    missing_terms = []
    if payment_status == "unclear":
        missing_terms.append("Pay rate or explicit remuneration clause")
    if not stated_hours:
        missing_terms.append("Expected weekly working hours")
    if not award_refs:
        missing_terms.append("Applicable Modern Award or employment instrument")
    if payment_status == "unpaid" and not course_req:
        missing_terms.append("Confirmation of approved academic/vocational placement status under Fair Work Act")

    # 6. Evaluation Guidance Summary
    if payment_status == "unpaid":
        if course_req and institution_req:
            guidance = "Advertisement references academic/course placement terms. Under the Fair Work Act 2009, vocational placements that are an authorized requirement of an approved course may lawfully be unpaid. Ensure your university formally authorizes the placement agreement."
        else:
            guidance = "Advertisement indicates unpaid work without clear reference to an approved university course requirement. If an intern performs productive work that benefits the business rather than observational learning, an employment relationship may exist. Review against Fair Work Ombudsman guidelines."
    elif payment_status == "paid":
        guidance = "Advertisement offers paid remuneration. Ensure hours and pay meet or exceed the relevant Modern Award (e.g. Professional Employees Award) and comply with Condition 8105 fortnight limits if holding a Student visa."
    else:
        guidance = "Compensation terms are unspecified. Clarify before applying whether this position is paid or an authorized course placement."

    return {
        "payment_status": payment_status,
        "payment_detail": payment_detail,
        "stated_hours": stated_hours,
        "vocational_placement_criteria": {
            "course_requirement_mentioned": course_req,
            "authorized_institution_mentioned": institution_req,
            "observation_vs_productive_work": observation_vs_work
        },
        "award_references": award_refs,
        "missing_terms": missing_terms,
        "guidance_summary": guidance,
        "fair_work_guidance_url": "https://www.fairwork.gov.au/starting-employment/unpaid-work/student-placements",
        "disclaimer": "Ark Abroad provides workplace informational guidance only and does not declare an arrangement legal or illegal. Consult the Fair Work Ombudsman or an employment law specialist for binding determinations."
    }
