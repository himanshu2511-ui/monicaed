from datetime import datetime
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from .database import Base


class Exam(Base):
    __tablename__ = "exams"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(40), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False)
    short_name = Column(String(60), nullable=False)
    stream = Column(String(40), nullable=False, index=True)  # Engineering | Medical | Commerce
    metric_type = Column(String(20), nullable=False)  # RANK | SCORE | PERCENTILE
    max_score = Column(Float, nullable=True)
    counselling_authority = Column(String(120), nullable=False)
    supports_rank = Column(Boolean, default=True, nullable=False)
    supports_percentile = Column(Boolean, default=False, nullable=False)
    supports_score = Column(Boolean, default=True, nullable=False)
    min_class12_pct_general = Column(Float, default=50.0, nullable=False)
    min_class12_pct_reserved = Column(Float, default=45.0, nullable=False)
    description = Column(Text, default="", nullable=False)

    courses = relationship("Course", back_populates="exam", cascade="all, delete-orphan")


class College(Base):
    __tablename__ = "colleges"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(120), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    short_name = Column(String(80), nullable=False)
    stream = Column(String(40), nullable=False, index=True)
    institution_type = Column(String(30), nullable=False, index=True) # Government | Semi-Government
    institution_category = Column(String(60), nullable=False, index=True)
    city = Column(String(80), nullable=False)
    state = Column(String(80), nullable=False, index=True)
    nirf_rank = Column(Integer, nullable=True)
    established_year = Column(Integer, nullable=True)
    accreditation = Column(String(80), default="NAAC A+", nullable=False)
    annual_fee_inr = Column(Integer, nullable=False)
    median_package_lpa = Column(Float, nullable=True)
    website = Column(String(200), default="", nullable=False)
    highlights = Column(Text, default="", nullable=False)

    courses = relationship("Course", back_populates="college", cascade="all, delete-orphan")


class Course(Base):
    __tablename__ = "courses"
    __table_args__ = (
        UniqueConstraint("college_id", "exam_id", "branch_name", name="uq_college_exam_branch"),
    )

    id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.id", ondelete="CASCADE"), nullable=False)
    exam_id = Column(Integer, ForeignKey("exams.id", ondelete="CASCADE"), nullable=False)
    branch_name = Column(String(160), nullable=False)
    branch_group = Column(String(80), nullable=False, index=True)
    degree = Column(String(60), nullable=False)
    duration_years = Column(Float, default=4.0, nullable=False)
    intake = Column(Integer, default=60, nullable=False)
    counselling_body = Column(String(100), nullable=False)

    college = relationship("College", back_populates="courses")
    exam = relationship("Exam", back_populates="courses")
    cutoffs = relationship("HistoricalCutoff", back_populates="course", cascade="all, delete-orphan")


class HistoricalCutoff(Base):
    __tablename__ = "historical_cutoffs"
    __table_args__ = (
        Index("ix_cutoff_lookup", "course_id", "category", "quota", "year"),
        UniqueConstraint("course_id", "year", "category", "quota", name="uq_cutoff_point"),
    )

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    year = Column(Integer, nullable=False)
    category = Column(String(20), nullable=False)  # General | OBC-NCL | SC | ST | EWS
    quota = Column(String(20), nullable=False)  # AI | HS | OS
    round_name = Column(String(40), default="Final Round", nullable=False)
    opening_value = Column(Float, nullable=True)
    closing_value = Column(Float, nullable=False)
    metric_unit = Column(String(20), nullable=False)  # RANK | SCORE | PERCENTILE

    course = relationship("Course", back_populates="cutoffs")


class PredictionSession(Base):
    __tablename__ = "prediction_sessions"

    id = Column(String(36), primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    stream = Column(String(40), nullable=False)
    student_profile_json = Column(JSONB, nullable=False)
    preferences_json = Column(JSONB, nullable=False)
    results_json = Column(JSONB, nullable=False)
    total_results = Column(Integer, default=0, nullable=False)


class CounsellingEnquiry(Base):
    __tablename__ = "counselling_enquiries"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    prediction_session_id = Column(String(36), nullable=True, index=True)
    student_name = Column(String(120), nullable=False)
    phone = Column(String(30), nullable=False)
    email = Column(String(160), nullable=False)
    state = Column(String(80), nullable=False)
    stream = Column(String(40), nullable=False)
    target_exams = Column(String(200), default="", nullable=False)
    preferred_colleges_note = Column(Text, default="", nullable=False)
    status = Column(String(30), default="New", nullable=False)
    counsellor_notes = Column(Text, default="", nullable=False)
