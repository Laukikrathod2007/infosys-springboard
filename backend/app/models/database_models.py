"""
SQLAlchemy ORM Models:
- User (in dedicated auth_users.db via AuthBase): Local credentials + Google OAuth Sign-In.
- Case, Analysis, and AuditLog (in artery_platform.db via Base): Clinical records & AI results.
"""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from backend.app.core.database import Base, AuthBase

class UserRole:
    CLINICIAN = "radiologist"
    RESEARCHER = "medical_researcher"
    DATA_SCIENTIST = "data_scientist"
    ADMIN = "admin"

# ================= AUTH DATABASE (auth_users.db) =================
class User(AuthBase):
    """Clinician & User model residing in dedicated auth_users.db."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=True) # Nullable for Google OAuth users
    full_name = Column(String(255), nullable=False)
    role = Column(String(100), default=UserRole.CLINICIAN, nullable=False)
    auth_provider = Column(String(50), default="local") # "local" or "google"
    google_id = Column(String(100), unique=True, index=True, nullable=True)
    avatar_url = Column(String(500), nullable=True)
    medical_license = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

# ================= CLINICAL PLATFORM DATABASE (artery_platform.db) =================
class Case(Base):
    """Medical imaging study case records."""
    __tablename__ = "cases"

    id = Column(Integer, primary_key=True, index=True)
    case_uid = Column(String(100), unique=True, index=True, nullable=False)
    patient_id = Column(String(100), index=True, nullable=False) # Anonymized / de-identified
    age = Column(Integer, nullable=True)
    gender = Column(String(20), nullable=True)
    imaging_modality = Column(String(50), default="CT", nullable=False) # CTA, XCA, MRA
    anatomical_region = Column(String(100), default="Coronary Arteries")
    file_path = Column(String(500), nullable=False)
    analysis_status = Column(String(50), default="PENDING") # PENDING, PROCESSING, COMPLETED, FAILED
    created_by_id = Column(Integer, nullable=True)
    created_by_email = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    analyses = relationship("Analysis", back_populates="case", cascade="all, delete-orphan")

class Analysis(Base):
    """Quantitative AI stenosis assessment findings."""
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    model_version = Column(String(100), default="Attention-UNet-v1.0")
    max_stenosis_percentage = Column(Float, default=0.0)
    cad_rads_grade = Column(String(50), default="CAD-RADS 0")
    clinical_severity = Column(String(50), default="Normal")
    recommended_action = Column(Text, nullable=True)
    artery_detected = Column(Boolean, default=False)
    vessel_points_count = Column(Integer, default=0)
    bifurcation_count = Column(Integer, default=0)
    stenosis_findings_json = Column(JSON, nullable=True)
    reliability_json = Column(JSON, nullable=True)
    vessel_segments_json = Column(JSON, nullable=True)
    execution_time_seconds = Column(Float, default=0.0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    case = relationship("Case", back_populates="analyses")

class LesionReview(Base):
    """A reviewer's verdict on one lesion candidate of one analysis. New verdicts add rows; old ones are kept."""
    __tablename__ = "lesion_reviews"

    id = Column(Integer, primary_key=True, index=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id"), nullable=False, index=True)
    lesion_id = Column(String(50), nullable=False)
    verdict = Column(String(20), nullable=False)  # confirmed, rejected, unsure
    note = Column(Text, nullable=True)
    reviewer_id = Column(Integer, nullable=False)
    reviewer_email = Column(String(255), nullable=True)
    reviewer_role = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class AuditLog(Base):
    """HIPAA audit logging for clinician actions."""
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    user_id = Column(String(100), nullable=False)
    user_role = Column(String(100), nullable=False)
    action = Column(String(100), nullable=False) # CASE_UPLOAD, INFERENCE_TRIGGER, REPORT_EXPORT
    case_id = Column(String(100), nullable=True)
    details = Column(Text, nullable=True)
