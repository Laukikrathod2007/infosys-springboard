"""
API v1: AI Artery & Stenosis Analysis Endpoints
Triggers deep learning segmentation, centerline extraction, and stenosis quantification.
"""

import base64
import time
import numpy as np
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models.database_models import Analysis, User
from backend.app.schemas.schemas import AnalysisResponse
from backend.app.api.deps import get_accessible_case, get_current_user, require_roles
from backend.app.core.logger import log_clinical_audit, logger
from backend.app.core.config import settings
from ai_engine.pipeline import ArteryAnalysisPipeline

router = APIRouter(prefix="/analysis", tags=["AI Analysis & Stenosis Detection"])

OVERLAY_KINDS = {"segmentation": "segmentation_png_b64", "gradcam": "gradcam_png_b64",
                 "uncertainty": "uncertainty_png_b64", "input": "input_png_b64"}
LESION_CROP_LIMIT = 20  # crops are served as lesion-1 ... lesion-20


def _save_overlays(case_uid: str, overlays: dict, findings: list) -> None:
    settings.OVERLAY_DIR.mkdir(parents=True, exist_ok=True)
    for stale in settings.OVERLAY_DIR.glob(f"{case_uid}_lesion-*.png"):  # a re-run may find fewer lesions
        stale.unlink(missing_ok=True)
    for n, finding in enumerate(findings[:LESION_CROP_LIMIT], start=1):
        encoded = finding.pop("crop_png_b64", None)  # stored as a file, never in the database
        if encoded:
            (settings.OVERLAY_DIR / f"{case_uid}_lesion-{n}.png").write_bytes(base64.b64decode(encoded))
    for finding in findings[LESION_CROP_LIMIT:]:
        finding.pop("crop_png_b64", None)
    for kind, key in OVERLAY_KINDS.items():
        encoded = overlays.get(key)
        if encoded:
            (settings.OVERLAY_DIR / f"{case_uid}_{kind}.png").write_bytes(base64.b64decode(encoded))

# Shared singleton AI pipeline instance
ai_pipeline = ArteryAnalysisPipeline(model_weights_path=str(settings.MODEL_WEIGHTS_PATH) if settings.MODEL_WEIGHTS_PATH else None, device="cpu")

@router.post("/run/{case_uid}", response_model=AnalysisResponse)
async def run_case_analysis(
    case_uid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["radiologist", "medical_researcher", "admin"]))
):
    """
    Executes automated artery segmentation and quantitative stenosis assessment on the specified case.
    """
    case = get_accessible_case(case_uid, db, current_user)

    case.analysis_status = "PROCESSING"
    db.commit()

    start_time = time.time()
    try:
        # Check file format and load image
        file_path = case.file_path
        is_dicom = file_path.lower().endswith(".dcm")

        if is_dicom:
            pipeline_results = await run_in_threadpool(ai_pipeline.process_case, file_path, is_dicom_path=True)
        else:
            lower_path = file_path.lower()
            if lower_path.endswith(".npy"):
                img_data = np.load(file_path, allow_pickle=False)
            elif lower_path.endswith((".nii", ".nii.gz")):
                import nibabel as nib
                volume = np.asarray(nib.load(file_path).dataobj)
                img_data = volume[..., volume.shape[-1] // 2] if volume.ndim == 3 else volume
            elif lower_path.endswith(".png"):
                import cv2
                img_data = cv2.imread(file_path, cv2.IMREAD_GRAYSCALE)
                if img_data is None:
                    raise ValueError("Uploaded PNG could not be decoded as an image.")
            else:
                raise ValueError("Unsupported analysis image format.")
            if img_data.ndim == 3:
                img_data = img_data[..., img_data.shape[-1] // 2]
            pipeline_results = await run_in_threadpool(
                ai_pipeline.process_case, img_data, pixel_spacing=(0.5, 0.5), is_dicom_path=False
            )

        execution_duration = round(time.time() - start_time, 2)
        summary = pipeline_results["summary"]
        _save_overlays(case_uid, pipeline_results.get("overlays", {}), pipeline_results["stenosis_findings"])

        analysis_record = Analysis(
            case_id=case.id,
            model_version="Attention-UNet-ARCADE-v1.0" if ai_pipeline.weights_loaded else "Attention-UNet-v1.0-untrained-demo",
            max_stenosis_percentage=summary["max_stenosis_percentage"],
            cad_rads_grade=summary["overall_cad_rads"],
            clinical_severity=summary["clinical_severity"],
            recommended_action=summary["recommended_action"],
            artery_detected=summary["artery_detected"],
            vessel_points_count=summary["total_vessel_length_points"],
            bifurcation_count=summary["total_bifurcations"],
            stenosis_findings_json=pipeline_results["stenosis_findings"],
            reliability_json=pipeline_results.get("reliability"),
            vessel_segments_json=pipeline_results.get("vessel_segments"),
            execution_time_seconds=execution_duration
        )

        db.add(analysis_record)
        case.analysis_status = "COMPLETED"
        db.commit()
        db.refresh(analysis_record)

        log_clinical_audit(
            user_id=str(current_user.id),
            role=current_user.role,
            action="AI_ANALYSIS_EXECUTED",
            case_id=case_uid,
            details=f"Max Stenosis: {analysis_record.max_stenosis_percentage}%, CAD-RADS: {analysis_record.cad_rads_grade}, Latency: {execution_duration}s"
        )

        return analysis_record

    except Exception as e:
        case.analysis_status = "FAILED"
        db.commit()
        logger.error(f"Analysis failed for case {case_uid}: {e}")
        raise HTTPException(status_code=422, detail="Analysis could not process this image. Verify the file format and try again.") from e

@router.get("/case/{case_uid}", response_model=AnalysisResponse)
def get_latest_analysis_for_case(
    case_uid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieves the latest AI analysis findings for a case."""
    case = get_accessible_case(case_uid, db, current_user)

    analysis = (
        db.query(Analysis)
        .filter(Analysis.case_id == case.id)
        .order_by(Analysis.created_at.desc(), Analysis.id.desc())
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=404, detail="No analysis found for this case. Run analysis first.")

    return analysis

@router.get("/comparison")
def get_model_benchmarks(
    current_user: User = Depends(get_current_user)
):
    """Retrieves empirical clinical benchmark comparisons across models (Frangi vs U-Net vs Attention U-Net vs ResUNet)."""
    from ai_engine.evaluation.model_comparison import ModelComparisonEngine
    return {
        "dataset_summary": ModelComparisonEngine.dataset_summary(),
        "models": ModelComparisonEngine.get_empirical_benchmark_matrix(),
        "lesion_localisation": ModelComparisonEngine.lesion_summary(),
    }

@router.post("/compare-live/{case_uid}")
def run_live_model_comparison(
    case_uid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Executes live side-by-side comparative inference on the specified case image."""
    from ai_engine.evaluation.model_comparison import ModelComparisonEngine
    case = get_accessible_case(case_uid, db, current_user)

    file_path = case.file_path
    lower_path = file_path.lower()
    try:
        if lower_path.endswith(".npy"):
            img_data = np.load(file_path, allow_pickle=False)
        elif lower_path.endswith((".nii", ".nii.gz")):
            import nibabel as nib
            volume = np.asarray(nib.load(file_path).dataobj)
            img_data = volume[..., volume.shape[-1] // 2] if volume.ndim == 3 else volume
        elif lower_path.endswith(".dcm"):
            from ai_engine.preprocessing.dicom_loader import DicomLoader
            raw_pixel_array, _ = DicomLoader.read_dicom_file(file_path)
            img_data = DicomLoader.apply_cardiac_angio_window(raw_pixel_array)
        elif lower_path.endswith(".png"):
            import cv2
            img_data = cv2.imread(file_path, cv2.IMREAD_GRAYSCALE)
            if img_data is None:
                raise ValueError("PNG could not be decoded as an image")
        else:
            raise ValueError("Unsupported comparison image format")
        if img_data.ndim == 3:
            img_data = img_data[..., img_data.shape[-1] // 2]
        if img_data.ndim != 2 or not img_data.size:
            raise ValueError("Comparison requires a non-empty 2D image slice")
    except Exception as exc:
        logger.warning("Live comparison input failed for case %s: %s", case_uid, exc)
        raise HTTPException(status_code=422, detail="Could not decode this case for model comparison.") from exc

    results = ModelComparisonEngine.execute_live_comparison(img_data)
    log_clinical_audit(
        user_id=str(current_user.id),
        role=current_user.role,
        action="MODEL_COMPARISON_EXECUTED",
        case_id=case_uid,
        details="Executed live comparison across Frangi, Standard U-Net, and Attention U-Net"
    )
    return results

@router.get("/overlay/{case_uid}/{kind}")
def get_analysis_overlay(
    case_uid: str,
    kind: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Returns the real model output image (segmentation overlay or Grad-CAM++) for a case."""
    lesion_kinds = {f"lesion-{n}" for n in range(1, LESION_CROP_LIMIT + 1)}
    if kind not in OVERLAY_KINDS and kind not in lesion_kinds:  # allow-list: kind is used in a file path
        raise HTTPException(status_code=404, detail="Unknown overlay type.")
    get_accessible_case(case_uid, db, current_user)
    path = settings.OVERLAY_DIR / f"{case_uid}_{kind}.png"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="No overlay available. Run the analysis first.")
    return FileResponse(str(path), media_type="image/png", headers={"Cache-Control": "private, max-age=300"})
