"""SQLAlchemy ORM models + Pydantic schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, List, Optional

from pydantic import BaseModel, EmailStr, field_validator
from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID

from core.database import Base


# ── SQLAlchemy ORM Models ─────────────────────────────────────────────────────

class CandidateProfile(Base):
    __tablename__ = "candidate_profiles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(String(64), nullable=False, index=True)
    name = Column(String(255))
    email = Column(String(255))
    phone = Column(String(50))
    location = Column(String(255))
    linkedin = Column(String(512))
    github = Column(String(512))
    summary = Column(Text)
    skills = Column(JSON, default=list)
    experience = Column(JSON, default=list)
    education = Column(JSON, default=list)
    certifications = Column(JSON, default=list)
    projects = Column(JSON, default=list)
    years_of_experience = Column(Integer, default=0)
    raw_text = Column(Text)
    file_path = Column(String(512))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Job(Base):
    __tablename__ = "jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(String(255), unique=True, nullable=False, index=True)
    title = Column(String(255), nullable=False)
    company = Column(String(255))
    location = Column(String(255))
    description = Column(Text)
    url = Column(String(1024))
    platform = Column(String(64))
    salary_min = Column(Integer)
    salary_max = Column(Integer)
    job_type = Column(String(64), default="full-time")
    remote = Column(Boolean, default=False)
    skills_required = Column(JSON, default=list)
    posted_date = Column(String(64))
    match_score = Column(Float)
    discovered_at = Column(DateTime(timezone=True), server_default=func.now())


class Application(Base):
    __tablename__ = "applications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(String(255), unique=True, nullable=False, index=True)
    company = Column(String(255))
    title = Column(String(255))
    platform = Column(String(64))
    applied_at = Column(DateTime(timezone=True), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    resume_version = Column(String(512))
    cover_letter_path = Column(String(512))
    match_score = Column(Float)
    status = Column(String(64), default="applied")  # applied|interview|rejected|offer|withdrawn
    notes = Column(Text)
    ats_score = Column(Integer)


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    finished_at = Column(DateTime(timezone=True))
    status = Column(String(64), default="running")
    jobs_discovered = Column(Integer, default=0)
    jobs_matched = Column(Integer, default=0)
    applications_submitted = Column(Integer, default=0)
    error_log = Column(JSON, default=list)
    config = Column(JSON, default=dict)


# ── Pydantic Request / Response Schemas ───────────────────────────────────────

class ApplicationStatus(str, Enum):
    applied = "applied"
    interview = "interview"
    rejected = "rejected"
    offer = "offer"
    withdrawn = "withdrawn"


class PipelineStartRequest(BaseModel):
    search_terms: List[str]
    locations: List[str] = ["Remote"]
    min_match_score: float = 0.70
    max_jobs: int = 50

    @field_validator("min_match_score")
    @classmethod
    def validate_score(cls, v: float) -> float:
        if not 0.0 <= v <= 1.0:
            raise ValueError("min_match_score must be between 0 and 1")
        return v


class ApplicationUpdateRequest(BaseModel):
    status: ApplicationStatus
    notes: Optional[str] = None


class JobResponse(BaseModel):
    job_id: str
    title: str
    company: str
    location: str
    platform: str
    url: str
    match_score: Optional[float]
    remote: bool
    skills_required: List[str]

    class Config:
        from_attributes = True


class ApplicationResponse(BaseModel):
    id: str
    job_id: str
    company: str
    title: str
    platform: str
    applied_at: datetime
    status: str
    match_score: Optional[float]
    resume_version: Optional[str]
    ats_score: Optional[int]

    class Config:
        from_attributes = True


class AnalyticsSummaryResponse(BaseModel):
    total_applications: int
    status_breakdown: dict[str, int]
    interview_rate: float
    rejection_rate: float
    response_rate: float
    avg_response_days: Optional[float]
    avg_match_score: Optional[float]
    platform_performance: dict[str, Any]
    best_resume_versions: dict[str, Any]
    applications_timeline: dict[str, int]
