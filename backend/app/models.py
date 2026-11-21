import uuid
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Text, Boolean, Integer, Float, ForeignKey, DateTime, Date, JSON
)
from sqlalchemy.orm import relationship
from backend.app.database import Base

def gen_uuid():
    return str(uuid.uuid4())

def utc_now():
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    auth_subject = Column(String(255), unique=True, nullable=False, index=True)
    email = Column(String(255), nullable=True)
    status = Column(String(50), default="active")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    profile = relationship("CandidateProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    work_rights = relationship("WorkRightsProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    education = relationship("Education", back_populates="user", cascade="all, delete-orphan")
    experiences = relationship("Experience", back_populates="user", cascade="all, delete-orphan")
    projects = relationship("Project", back_populates="user", cascade="all, delete-orphan")
    skill_evidences = relationship("SkillEvidence", back_populates="user", cascade="all, delete-orphan")
    resume_files = relationship("ResumeFile", back_populates="user", cascade="all, delete-orphan")
    career_goals = relationship("CareerGoal", back_populates="user", cascade="all, delete-orphan")
    contacts = relationship("Contact", back_populates="user", cascade="all, delete-orphan")
    jobs = relationship("Job", back_populates="user", cascade="all, delete-orphan")
    shifts = relationship("WorkShift", back_populates="user", cascade="all, delete-orphan")
    reminders = relationship("Reminder", back_populates="user", cascade="all, delete-orphan")
    company_research_tasks = relationship("CompanyResearchTask", back_populates="user", cascade="all, delete-orphan")
    workflow_runs = relationship("WorkflowRun", back_populates="user", cascade="all, delete-orphan")
    next_best_actions = relationship("NextBestAction", back_populates="user", cascade="all, delete-orphan")
    privacy_consents = relationship("PrivacyConsent", back_populates="user", cascade="all, delete-orphan")
    usage_quota = relationship("UserUsageQuota", back_populates="user", uselist=False, cascade="all, delete-orphan")

class CandidateProfile(Base):
    __tablename__ = "candidate_profiles"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    display_name = Column(String(255), nullable=False)
    headline = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    target_roles = Column(JSON, default=list)
    preferred_states = Column(JSON, default=list)
    timezone = Column(String(100), default="Australia/Sydney")
    communication_preferences = Column(JSON, default=dict)
    version = Column(Integer, default=1)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="profile")

class Education(Base):
    __tablename__ = "education"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    institution = Column(String(255), nullable=False)
    qualification = Column(String(255), nullable=False)
    field = Column(String(255), nullable=False)
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    grade = Column(String(100), nullable=True)
    location = Column(String(255), nullable=True)
    source = Column(String(100), default="resume_extracted")
    status = Column(String(50), default="unconfirmed")  # unconfirmed, confirmed, corrected, ignored
    confirmed_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="education")

class Experience(Base):
    __tablename__ = "experiences"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    organisation = Column(String(255), nullable=False)
    title = Column(String(255), nullable=False)
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    location = Column(String(255), nullable=True)
    employment_type = Column(String(100), nullable=True)
    bullets = Column(JSON, default=list)
    skills = Column(JSON, default=list)
    source = Column(String(100), default="resume_extracted")
    status = Column(String(50), default="unconfirmed")  # unconfirmed, confirmed, corrected, ignored
    confirmed_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="experiences")

class Project(Base):
    __tablename__ = "projects"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    category = Column(String(255), nullable=False)
    one_liner = Column(Text, nullable=False)
    problem = Column(Text, nullable=True)
    outcome = Column(Text, nullable=True)
    contribution = Column(Text, nullable=False)
    contribution_bullets = Column(JSON, default=list)
    architecture = Column(Text, nullable=True)
    technologies = Column(JSON, default=list)
    proof_links = Column(JSON, default=list)
    use_in_outreach = Column(Boolean, default=True)
    visibility = Column(String(50), default="private")
    status = Column(String(50), default="unconfirmed")  # unconfirmed, confirmed, corrected, ignored
    confirmed_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="projects")

class SkillEvidence(Base):
    __tablename__ = "skill_evidence"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill = Column(String(255), nullable=False)
    evidence_type = Column(String(50), nullable=False)  # project, experience, certification, education
    evidence_id = Column(String(36), nullable=False)
    supporting_text = Column(Text, nullable=False)
    source_excerpt = Column(Text, nullable=True)
    status = Column(String(50), default="unconfirmed")  # unconfirmed, self_declared, user_confirmed, verified
    source = Column(String(100), default="resume_extracted")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="skill_evidences")

class ResumeFile(Base):
    __tablename__ = "resume_files"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    object_key = Column(String(500), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_hash = Column(String(100), nullable=False)
    file_size = Column(Integer, nullable=False)
    mime_type = Column(String(100), default="application/pdf")
    consent = Column(Boolean, default=True)
    retention_until = Column(DateTime(timezone=True), nullable=True)
    parse_status = Column(String(50), default="pending")  # pending, processing, parsed, failed
    extracted_data = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="resume_files")

class CareerGoal(Base):
    __tablename__ = "career_goals"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role_family = Column(String(255), nullable=False)
    industry = Column(String(255), nullable=True)
    location = Column(String(255), nullable=True)
    seniority = Column(String(100), nullable=True)
    work_arrangement = Column(String(100), nullable=True)
    priority = Column(Integer, default=1)
    target_date = Column(Date, nullable=True)

    user = relationship("User", back_populates="career_goals")

class WorkRightsProfile(Base):
    __tablename__ = "work_rights_profiles"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    visa_subclass = Column(String(50), nullable=False, default="500")
    visa_name = Column(String(255), nullable=False, default="Student visa (subclass 500)")
    stream = Column(String(100), nullable=True)
    primary_applicant = Column(Boolean, default=True)
    condition_codes = Column(JSON, default=lambda: ["8105"])
    expiry_date = Column(Date, nullable=True)
    current_location = Column(String(50), default="onshore")
    course_status = Column(String(50), default="in_session")
    term_start_date = Column(Date, nullable=True)
    term_end_date = Column(Date, nullable=True)
    scheduled_breaks = Column(JSON, default=list)
    verification_date = Column(Date, nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    verification_state = Column(String(50), default="unverified")
    course_in_session = Column(Boolean, default=True)
    fortnight_hour_limit = Column(Integer, default=48)
    is_research_degree = Column(Boolean, default=False)
    mandatory_placement = Column(Boolean, default=False)
    encrypted_notes = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="work_rights")

    @property
    def verification_status(self) -> str:
        return self.verification_state or "unverified"

    @property
    def verification_notes(self) -> Optional[str]:
        return self.encrypted_notes

class WorkShift(Base):
    __tablename__ = "work_shifts"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    employer_label = Column(String(255), nullable=False)

    @property
    def employer(self) -> str:
        return self.employer_label
    shift_date = Column(Date, nullable=False)
    start_time = Column(String(20), nullable=True)
    end_time = Column(String(20), nullable=True)
    unpaid_break_minutes = Column(Integer, default=0)
    hours = Column(Float, nullable=False)
    timezone = Column(String(100), default="Australia/Sydney")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="shifts")

class Source(Base):
    __tablename__ = "sources"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    canonical_url = Column(Text, unique=True, nullable=False)
    publisher = Column(String(255), nullable=False)
    source_type = Column(String(100), nullable=False)
    jurisdiction = Column(String(100), default="Commonwealth")
    subclass_or_condition = Column(String(100), nullable=True)
    published_at = Column(DateTime(timezone=True), nullable=True)
    effective_from = Column(Date, nullable=True)
    effective_to = Column(Date, nullable=True)
    retrieved_at = Column(DateTime(timezone=True), default=utc_now)
    content_hash = Column(String(64), nullable=False)
    raw_snapshot = Column(Text, nullable=True)
    exact_passage = Column(Text, nullable=True)
    review_status = Column(String(50), default="approved")
    supersedes_version = Column(String(36), nullable=True)
    access_scope = Column(String(50), default="public")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    rules = relationship("VisaRule", back_populates="source", cascade="all, delete-orphan")

class VisaRule(Base):
    __tablename__ = "visa_rules"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    source_id = Column(String(36), ForeignKey("sources.id", ondelete="CASCADE"), nullable=False)
    rule_code = Column(String(50), nullable=False, index=True)
    subclass = Column(String(50), nullable=False, index=True)
    stream = Column(String(100), nullable=True)
    summary = Column(Text, nullable=False)
    verbatim_text = Column(Text, nullable=False)
    effective_from = Column(Date, nullable=True)
    effective_to = Column(Date, nullable=True)
    review_status = Column(String(50), default="approved")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    source = relationship("Source", back_populates="rules")

class Company(Base):
    __tablename__ = "companies"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    domain = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    industry = Column(String(255), nullable=True)
    locations = Column(JSON, default=list)
    overview = Column(JSON, default=dict)
    products = Column(JSON, default=list)
    engineering_signals = Column(JSON, default=list)
    hiring_signals = Column(JSON, default=list)
    current_roles = Column(JSON, default=list)
    hiring_sponsorship_language = Column(Text, nullable=True)
    team_context = Column(JSON, default=list)
    conversation_topics = Column(JSON, default=list)
    unknowns = Column(JSON, default=list)
    sources = Column(JSON, default=list)
    sourced_facts = Column(JSON, default=list)
    inferences = Column(JSON, default=list)
    recommendations = Column(JSON, default=list)
    research_status = Column(String(50), default="unresearched")
    last_researched_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    jobs = relationship("Job", back_populates="company")
    contacts = relationship("Contact", back_populates="company_entity")
    research_tasks = relationship("CompanyResearchTask", back_populates="company")

class CompanyResearchTask(Base):
    __tablename__ = "company_research_tasks"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="SET NULL"), nullable=True, index=True)
    company_name = Column(String(255), nullable=False)
    domain = Column(String(255), nullable=False)
    job_id = Column(String(36), ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True)
    target_role = Column(String(255), nullable=True)
    location = Column(String(255), nullable=True)
    status = Column(String(50), default="pending")  # pending, fetching_sources, extracting_signals, synthesizing_report, completed, failed
    progress_pct = Column(Integer, default=0)
    current_step = Column(String(255), default="Task initiated")
    events = Column(JSON, default=list)
    result = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="company_research_tasks")
    company = relationship("Company", back_populates="research_tasks")

class Job(Base):
    __tablename__ = "jobs"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    company_name = Column(String(255), nullable=True)
    raw_text = Column(Text, nullable=True)
    parsed_requirements = Column(JSON, default=list)
    parsed_data = Column(JSON, default=dict)
    source_spans = Column(JSON, default=list)
    profile_version_used = Column(Integer, nullable=True)
    sponsorship_statement = Column(String(100), default="not_stated")
    location = Column(JSON, default=dict)
    work_arrangement = Column(String(50), default="hybrid")
    employment_type = Column(String(50), nullable=True)
    salary = Column(JSON, nullable=True)
    posted_date = Column(String(50), nullable=True)
    closing_date = Column(String(50), nullable=True)
    confidence = Column(Float, default=1.0)
    status = Column(String(50), default="saved")
    source_url = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="jobs")
    company = relationship("Company", back_populates="jobs")

class Contact(Base):
    __tablename__ = "contacts"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="SET NULL"), nullable=True, index=True)
    name = Column(String(255), nullable=False)
    role = Column(String(255), nullable=True)
    company = Column(String(255), nullable=True)
    location = Column(String(255), nullable=True)
    context_excerpt = Column(Text, nullable=True)
    public_work_url = Column(Text, nullable=True)
    why_contacting = Column(Text, nullable=True)
    profile_url = Column(Text, nullable=True)
    source_url = Column(Text, nullable=True)
    provenance = Column(String(50), default="user_supplied")
    stage = Column(String(50), default="Researched")
    do_not_contact = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)

    # Phase 7 additions
    linked_job_id = Column(String(36), ForeignKey("jobs.id", ondelete="SET NULL"), nullable=True, index=True)
    candidate_project_id = Column(String(36), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True)
    user_relationship = Column(String(100), default="none_direct")
    is_archived = Column(Boolean, default=False)
    research_data = Column(JSON, default=dict)
    why_this_contact = Column(JSON, default=dict)
    relationship_links = Column(JSON, default=list)
    notes_history = Column(JSON, default=list)
    replied_at = Column(DateTime(timezone=True), nullable=True)
    last_contacted_at = Column(DateTime(timezone=True), nullable=True)

    # Phase 9 additions (Relationship Memory & Pipeline)
    email = Column(String(255), nullable=True, index=True)
    topics_discussed = Column(JSON, default=list)
    recipient_requests = Column(JSON, default=list)
    candidate_commitments = Column(JSON, default=list)
    recipient_commitments = Column(JSON, default=list)
    pending_actor = Column(String(50), default="candidate")
    next_action = Column(Text, nullable=True)
    next_action_due = Column(DateTime(timezone=True), nullable=True, index=True)
    last_interaction_at = Column(DateTime(timezone=True), nullable=True)
    source_message_ids = Column(JSON, default=list)
    user_corrections = Column(Text, nullable=True)
    email_body_retention = Column(String(50), default="compact_summary")
    weekly_goal = Column(Integer, default=15)
    goal_enabled = Column(Boolean, default=True)

    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="contacts")
    company_entity = relationship("Company", back_populates="contacts")
    linked_job = relationship("Job", foreign_keys=[linked_job_id])
    candidate_project = relationship("Project", foreign_keys=[candidate_project_id])

class OutreachRecord(Base):
    __tablename__ = "outreach_records"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    contact_id = Column(String(36), nullable=True)
    job_id = Column(String(36), nullable=True)
    message_type = Column(String(100), nullable=False)
    tone = Column(String(50), default="Neutral")
    draft_text = Column(Text, nullable=False)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    reply_text = Column(Text, nullable=True)
    reply_intent = Column(String(100), nullable=True)
    validation_passed = Column(Boolean, default=True)
    status = Column(String(50), default="drafted")

    # Phase 8 additions
    strategy = Column(JSON, default=dict)
    quality_checks = Column(JSON, default=list)
    evidence_claims = Column(JSON, default=list)
    pinned_project_ids = Column(JSON, default=list)
    prompt_version = Column(String(50), default="v1.0")
    policy_version = Column(String(100), default="ark_outreach_policy_v1")
    model_identity = Column(String(100), default="Ark FastAPI Grounded Engine")
    repair_attempted = Column(Boolean, default=False)
    repair_successful = Column(Boolean, default=False)
    previous_draft_text = Column(Text, nullable=True)
    channel = Column(String(50), default="LinkedIn")
    word_count = Column(Integer, nullable=True)
    question_count = Column(Integer, nullable=True)

    # Phase 9 additions (Reply Copilot & Pipeline)
    reply_evidence_span = Column(Text, nullable=True)
    reply_commitments = Column(JSON, default=dict)
    reply_urgency = Column(String(50), default="medium")
    next_actor = Column(String(50), default="candidate")
    reply_draft_text = Column(Text, nullable=True)
    reply_draft_approved = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

class Reminder(Base):
    __tablename__ = "reminders"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    due_date = Column(DateTime(timezone=True), nullable=False)
    related_entity_type = Column(String(50), nullable=True)
    related_entity_id = Column(String(36), nullable=True)
    is_completed = Column(Boolean, default=False)

    # Phase 9 additions (Reminders & Timezone)
    contact_id = Column(String(36), nullable=True, index=True)
    timezone = Column(String(50), default="Australia/Sydney")
    status = Column(String(50), default="active") # active, completed, dismissed, snoozed
    channel = Column(String(50), default="chrome_alarm")

    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="reminders")

class AgentRun(Base):
    __tablename__ = "agent_runs"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    task_type = Column(String(100), nullable=False)
    status = Column(String(50), default="completed")
    input_snapshot = Column(JSON, default=dict)
    output_payload = Column(JSON, default=dict)
    model_version = Column(String(50), nullable=True)
    token_cost = Column(Float, default=0.0)
    latency_ms = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=utc_now)

class CorpusDocument(Base):
    __tablename__ = "corpus_documents"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    collection = Column(String(100), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    publisher = Column(String(255), nullable=False)
    canonical_url = Column(Text, nullable=True)
    document_type = Column(String(50), default="policy_document")
    content_hash = Column(String(64), nullable=False)
    version = Column(String(50), default="v2026.11.01")
    raw_content = Column(Text, nullable=False)
    effective_from = Column(Date, nullable=True)
    effective_to = Column(Date, nullable=True)
    is_current = Column(Boolean, default=True)
    access_scope = Column(String(50), default="public", index=True) # public or private
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")

class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    document_id = Column(String(36), ForeignKey("corpus_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    collection = Column(String(100), nullable=False, index=True)
    heading = Column(String(255), nullable=True)
    section_path = Column(String(255), nullable=True)
    chunk_index = Column(Integer, default=0)
    chunk_text = Column(Text, nullable=False)
    token_count = Column(Integer, default=0)
    exact_identifiers = Column(JSON, default=list) # e.g. ["8105", "485", "261313"]
    vector_id = Column(String(100), nullable=True)
    parent_chunk_id = Column(String(36), nullable=True)
    access_scope = Column(String(50), default="public", index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    content_hash = Column(String(64), nullable=False)
    metadata_payload = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    document = relationship("CorpusDocument", back_populates="chunks")

class RetrievalBenchmarkRun(Base):
    __tablename__ = "retrieval_benchmark_runs"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    strategy = Column(String(100), nullable=False) # dense_only, bm25_only, rrf, dbsf, reranked_hybrid
    corpus_version = Column(String(50), default="v2026.11.01")
    recall_at_5 = Column(Float, default=0.0)
    precision_at_5 = Column(Float, default=0.0)
    mrr = Column(Float, default=0.0)
    ndcg = Column(Float, default=0.0)
    exact_code_recall = Column(Float, default=0.0)
    latency_ms = Column(Integer, default=0)
    report_payload = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utc_now)

class WorkflowRun(Base):
    __tablename__ = "workflow_runs"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    thread_id = Column(String(100), nullable=False, index=True)
    intent = Column(String(50), nullable=False)
    complexity = Column(String(20), default="multi_step")
    status = Column(String(50), default="running") # running, interrupted_awaiting_review, completed, failed
    current_node = Column(String(100), nullable=True)
    completed_nodes = Column(JSON, default=list)
    state_snapshot = Column(JSON, default=dict)
    shared_entity_ids = Column(JSON, default=dict)
    tool_calls = Column(JSON, default=list)
    blocker_question = Column(String(500), nullable=True)
    blocker_answer = Column(Text, nullable=True)
    approval_status = Column(String(50), nullable=True) # pending, approved, rejected
    approval_actor = Column(String(100), nullable=True)
    approval_payload_hash = Column(String(64), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    result_payload = Column(JSON, default=dict)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="workflow_runs")

class NextBestAction(Base):
    __tablename__ = "next_best_actions"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    action_type = Column(String(50), nullable=False) # missing_evidence, job_review, work_rights_recheck, pending_reply, reminder_due, interview_prep, stale_company
    priority = Column(Integer, default=3) # 1 (highest) to 5 (lowest)
    title = Column(String(255), nullable=False)
    why_rationale = Column(Text, nullable=False)
    related_entity_type = Column(String(50), nullable=True) # job, contact, visa, profile, company
    related_entity_id = Column(String(36), nullable=True)
    action_button_label = Column(String(100), default="View")
    target_view = Column(String(50), default="today") # today, jobs, network, visa, profile, messages
    status = Column(String(50), default="active") # active, dismissed, completed
    freshness_timestamp = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="next_best_actions")

def current_utc_date():
    return datetime.now(timezone.utc).date()

# ==================== PHASE 11: OBSERVABILITY, PRIVACY, QUOTAS & BENCHMARKS ====================

class AuditTrace(Base):
    __tablename__ = "audit_traces"
    id = Column(String(64), primary_key=True, default=gen_uuid)
    user_id_hash = Column(String(64), nullable=False, index=True)
    trace_id = Column(String(64), nullable=False, index=True)
    route = Column(String(128), nullable=False)
    agent_node = Column(String(64), nullable=True)
    model_version = Column(String(64), nullable=True)
    prompt_version = Column(String(32), nullable=True)
    corpus_version = Column(String(32), nullable=True)
    source_ids = Column(JSON, nullable=True)
    latency_ms = Column(Integer, default=0)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    estimated_cost_usd = Column(Float, default=0.0)
    validation_result = Column(String(32), nullable=True)
    error_category = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, index=True)

class PrivacyConsent(Base):
    __tablename__ = "privacy_consents"
    id = Column(String(64), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    consent_type = Column(String(64), nullable=False) # resume_parsing, pasted_email_processing, company_research, analytics
    granted = Column(Boolean, default=False, nullable=False)
    granted_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    ip_hash = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="privacy_consents")

class UserUsageQuota(Base):
    __tablename__ = "user_usage_quotas"
    id = Column(String(64), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    daily_token_limit = Column(Integer, default=50000)
    daily_tokens_used = Column(Integer, default=0)
    monthly_budget_usd = Column(Float, default=10.0)
    monthly_cost_used = Column(Float, default=0.0)
    last_reset_date = Column(Date, default=current_utc_date)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="usage_quota")

class EvaluationBenchmark(Base):
    __tablename__ = "evaluation_benchmarks"
    id = Column(String(64), primary_key=True, default=gen_uuid)
    benchmark_type = Column(String(64), nullable=False, index=True) # rag_retrieval, extraction_accuracy, agent_fault_injection
    strategy_or_model = Column(String(64), nullable=False)
    metrics_payload = Column(JSON, nullable=False)
    passed = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

