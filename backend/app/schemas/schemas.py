"""
Pydantic Validation Schemas
Defines request and response data contracts for API v1.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

# User & Auth Schemas
class UserBase(BaseModel):
    email: str = Field(..., description="User medical email")
    full_name: str
    role: str = "radiologist"

class UserCreate(UserBase):
    password: str = Field(..., min_length=12)
    medical_license: Optional[str] = None

class UserLogin(BaseModel):
    email: Optional[str] = None
    username: Optional[str] = None
    password: str

class GoogleAuthRequest(BaseModel):
    google_id: str = Field(..., description="Google Subject UID")
    email: str = Field(..., description="Google Account Email")
    full_name: str = Field(..., description="Google User Full Name")
    avatar_url: Optional[str] = None
    role: Optional[str] = "radiologist"

class UserResponse(UserBase):
    id: int
    auth_provider: str = "local"
    avatar_url: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    full_name: str
    user: Optional[Dict[str, Any]] = None

# Case Schemas
class CaseCreate(BaseModel):
    patient_id: str = Field(..., description="Anonymized Patient ID")
    age: Optional[int] = None
    gender: Optional[str] = None
    imaging_modality: str = "CT"
    anatomical_region: str = "Coronary Arteries"

class CaseResponse(CaseCreate):
    id: int
    case_uid: str
    analysis_status: str
    created_by_id: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Analysis Schemas
class AnalysisResponse(BaseModel):
    id: int
    case_id: int
    model_version: str
    max_stenosis_percentage: float
    cad_rads_grade: str
    clinical_severity: str
    recommended_action: Optional[str]
    artery_detected: bool
    vessel_points_count: int
    bifurcation_count: int
    stenosis_findings_json: Optional[List[Dict[str, Any]]] = None
    reliability_json: Optional[Dict[str, Any]] = None
    vessel_segments_json: Optional[List[Dict[str, Any]]] = None
    execution_time_seconds: float
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Clinical Report Schema
class ClinicalReportResponse(BaseModel):
    case_uid: str
    patient_id: str
    modality: str
    generated_at: str
    cad_rads_consensus: str
    max_stenosis_percentage: float
    vessel_health_status: str
    recommendations: str
    download_urls: Dict[str, str]
