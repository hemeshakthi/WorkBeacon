"""
Ark Abroad Career Intelligence - Adaptive Query Router (Phase 6)
Analyzes user intents to determine optimal execution paths:
- DIRECT_MODEL: grammar/cosmetic rewrites (no RAG needed)
- STRUCTURED_SQL: past contact CRM/job status lookups
- Targeted Collection RAG: Ark methodology, Visa, Fair Work, Labour market
- HYBRID_CROSS_CORPUS: multi-domain knowledge synthesis
Prevents unnecessary agent orchestration or heavy retrieval on trivial buttons.
"""

import re
from typing import Dict, Any, List

ROUTE_DIRECT_MODEL = "DIRECT_MODEL"
ROUTE_STRUCTURED_SQL = "STRUCTURED_SQL"
ROUTE_ARK_METHODOLOGY = "ARK_METHODOLOGY"
ROUTE_VISA_OFFICIAL = "VISA_OFFICIAL"
ROUTE_EMPLOYMENT_FAIRWORK = "EMPLOYMENT_FAIRWORK"
ROUTE_LABOUR_MARKET = "LABOUR_MARKET"
ROUTE_CANDIDATE_EVIDENCE = "CANDIDATE_EVIDENCE"
ROUTE_HYBRID_CROSS_CORPUS = "HYBRID_CROSS_CORPUS"

def route_query_intent(query: str, context_metadata: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Classifies user inquiry and assigns appropriate retrieval collection and strategy.
    """
    q_clean = query.strip()
    q_lower = q_clean.lower()

    # 1. Direct Model (Sentence rewrite / cosmetic polish / word count)
    if any(p in q_lower for p in [
        "rewrite this sentence", "fix grammar", "make it sound more polite",
        "shorten this paragraph", "check spelling", "rephrase", "condense to 50 words"
    ]) and not any(k in q_lower for k in ["visa", "fair work", "methodology", "rule", "project"]):
        return {
            "route": ROUTE_DIRECT_MODEL,
            "target_collection": None,
            "requires_rag": False,
            "reason": "Stylistic or grammatical rewrite does not require external evidence retrieval."
        }

    # 2. Structured SQL (Contact stage, past messages, reminders)
    if any(p in q_lower for p in [
        "what stage is", "did i message", "contact history with", "remind me to", "my saved jobs"
    ]):
        return {
            "route": ROUTE_STRUCTURED_SQL,
            "target_collection": "user_private_contacts",
            "requires_rag": False,
            "reason": "Direct transactional SQL database query for candidate CRM state."
        }

    # 3. Candidate Private Evidence & Projects
    if any(p in q_lower for p in [
        "my projects", "my resume", "my experience", "am i qualified",
        "proof links for my", "traceguard", "ledgermesh", "sugarbot"
    ]):
        return {
            "route": ROUTE_CANDIDATE_EVIDENCE,
            "target_collection": "user_private_candidate",
            "requires_rag": True,
            "reason": "Candidate's private evidence portfolio and confirmed skills required."
        }

    # 4. Visa & Statutory Work Rights
    if any(k in q_lower for k in [
        "visa", "8105", "8104", "subclass 500", "subclass 485", "482", "186", "189", "190", "491",
        "vevo", "fortnight", "semester break", "scheduled break", "study requirement"
    ]):
        return {
            "route": ROUTE_VISA_OFFICIAL,
            "target_collection": "australia_visa_official",
            "requires_rag": True,
            "reason": "Australian statutory visa conditions and Department of Home Affairs rules required."
        }

    # 5. Employment & Fair Work
    if any(k in q_lower for k in [
        "fair work", "unpaid", "vocational placement", "modern award", "trial shift",
        "internship legal", "internship pay", "section 12", "nes"
    ]):
        return {
            "route": ROUTE_EMPLOYMENT_FAIRWORK,
            "target_collection": "australia_employment",
            "requires_rag": True,
            "reason": "Fair Work Act 2009 standards and vocational placement guidelines required."
        }

    # 6. Labour Market & Shortages
    if any(k in q_lower for k in [
        "occupation shortage", "osl", "csol", "anzsco", "261313", "261312",
        "market demand", "software engineer demand", "tsmit"
    ]):
        return {
            "route": ROUTE_LABOUR_MARKET,
            "target_collection": "australia_labour_market",
            "requires_rag": True,
            "reason": "Jobs and Skills Australia labour market shortage and salary data required."
        }

    # 7. Ark Methodology
    if any(k in q_lower for k in [
        "ark methodology", "outreach rule", "how many questions", "first contact",
        "ask for referral", "connection note", "word count limit", "follow up timing"
    ]):
        return {
            "route": ROUTE_ARK_METHODOLOGY,
            "target_collection": "ark_methodology",
            "requires_rag": True,
            "reason": "Ark Abroad networking principles and high-signal outreach rules required."
        }

    # 8. Default: Hybrid Cross-Corpus Retrieval
    return {
        "route": ROUTE_HYBRID_CROSS_CORPUS,
        "target_collection": "all",
        "requires_rag": True,
        "reason": "General or exploratory career query across multiple knowledge domains."
    }
