"""
Ark Abroad Career Intelligence - Canonical Seed Corpora (Phase 6)
Contains verified knowledge documents across the six foundational corpora:
1. ark_methodology
2. australia_visa_official
3. australia_employment
4. australia_labour_market
5. company_public_research
6. user_private_candidate (dynamically generated from user's confirmed resume/projects)
"""

from typing import List, Dict, Any

SEED_DOCUMENTS: List[Dict[str, Any]] = [
    # ==================== 1. ARK METHODOLOGY ====================
    {
        "id": "doc-ark-method-001",
        "collection": "ark_methodology",
        "title": "Ark Abroad Outreach Methodology & First-Contact Principles",
        "publisher": "Ark Abroad Career Intelligence",
        "canonical_url": "https://arkabroad.com/methodology/outreach-framework",
        "document_type": "methodology_guide",
        "version": "v2026.11.01",
        "effective_from": "2026-01-01",
        "effective_to": None,
        "is_current": True,
        "access_scope": "public",
        "raw_content": """# Ark Abroad Outreach Methodology & First-Contact Principles

## Executive Principle: Reciprocal Value over Transactional Requests
Traditional cold outreach fails because candidates treat hiring managers and senior engineers as gatekeepers from whom to demand referrals or jobs. Ark Abroad's methodology transforms outreach into high-signal professional engagement grounded in verified technical evidence.

## Rule 1: The Single-Question Constraint
Every initial outreach draft must contain exactly one focused question (never zero questions, and never more than one).
- Zero questions creates an awkward dead-end where the recipient has nothing specific to reply to.
- Two or more questions creates cognitive overload and feels like an interrogation or a demanding homework assignment.
- The single question must invite genuine technical or operational perspective, not asking for favors.

## Rule 2: Strict Prohibition on First-Contact Job or Referral Asks
Never ask for a job, internship, hiring referral, or 'coffee chat' in the initial message.
- Disallowed first-contact terms: 'referral', 'refer me', 'hiring for', 'open role', 'can you review my resume', 'give me a chance'.
- Rationale: Trust must precede transaction. Asking for a referral from a stranger before establishing competence signals desperation and burns social capital.
- Appropriate purpose: Validate a shared technical problem, reference an open-source artifact, or inquire about an engineering architecture decision.

## Rule 3: Conciseness & Character Limits (50 to 75 Words)
All LinkedIn connection request notes and first InMails must strictly remain between 50 and 75 words (or under 300 characters for connection notes).
- Long paragraphs trigger immediate skimming or rejection on mobile screens.
- Every sentence must perform work: (1) specific hook referencing their work, (2) your verified technical capability or proof artifact, (3) single relevant inquiry.

## Rule 4: Proof Links & Evidence Anchoring
Do not claim capabilities in the abstract ('I am a passionate fast learner'). Anchor every statement in a concrete artifact or proof link:
- GitHub repository with architecture documentation.
- Live deployed system with verifiable metrics.
- Benchmark reproduction or hackathon achievement.
- Proof links must be formatted cleanly without cluttering the word count.
"""
    },
    {
        "id": "doc-ark-method-002",
        "collection": "ark_methodology",
        "title": "Ark Abroad Follow-up Protocols & Relationship CRM",
        "publisher": "Ark Abroad Career Intelligence",
        "canonical_url": "https://arkabroad.com/methodology/relationship-crm",
        "document_type": "methodology_guide",
        "version": "v2026.11.01",
        "effective_from": "2026-01-01",
        "effective_to": None,
        "is_current": True,
        "access_scope": "public",
        "raw_content": """# Ark Abroad Follow-up Protocols & Relationship CRM

## Relationship Pipeline Lifecycle
Professional networking in the Australian tech market follows an asynchronous trust arc:
1. Researched: Contact identified, recent public technical work analyzed.
2. Drafted: Tailored message generated with proof artifact and single question.
3. Contacted: Initial outreach sent via approved user action.
4. Conversation: Recipient engaged in technical discussion.
5. Opportunity: Conversation naturally transitions to team needs, project collaboration, or sponsorship.

## Follow-up Timing Cadence
- Wait a minimum of 5 to 7 business days before sending a polite follow-up.
- If no reply after two follow-ups, pause for 60 days before re-engaging with a new technical milestone or public work reference.
- Never spam or use automated drip sequences.
"""
    },

    # ==================== 2. AUSTRALIA VISA OFFICIAL ====================
    {
        "id": "doc-visa-500-8105",
        "collection": "australia_visa_official",
        "title": "Student Visa (Subclass 500) and Condition 8105 Work Limitations",
        "publisher": "Department of Home Affairs / Federal Register of Legislation",
        "canonical_url": "https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/student-500",
        "document_type": "statutory_instrument",
        "version": "v2026.11.01",
        "effective_from": "2023-07-01",
        "effective_to": None,
        "is_current": True,
        "access_scope": "public",
        "raw_content": """# Student Visa (Subclass 500) and Condition 8105 Work Limitations

## Core Condition 8105 Statutory Rule
Under Migration Regulations 1994, Schedule 8, Condition 8105:
1. The holder must not engage in work in Australia before the holder's course of study commences.
2. The holder must not engage in work in Australia for more than 48 hours a fortnight while the course is in session.
3. A 'fortnight' means a period of 14 days commencing on a Monday.

## Exceptions & Unlimited Work Rights
Unlimited work hours apply under Condition 8105 strictly in the following statutory exceptions:
- During officially scheduled course breaks published in the registered provider's academic calendar.
- Where the student is enrolled in a Masters by research or Doctoral degree (PhD), once the course of study has commenced.
- Where work is a mandatory vocational placement that forms part of an accredited CRICOS course registered under the ESOS Act.

## Condition 8104: Secondary Visa Holders (Family Members)
Unlike primary holders under 8105, secondary student visa holders subject to Condition 8104:
- Cannot work until the primary visa holder has commenced their course.
- Are strictly limited to 48 hours per fortnight at all times, including during semester breaks.
- Exception: If the primary student visa holder is studying a Master's degree (coursework or research) or Doctorate, family members have unrestricted work rights.
"""
    },
    {
        "id": "doc-visa-485-reforms",
        "collection": "australia_visa_official",
        "title": "Temporary Graduate Visa (Subclass 485) Post-Higher Education Stream Reforms",
        "publisher": "Department of Home Affairs",
        "canonical_url": "https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/temporary-graduate-485",
        "document_type": "policy_directive",
        "version": "v2026.11.01",
        "effective_from": "2024-07-01",
        "effective_to": None,
        "is_current": True,
        "access_scope": "public",
        "raw_content": """# Temporary Graduate Visa (Subclass 485) Post-Higher Education Stream Reforms

## July 2024 Statutory Reforms & Age Caps
Effective 1 July 2024, significant changes were legislated for Subclass 485:
- Age Limit: Applicants must be aged 35 or under at the time of application. (Exemption: Master by research and PhD graduates remain eligible up to age 50; Hong Kong and British National Overseas passport holders remain eligible up to age 50).
- Australian Study Requirement (ASR): Must have completed CRICOS-registered study of at least 2 academic years (minimum 92 weeks) physically in Australia.
- English Requirement: Minimum overall score of IELTS 6.5 with at least 5.5 in each individual component (or PTE Academic equivalent of 57 overall), taken within 1 year before lodging.
- Application Deadline: Must lodge within 6 months of the course completion date (from the date on the official university completion letter, not the graduation ceremony).

## Work Rights Duration
- Bachelor Degree: 2 years.
- Master by Coursework: 2 years.
- Master by Research / PhD: 3 years.
- Indian Nationals under AI-ECTA: Bachelor with first-class honours in STEM/ICT eligible for up to 3 years; Master's for 3 years; Doctoral for 4 years.
- Full unrestricted work rights apply for the entire duration of the grant.
"""
    },
    {
        "id": "doc-visa-482-186-sid",
        "collection": "australia_visa_official",
        "title": "Skills in Demand (Subclass 482) and Employer Nomination Scheme (Subclass 186)",
        "publisher": "Department of Home Affairs",
        "canonical_url": "https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/temporary-skill-shortage-482",
        "document_type": "statutory_instrument",
        "version": "v2026.11.01",
        "effective_from": "2024-11-01",
        "effective_to": None,
        "is_current": True,
        "access_scope": "public",
        "raw_content": """# Skills in Demand (Subclass 482) and Employer Nomination Scheme (Subclass 186)

## Skills in Demand (SID) Subclass 482 Structure
The Skills in Demand visa replaces the Temporary Skill Shortage framework across three primary streams:
1. Specialist Skills Stream: High-salary threshold ($135,000+), fast-tracked processing for non-trades.
2. Core Skills Stream: Occupations on the Core Skills Occupation List (CSOL), salary at or above TSMIT ($73,150 AUD).
3. Labour Agreement Stream: Tailored industry agreements.

## Permanent Residency Pathway via Subclass 186 TRT
- Duration to PR: Sponsoring employers can nominate 482 visa holders for permanent residency under the Temporary Residence Transition (TRT) stream of Subclass 186 after 2 years of sponsored employment (reduced from 3 years).
- Age limit for PR: Generally under 45 years at time of 186 application.
- TSMIT Salary Floor: The Temporary Skilled Migration Income Threshold is indexed annually at $73,150 AUD. Employer must pay the Annual Market Salary Rate (AMSR) which cannot be lower than TSMIT.
"""
    },

    # ==================== 3. AUSTRALIA EMPLOYMENT & FAIR WORK ====================
    {
        "id": "doc-employment-fairwork-internships",
        "collection": "australia_employment",
        "title": "Fair Work Act 2009 Section 12: Vocational Placements and Unpaid Work",
        "publisher": "Fair Work Ombudsman",
        "canonical_url": "https://www.fairwork.gov.au/starting-employment/unpaid-work/student-placements",
        "document_type": "workplace_guidance",
        "version": "v2026.11.01",
        "effective_from": "2024-01-01",
        "effective_to": None,
        "is_current": True,
        "access_scope": "public",
        "raw_content": """# Fair Work Act 2009 Section 12: Vocational Placements and Unpaid Work

## Statutory Definition of Vocational Placement (s.12)
Under section 12 of the Fair Work Act 2009, an unpaid vocational placement is lawful ONLY if it meets all three criteria:
1. The person is undertaking the placement as a requirement of an education or training course authorized under Australian Commonwealth, State, or Territory law.
2. The placement is approved or organized by the educational institution.
3. The person is not entitled to receive any remuneration for the work performed.

## Employment Relationship vs Work Experience
Where work does not satisfy s.12 vocational placement criteria, common law tests determine whether an employment relationship exists:
- Core factor 1: Productive work vs observation. If the intern performs productive duties that the business would otherwise pay an employee to do, an employment contract is presumed.
- Core factor 2: Duration. Brief shadowing (e.g. 1-2 days) is more likely observation; ongoing commitments (e.g. 3 months, 20 hours/week) indicate employment.
- Core factor 3: Primary beneficiary. If the business receives commercial benefit from the intern's deliverables, wages must be paid under the National Employment Standards and applicable Modern Award.

## Modern Award Coverage for Software Engineers
Software developers, engineers, and technical staff are covered under the Professional Employees Award 2020 or Clerks - Private Sector Award 2020. Unpaid 'trial shifts' exceeding the time required to demonstrate skills (typically 1-2 hours) are strictly unlawful.
"""
    },

    # ==================== 4. AUSTRALIA LABOUR MARKET ====================
    {
        "id": "doc-labour-jsa-osl",
        "collection": "australia_labour_market",
        "title": "Jobs and Skills Australia 2026 Occupation Shortage List (OSL) & Tech Skills Demand",
        "publisher": "Jobs and Skills Australia",
        "canonical_url": "https://www.jobsandskills.gov.au/data/occupation-shortage-list",
        "document_type": "labour_market_report",
        "version": "v2026.11.01",
        "effective_from": "2026-01-01",
        "effective_to": None,
        "is_current": True,
        "access_scope": "public",
        "raw_content": """# Jobs and Skills Australia 2026 Occupation Shortage List (OSL) & Tech Skills Demand

## ANZSCO 2613 Software and Applications Programmers Shortage Status
Jobs and Skills Australia (JSA) identifies Software Engineers (ANZSCO 261313) and Developer Programmers (ANZSCO 261312) in persistent national shortage across New South Wales, Victoria, Queensland, South Australia, and Western Australia.

## National Shortage vs Hiring Reality
- OSL indicates macro-economic structural shortage of experienced engineers (3+ years experience in distributed backend, security, and cloud data architecture).
- Graduate / Junior hiring remains competitive: Employers screen heavily for concrete execution ability, testing rigor, and demonstrable systems architecture skills rather than general degree credentials.
- Skill Priorities: Python/FastAPI, Go, Distributed Queues (Kafka/RabbitMQ), PostgreSQL query optimization, and applied AI retrieval systems show highest employer inquiry rates across Australian tech hubs.
"""
    },

    # ==================== 5. COMPANY PUBLIC RESEARCH ====================
    {
        "id": "doc-company-atlassian-eng",
        "collection": "company_public_research",
        "title": "Atlassian Engineering Architecture, Open Work Culture, and Hiring Norms",
        "publisher": "Atlassian Public Engineering Publications",
        "canonical_url": "https://www.atlassian.com/engineering",
        "document_type": "company_research",
        "version": "v2026.11.01",
        "effective_from": "2026-01-01",
        "effective_to": None,
        "is_current": True,
        "access_scope": "public",
        "raw_content": """# Atlassian Engineering Architecture, Open Work Culture, and Hiring Norms

## Engineering Stack & Architectural Focus
- Backend: Java/Spring Boot microservices, Python data services, Kotlin, Go. Heavy use of AWS (EKS, DynamoDB, SQS, RDS Aurora).
- Principles: Distributed resilience, eventual consistency, transactional outbox patterns, automated CI/CD with rigorous unit and integration testing.
- Values: 'Open company, no bullshit', 'Build with heart and balance', 'Be the change you seek'.

## Engaging with Atlassian Engineers
- Atlassian staff appreciate direct technical inquiry about public blog posts, engineering challenges (e.g. multi-tenant Jira isolation, event streaming), and open-source contributions.
- Do not ask for general referrals; cite a specific project or architectural question that aligns with their published work.
"""
    },
    {
        "id": "doc-company-canva-eng",
        "collection": "company_public_research",
        "title": "Canva Systems Engineering, Real-Time Collaboration, and Hiring Focus",
        "publisher": "Canva Public Engineering Publications",
        "canonical_url": "https://canva.dev/blog",
        "document_type": "company_research",
        "version": "v2026.11.01",
        "effective_from": "2026-01-01",
        "effective_to": None,
        "is_current": True,
        "access_scope": "public",
        "raw_content": """# Canva Systems Engineering, Real-Time Collaboration, and Hiring Focus

## Architectural Focus
- Scale: 170M+ monthly active users worldwide.
- Backend: Java, C++, Python, TypeScript. Microservices on AWS, Redis caching layers, WebSockets for collaborative document synchronization (CRDTs and operational transformation).
- Core Values: 'Make complex things simple', 'Be a force for good', 'Empower others'.
"""
    }
]
