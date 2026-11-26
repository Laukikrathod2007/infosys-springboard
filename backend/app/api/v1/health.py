"""
API v1: System Health & Diagnostic Endpoints
- /health: full status (public, no sensitive data)
- /health/live: process liveness for orchestrators
- /health/ready: readiness (databases reachable, model state)
"""

import json
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException
from sqlalchemy import text
import torch

from backend.app.core.config import settings
from backend.app.core.database import AuthSessionLocal, SessionLocal

router = APIRouter(tags=["System Health & Diagnostics"])


def _checkpoint_loaded() -> bool:
    return bool(settings.MODEL_WEIGHTS_PATH and settings.MODEL_WEIGHTS_PATH.is_file())


def _evaluation_summary() -> Optional[Dict[str, Any]]:
    """Returns the measured evaluation, if a report from scripts/evaluate_arcade.py exists."""
    path = settings.EVALUATION_REPORT_PATH
    if not path.is_file():
        return None
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
        return {
            "dataset": report.get("dataset"),
            "split": report.get("split"),
            "images_evaluated": report.get("images_evaluated"),
            "dice_mean": report["metrics"]["dice"]["mean"],
            "iou_mean": report["metrics"]["iou"]["mean"],
            "evaluated_at": report.get("evaluated_at"),
            "scope": report.get("caveat"),
        }
    except (OSError, ValueError, KeyError):
        return None


@router.get("/health/live")
def liveness():
    return {"status": "alive"}


@router.get("/health/ready")
def readiness():
    for name, factory in (("clinical_db", SessionLocal), ("auth_db", AuthSessionLocal)):
        try:
            with factory() as session:
                session.execute(text("SELECT 1"))
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"{name} unavailable") from exc
    return {"status": "ready", "trained_checkpoint_loaded": _checkpoint_loaded()}


@router.get("/health")
def get_system_health():
    """Returns platform operational status and hardware capabilities."""
    cuda_available = torch.cuda.is_available()
    device_name = torch.cuda.get_device_name(0) if cuda_available else "CPU (Standard)"
    loaded = _checkpoint_loaded()

    return {
        "status": "healthy",
        "service": "Artery Segmentation & Stenosis Detection Platform",
        "version": settings.VERSION,
        "gpu_acceleration": cuda_available,
        "compute_device": device_name,
        "active_models": [
            {
                "model_name": "Attention-UNet-v1.0",
                "task": "Artery Segmentation",
                "status": "LOADED" if loaded else "DEMO_UNTRAINED",
            },
            {"model_name": "Centerline-Graph-Profiler", "task": "Topological Extraction", "status": "ACTIVE"},
            {"model_name": "CAD-RADS-Stenosis-Engine", "task": "Severity Classification", "status": "ACTIVE"},
            {"model_name": "Grad-CAM++-Engine", "task": "Explainability", "status": "ACTIVE"}
        ],
        "environment": settings.ENVIRONMENT,
        "trained_checkpoint_loaded": loaded,
        "measured_segmentation_performance": _evaluation_summary(),
        "clinical_use_ready": False,
        "notice": "Investigational research software. Not validated or cleared for clinical use; clinician review is required."
    }
