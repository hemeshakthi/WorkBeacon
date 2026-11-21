"""
Ark Abroad Career Intelligence - Outreach Strategy & Message Copilot Schemas (Phase 8)
Defines schemas for the grounded 8-type message taxonomy, structured outreach strategies,
deterministic quality gate checks, bounded repairs, and honest diagnostics.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

# 8-Type Message Taxonomy with 'When to use' descriptions
MESSAGE_TAXONOMY_DESCRIPTIONS = {
    "Informational Chat": "When reaching out to a professional to learn about their team's engineering practices, architecture, or industry domain. Strictly NO job or referral asks.",
    "Alumni First Contact": "When reaching out to a graduate from your university working in Australia. Leverages shared alma mater for warm connection without asking for employment.",
    "Technical Conversation": "When initiating a deep technical dialogue around a shared paper, open-source project, conference talk, or engineering blog post.",
    "Post-Conversation Follow-Up": "Sent within 24-48 hours after an informational chat or interview to thank them, provide promised project links, and propose next steps.",
    "Referral Request": "Available ONLY after establishing rapport or existing relationship. Requests referral to an active opening. DISABLED for cold contacts.",
    "Recruiter/Specific Job Enquiry": "Direct inquiry to an internal corporate recruiter or hiring manager regarding an active job vacancy, referencing verified role requirements.",
    "Positive Reply": "Responding enthusiastically to a message or invitation to connect, proposing clear availability times.",
    "Polite Decline/Close": "Respectfully declining an offer or closing a conversation loop with professional warmth."
}

class QualityCheckItem(BaseModel):
    key: str # word_count, question_count, evidence_count, source_count, ask_check, quote_check, attachment_check
    name: str
    passed: bool
    detail: str
    value: Any = None
    threshold: Optional[str] = None
    evidence_ref: Optional[str] = None

class OutreachStrategyOut(BaseModel):
    objective: str
    message_type: str
    relationship_stage: str
    recipient_facts: List[str] = []
    recipient_source_ids: List[str] = []
    candidate_evidence_ids: List[str] = []
    recommended_angle: str
    question: str
    allowed_ask: str
    forbidden_asks: List[str] = []
    policy_version: str = "ark_outreach_policy_v1"

class OutreachDraftIn(BaseModel):
    recipient_name: str
    company_name: Optional[str] = "Target Employer"
    contact_id: Optional[str] = None
    target_job_id: Optional[str] = None
    pinned_project_ids: Optional[List[str]] = []
    message_type: str = "Informational Chat"
    tone: str = "Neutral" # Neutral, Formal, Casual, Direct, Technical
    shared_context: Optional[str] = None
    channel: str = "LinkedIn" # LinkedIn, Email
    mention_work_rights: bool = False
    custom_instructions: Optional[str] = None

class OutreachShortenIn(BaseModel):
    text: str
    target_words: int = 80

class OutreachMoreDirectIn(BaseModel):
    text: str

class OutreachChangeToneIn(BaseModel):
    text: str
    tone: str

class OutreachRewriteSelectionIn(BaseModel):
    full_text: str
    selected_sentence: str
    instructions: Optional[str] = "Make it more concise and impact-focused"

class OutreachStatusUpdateIn(BaseModel):
    status: str # drafted, sent, archived

class DiagnosticsInfo(BaseModel):
    provider: str = "FastAPI Backend Grounded Engine"
    prompt_version: str = "v1.0"
    policy_version: str = "ark_outreach_policy_v1"
    model_identity: str = "Ark Deterministic Orchestrator"
    repaired: bool = False
    untrusted_context_flagged: bool = True

class OutreachDraftOut(BaseModel):
    id: Optional[str] = None
    recipient_name: str
    company_name: str
    message_type: str
    tone: str
    body_text: str
    word_count: int
    question_count: int
    validation_passed: bool
    checks: List[QualityCheckItem]
    strategy: Optional[Dict[str, Any]] = None
    evidence_claims_used: List[str] = []
    diagnostics: DiagnosticsInfo
    repair_attempted: bool = False
    repair_successful: bool = False
    previous_draft_text: Optional[str] = None
    status: str = "drafted"

# 11 Canonical Reply Intents (Ark Outreach Methodology)
REPLY_INTENTS = [
    "positive interest",
    "asks background",
    "requests resume/portfolio",
    "suggests applying",
    "possible referral offer",
    "introduces another person",
    "no current opportunity",
    "decline",
    "do-not-contact",
    "auto-reply",
    "ambiguous"
]

class ReplyAnalysisIn(BaseModel):
    reply_text: str
    prior_thread: Optional[str] = None
    contact_id: Optional[str] = None
    outreach_record_id: Optional[str] = None
    desired_outcome: Optional[str] = "answer_question"
    strip_signature: bool = False
    preview_exact_sent: bool = True

class ReplyAnalysisOut(BaseModel):
    detected_intent: str
    confidence: float = 0.95
    exact_evidence_span: str
    recommended_action: str
    suggested_reply: str
    next_actor: str = "candidate"
    urgency: str = "medium"
    requested_info: List[str] = []
    candidate_commitments: List[str] = []
    recipient_commitments: List[str] = []
    topics_extracted: List[str] = []
    prior_context_used: bool = False
    preview_payload: Optional[Dict[str, Any]] = None

class ReplyDraftIn(BaseModel):
    reply_text: str
    detected_intent: Optional[str] = None
    contact_id: Optional[str] = None
    outreach_record_id: Optional[str] = None
    desired_outcome: str = "answer_question"
    custom_instructions: Optional[str] = None
    confirmed_attachment: bool = False

class ReplyDraftOut(BaseModel):
    draft_text: str
    word_count: int
    detected_intent: str
    desired_outcome: str
    claims_confirmed: bool = True
    evidence_used: List[str] = []
    next_action: str
    next_actor: str = "candidate"
    relationship_stage_advanced: str
