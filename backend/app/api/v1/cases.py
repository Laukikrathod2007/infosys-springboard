"""
API v1: Patient & Case Management Endpoints
Handles case creation, DICOM image upload, and case retrieval.
"""

import io
import os
import uuid
import numpy as np
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.models.database_models import Case, User
from backend.app.schemas.schemas import CaseResponse
from backend.app.api.deps import CROSS_CASE_READ_ROLES, get_accessible_case, get_current_user, require_roles
from backend.app.core.logger import log_clinical_audit, logger
from ai_engine.preprocessing.dicom_loader import DicomLoader

router = APIRouter(prefix="/cases", tags=["Case Management"])

@router.post("/upload", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
async def upload_case_image(
    patient_id: str = Form(..., description="Anonymized Patient ID"),
    age: int = Form(None),
    gender: str = Form(None),
    imaging_modality: str = Form("CT"),
    anatomical_region: str = Form("Coronary Arteries"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["radiologist", "admin"]))
):
    """
    Uploads a medical image (DICOM / NIfTI / NumPy / PNG) and initializes a patient case.
    """
    # ── Extension / MIME allowlist validation ──────────────────────────────
    original_name = (file.filename or "").strip().lower()
    if original_name.endswith(".nii.gz"):
        extension = ".nii.gz"
    else:
        extension = os.path.splitext(original_name)[1]  # e.g. ".dcm", ".exe", ""

    allowed_extensions = {".dcm", ".nii", ".nii.gz", ".npy", ".png"}
    if not extension or extension not in allowed_extensions:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '{extension or '(none)'}'. "
                   "Upload DICOM (.dcm), NIfTI (.nii/.nii.gz), NumPy (.npy), or PNG (.png) files."
        )

    # ── Enforce the size limit while reading to bound memory use ────────────
    max_bytes: int = settings.MAX_UPLOAD_SIZE_BYTES  # evaluated at call-time
    chunks = []
    total_bytes = 0
    while True:
        chunk = await file.read(min(1024 * 1024, max_bytes + 1 - total_bytes))
        if not chunk:
            break
        chunks.append(chunk)
        total_bytes += len(chunk)
        if total_bytes > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File size exceeds the configured {max_bytes:,} B upload limit."
            )
    contents = b"".join(chunks)

    # ── DICOM de-identification (HIPAA §164.312) & non-DICOM content check ──
    if extension == ".dcm":
        try:
            contents = DicomLoader.deidentify_dicom_bytes(contents, patient_id)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except Exception as exc:
            logger.error(f"DICOM de-identification error: {exc}")
            raise HTTPException(status_code=422, detail="DICOM de-identification failed — file may be malformed.") from exc
    elif extension == ".npy":
        try:
            arr = np.load(io.BytesIO(contents), allow_pickle=False)
        except Exception as exc:
            raise HTTPException(status_code=422, detail="Uploaded NumPy file is invalid or uses disallowed pickle data.") from exc
        if arr.ndim not in (2, 3) or arr.size == 0:
            raise HTTPException(status_code=422, detail="Uploaded NumPy array must be a non-empty 2D or 3D image.")

    case_uid = f"CASE-{uuid.uuid4().hex[:8].upper()}"
    saved_filename = f"{case_uid}{extension}"
    target_path = settings.UPLOAD_DIR / saved_filename

    # ── Persist to protected storage ───────────────────────────────────────
    try:
        with open(target_path, "wb") as f:
            f.write(contents)
    except Exception as e:
        logger.error(f"Failed to write uploaded image: {e}")
        raise HTTPException(status_code=500, detail="Failed to save medical image file.")

    new_case = Case(
        case_uid=case_uid,
        patient_id=patient_id,
        age=age,
        gender=gender,
        imaging_modality=imaging_modality,
        anatomical_region=anatomical_region,
        file_path=str(target_path),
        analysis_status="PENDING",
        created_by_id=current_user.id,
        created_by_email=current_user.email,
    )
    db.add(new_case)
    db.commit()
    db.refresh(new_case)

    log_clinical_audit(
        user_id=str(current_user.id),
        role=current_user.role,
        action="CASE_UPLOADED",
        case_id=case_uid,
        details=f"Modality: {imaging_modality}, File: {saved_filename}"
    )

    return new_case

@router.get("", response_model=List[CaseResponse])
def list_cases(skip: int = 0, limit: int = 50, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Retrieves list of uploaded imaging cases."""
    limit = max(1, min(limit, 200))
    skip = max(0, skip)
    query = db.query(Case)
    if current_user.role not in CROSS_CASE_READ_ROLES:
        query = query.filter(Case.created_by_id == current_user.id)
    return query.order_by(Case.created_at.desc()).offset(skip).limit(limit).all()

@router.get("/{case_uid}", response_model=CaseResponse)
def get_case(case_uid: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Retrieves details of a specific imaging case by case UID."""
    return get_accessible_case(case_uid, db, current_user)
