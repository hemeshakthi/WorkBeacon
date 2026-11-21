import uuid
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
    projects = relationship("Project", back_populates="user", cascade="all, delete-orphan")
    contacts = relationship("Contact", back_populates="user", cascade="all, delete-orphan")
    jobs = relationship("Job", back_populates="user", cascade="all, delete-orphan")
    shifts = relationship("WorkShift", back_populates="user", cascade="all, delete-orphan")
    reminders = relationship("Reminder", back_populates="user", cascade="all, delete-orphan")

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

class Project(Base):
    __tablename__ = "projects"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    category = Column(String(255), nullable=False)
    one_liner = Column(Text, nullable=False)
    contribution = Column(Text, nullable=False)
    architecture = Column(Text, nullable=True)
    technologies = Column(JSON, default=list)
    proof_links = Column(JSON, default=list)
    use_in_outreach = Column(Boolean, default=True)
    visibility = Column(String(50), default="private")
    confirmed_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="projects")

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
    verified_at = Column(DateTime(timezone=True), nullable=True)
    verification_state = Column(String(50), default="unverified")
    course_in_session = Column(Boolean, default=True)
    term_start_date = Column(Date, nullable=True)
    term_end_date = Column(Date, nullable=True)
    fortnight_hour_limit = Column(Integer, default=48)
    encrypted_notes = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="work_rights")

class WorkShift(Base):
    __tablename__ = "work_shifts"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    employer_label = Column(String(255), nullable=False)
    shift_date = Column(Date, nullable=False)
    hours = Column(Float, nullable=False)
    timezone = Column(String(100), default="Australia/Sydney")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="shifts")

class Job(Base):
    __tablename__ = "jobs"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    company_name = Column(String(255), nullable=True)
    raw_text = Column(Text, nullable=True)
    parsed_requirements = Column(JSON, default=list)
    sponsorship_statement = Column(String(100), default="not_stated")
    location = Column(JSON, default=dict)
    work_arrangement = Column(String(50), default="hybrid")
    status = Column(String(50), default="saved")
    source_url = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="jobs")

class Contact(Base):
    __tablename__ = "contacts"
    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    role = Column(String(255), nullable=True)
    company = Column(String(255), nullable=True)
    profile_url = Column(Text, nullable=True)
    stage = Column(String(50), default="Researched")
    do_not_contact = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="contacts")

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
    created_at = Column(DateTime(timezone=True), default=utc_now)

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
