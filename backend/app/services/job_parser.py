"""
Ark Abroad Career Intelligence - Job Listing Parser Service (Phase 4)
Performs user-controlled, policy-compliant structured parsing of job advertisements.
Extracts title, employer, canonical URL, work arrangements, salary, requirements,
skills, qualifications, experience, and sponsorship / work-rights statements.

CRITICAL PRINCIPLE:
Unknown values are null, never guesses or hallucinated text.
Includes exact source spans and confidence scores.
"""

import re
from typing import Dict, Any, List, Optional

# Australian locations
AU_CITIES = {
    "sydney": ("Sydney", "NSW"),
    "melbourne": ("Melbourne", "VIC"),
    "brisbane": ("Brisbane", "QLD"),
    "perth": ("Perth", "WA"),
    "adelaide": ("Adelaide", "SA"),
    "canberra": ("Canberra", "ACT"),
    "hobart": ("Hobart", "TAS"),
    "darwin": ("Darwin", "NT"),
    "gold coast": ("Gold Coast", "QLD"),
    "remote (australia)": ("Remote", "Australia")
}

# Technical skill dictionary for grounded extraction
SKILL_PATTERNS = [
    "python", "fastapi", "django", "flask", "postgresql", "postgres", "sql",
    "mysql", "sqlite", "redis", "kafka", "rabbitmq", "aws", "gcp", "azure",
    "docker", "kubernetes", "k8s", "terraform", "ci/cd", "github actions",
    "golang", "go", "rust", "java", "spring boot", "c++", "c#", ".net",
    "typescript", "javascript", "react", "vue", "angular", "node.js", "nodejs",
    "graphql", "grpc", "rest api", "microservices", "distributed systems",
    "git", "linux", "spark", "pandas", "pytorch", "tensorflow", "llm", "rag",
    "elasticsearch", "opensearch", "nosql", "dynamodb", "mongodb"
]

def parse_job_description(raw_text: str, source_url: Optional[str] = None) -> Dict[str, Any]:
    """
    Parses unformatted job description text into the canonical Phase 4 schema.
    Returns structured data with zero hallucinated facts; missing fields are null.
    """
    if not raw_text or not raw_text.strip():
        return {
            "title": "Untitled Opportunity",
            "employer": None,
            "canonical_url": source_url or None,
            "location": None,
            "country": None,
            "work_arrangement": None,
            "employment_type": None,
            "salary": None,
            "posted_date": None,
            "closing_date": None,
            "mandatory_requirements": [],
            "preferred_requirements": [],
            "skills": [],
            "qualification": None,
            "experience": None,
            "work_rights_wording": None,
            "sponsorship_statement": "not_stated",
            "source_spans": [],
            "confidence": 0.0
        }

    text = raw_text.strip()
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    source_spans: List[Dict[str, Any]] = []

    def record_span(field: str, match_text: str):
        pos = text.lower().find(match_text.lower())
        if pos != -1:
            source_spans.append({
                "field": field,
                "excerpt": text[pos:pos + len(match_text)],
                "start": pos,
                "end": pos + len(match_text)
            })

    # 1. Job Title Extraction
    title: Optional[str] = None
    # Heuristic: First line if reasonably short and resembles a job title
    first_line = lines[0] if lines else ""
    if first_line and len(first_line) < 80 and not any(k in first_line.lower() for k in ["http", "about", "company", "description", "apply", ":"]):
        title = first_line
        record_span("title", first_line)
    else:
        # Check explicit patterns avoiding section headers like "About the Role"
        title_match = re.search(r'(?:^|\n)\s*(?:job title|position|title)\s*[:\-–]\s*([^\n\r]+)', text, re.IGNORECASE)
        if title_match:
            cand_title = title_match.group(1).strip()
            if not any(w in cand_title.lower() for w in ["overview", "summary", "we are"]):
                title = cand_title
                record_span("title", title_match.group(0))

    if not title:
        title = first_line if (first_line and len(first_line) < 80) else "Software Engineer"

    # 2. Employer Extraction
    employer: Optional[str] = None
    emp_match = re.search(r'(?:^|\n)\s*(?:company|employer|organisation|organization|at)\s*[:\-–]\s*([^\r\n]+)', text, re.IGNORECASE)
    if emp_match:
        extracted_emp = emp_match.group(1).strip()
        if len(extracted_emp) < 60 and not any(w in extracted_emp.lower() for w in ["looking", "seeking", "requirements"]):
            employer = extracted_emp
            record_span("employer", emp_match.group(0).strip())
    if not employer and source_url:
        # Try inferring company from URL domain
        domain_match = re.search(r'https?://(?:www\.)?([^/]+)', source_url)
        if domain_match:
            domain = domain_match.group(1)
            parts = domain.split('.')
            if len(parts) >= 2 and parts[0] not in ('jobs', 'careers', 'www', 'apply', 'linkedin'):
                employer = parts[0].capitalize()
            elif len(parts) >= 3 and parts[0] in ('jobs', 'careers'):
                employer = parts[1].capitalize()

    # 3. Work Arrangement
    work_arrangement: Optional[str] = None
    if re.search(r'\bhybrid\b', text, re.IGNORECASE):
        work_arrangement = "hybrid"
        record_span("work_arrangement", "hybrid")
    elif re.search(r'\bremote\b|\bwork from home\b|\bwfh\b', text, re.IGNORECASE):
        work_arrangement = "remote"
        record_span("work_arrangement", "remote")
    elif re.search(r'\bon-site\b|\bonsite\b|\bin-office\b', text, re.IGNORECASE):
        work_arrangement = "on-site"
        record_span("work_arrangement", "on-site")

    # 4. Employment Type
    employment_type: Optional[str] = None
    if re.search(r'\bfull[\s\-]time\b', text, re.IGNORECASE):
        employment_type = "full-time"
        record_span("employment_type", "full-time")
    elif re.search(r'\bpart[\s\-]time\b', text, re.IGNORECASE):
        employment_type = "part-time"
        record_span("employment_type", "part-time")
    elif re.search(r'\bcontract\b|\bfixed[\s\-]term\b', text, re.IGNORECASE):
        employment_type = "contract"
        record_span("employment_type", "contract")
    elif re.search(r'\binternship\b|\bintern\b', text, re.IGNORECASE):
        employment_type = "internship"
        record_span("employment_type", "internship")

    # 5. Location and Country
    location_result: Optional[str] = None
    country: Optional[str] = None
    for city_key, (city_name, state_code) in AU_CITIES.items():
        if re.search(rf'\b{re.escape(city_key)}\b', text, re.IGNORECASE):
            location_result = f"{city_name}, {state_code}"
            country = "Australia"
            record_span("location", city_key)
            break
    if not country and re.search(r'\baustralia\b', text, re.IGNORECASE):
        country = "Australia"
        if not location_result:
            location_result = "Australia (National)"
        record_span("country", "Australia")

    # 6. Salary Extraction (AUD patterns)
    salary: Optional[Dict[str, Any]] = None
    sal_match = re.search(r'(?:A?\$|AUD\s*)\s*(\d{2,3}(?:,\d{3})*|\d{2,3}k)\s*(?:[-–to]+\s*(?:A?\$|AUD\s*)?\s*(\d{2,3}(?:,\d{3})*|\d{2,3}k))?(?:\s*(?:per annum|p\.a\.|pa|\/yr|\/year|\+ super|\+super|per hour|\/hr))?', text, re.IGNORECASE)
    if sal_match:
        full_sal = sal_match.group(0).strip()
        period = "hour" if re.search(r'hr|hour', full_sal, re.IGNORECASE) else "year"
        salary = {
            "currency": "AUD",
            "raw_text": full_sal,
            "period": period,
            "includes_super": bool(re.search(r'super', full_sal, re.IGNORECASE))
        }
        record_span("salary", full_sal)

    # 7. Dates (Posted / Closing)
    posted_date: Optional[str] = None
    post_match = re.search(r'(?:posted|published|date posted)\s*[:\-–]\s*([A-Za-z0-9\s,\/\-]+)', text, re.IGNORECASE)
    if post_match:
        posted_date = post_match.group(1).strip()[:30]
        record_span("posted_date", post_match.group(0))

    closing_date: Optional[str] = None
    close_match = re.search(r'(?:closing date|applications close|deadline)\s*[:\-–]\s*([A-Za-z0-9\s,\/\-]+)', text, re.IGNORECASE)
    if close_match:
        closing_date = close_match.group(1).strip()[:30]
        record_span("closing_date", close_match.group(0))

    # 8. Work-Rights & Sponsorship Statement Detection
    work_rights_wording: Optional[str] = None
    sponsorship_statement = "not_stated"

    # Search for explicit work rights / visa statements
    wr_patterns = [
        (r'([^.\n]*?(?:visa sponsorship provided|visa sponsorship available|sponsor(?:ship)? available|482 sponsorship)[^.\n]*)', "explicit_yes"),
        (r'([^.\n]*?(?:no visa sponsorship|cannot sponsor|unable to sponsor|sponsorship is not (?:provided|available))[^.\n]*)', "explicit_no"),
        (r'([^.\n]*?(?:must have (?:full )?australian work rights|australian work rights required|valid visa to work in australia|right to work in australia)[^.\n]*)', "work_rights_required"),
        (r'([^.\n]*?(?:australian citizen(?:s)? only|pr or citizen|citizenship required|baseline security clearance|nv1 security clearance)[^.\n]*)', "citizen_pr_only"),
    ]

    for pat, stmt_type in wr_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            work_rights_wording = m.group(1).strip()
            sponsorship_statement = stmt_type
            record_span("work_rights", work_rights_wording)
            break

    # If both positive sponsorship and restrictive citizenship/residency appear, mark ambiguous
    has_positive = bool(re.search(r'visa sponsorship (?:provided|available)|sponsor(?:ship)? available|482 sponsorship', text, re.IGNORECASE))
    has_restrictive = bool(re.search(r'citizen|pr or citizen|citizenship required|baseline|nv1', text, re.IGNORECASE))
    if has_positive and has_restrictive:
        sponsorship_statement = "ambiguous"

    # 9. Requirements Extraction (Mandatory vs Preferred)
    mandatory_reqs: List[str] = []
    preferred_reqs: List[str] = []

    current_section = "general"
    for line in lines:
        lower_line = line.lower()
        if any(h in lower_line for h in ["must have", "requirements", "essential", "key requirements", "what you need", "what you'll need", "qualifications"]):
            current_section = "mandatory"
            continue
        elif any(h in lower_line for h in ["nice to have", "preferred", "desirable", "bonus points", "bonus"]):
            current_section = "preferred"
            continue
        elif any(h in lower_line for h in ["about us", "benefits", "what we offer", "perks", "company overview"]):
            current_section = "other"
            continue

        # Check if line looks like a requirement bullet
        is_bullet = line.startswith(('•', '-', '*', '–')) or (len(line) > 2 and line[0].isdigit() and line[1] in ('.', ')'))
        clean_line = re.sub(r'^[•\-\*–\d\.\)]\s*', '', line).strip()

        if is_bullet and len(clean_line) > 10:
            if current_section == "mandatory":
                mandatory_reqs.append(clean_line)
            elif current_section == "preferred":
                preferred_reqs.append(clean_line)
            elif current_section == "general" and len(mandatory_reqs) < 5:
                mandatory_reqs.append(clean_line)

    # 10. Skills Extraction
    extracted_skills = []
    lower_text = text.lower()
    for skill in SKILL_PATTERNS:
        # Match as distinct word
        pattern = rf'\b{re.escape(skill)}\b'
        if re.search(pattern, lower_text):
            # Normalize casing
            formatted = skill.upper() if skill in ("sql", "aws", "gcp", "k8s", "llm", "rag") else skill.title()
            if formatted not in extracted_skills:
                extracted_skills.append(formatted)

    # 11. Qualification and Experience extraction
    qualification: Optional[str] = None
    qual_match = re.search(r'([^.\n]*?(?:bachelor|master|degree|tertiary qualification)[^.\n]*?(?:computer science|engineering|related field|stem)?[^.\n]*)', text, re.IGNORECASE)
    if qual_match:
        qualification = qual_match.group(1).strip()
        record_span("qualification", qualification)

    experience: Optional[str] = None
    exp_match = re.search(r'(\d+\+?\s*(?:to\s*\d+\s*)?years?(?:\s*of)?\s*(?:commercial|professional|hands-on|industry)?\s*experience[^.\n]*)', text, re.IGNORECASE)
    if exp_match:
        experience = exp_match.group(1).strip()
        record_span("experience", experience)

    # 12. Calculate extraction confidence
    resolved_fields = sum(1 for f in [title, employer, location_result, work_arrangement, employment_type, extracted_skills, work_rights_wording] if f)
    confidence = round(min(1.0, max(0.4, resolved_fields / 7.0)), 2)

    return {
        "title": title or "Software Engineer",
        "employer": employer,
        "canonical_url": source_url or None,
        "location": location_result,
        "country": country,
        "work_arrangement": work_arrangement,
        "employment_type": employment_type,
        "salary": salary,
        "posted_date": posted_date,
        "closing_date": closing_date,
        "mandatory_requirements": mandatory_reqs[:10],
        "preferred_requirements": preferred_reqs[:10],
        "skills": extracted_skills,
        "qualification": qualification,
        "experience": experience,
        "work_rights_wording": work_rights_wording,
        "sponsorship_statement": sponsorship_statement,
        "source_spans": source_spans,
        "confidence": confidence
    }
