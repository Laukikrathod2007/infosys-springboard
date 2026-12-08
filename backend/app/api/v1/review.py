"""
API v1: Case history, audit trail and reviewer verdicts on lesion candidates.

Verdicts are append-only: a new verdict adds a row and the latest one per lesion is the current state.
They never change the model output, stored measurements or exported reports.
"""

from typing import Any, Dict, List, Optional, cast

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.api.deps import get_accessible_case, get_current_user, require_roles
from backend.app.core.database import get_db
from backend.app.core.logger import log_clinical_audit
from backend.app.models.database_models import Analysis, AuditLog, LesionReview, User

router = APIRouter(prefix="/review", tags=["Review & History"])

VERDICTS = {"confirmed", "rejected", "unsure"}
REVIEW_ROLES = ["radiologist", "admin"]


class VerdictIn(BaseModel):
    lesion_id: str = Field(min_length=1, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")
    verdict: str
    note: Optional[str] = Field(default=None, max_length=1000)


def _latest_analysis(case_id: int, db: Session) -> Analysis:
    analysis = db.query(Analysis).filter(Analysis.case_id == case_id).order_by(Analysis.created_at.desc(), Analysis.id.desc()).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="No analysis found for this case. Run analysis first.")
    return analysis


def _row(r: LesionReview) -> dict:
    return {"id": r.id, "analysis_id": r.analysis_id, "lesion_id": r.lesion_id, "verdict": r.verdict, "note": r.note,
            "reviewer": r.reviewer_email, "reviewer_role": r.reviewer_role, "created_at": r.created_at}


@router.get("/{case_uid}/history")
def case_history(case_uid: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Every analysis run of the case (newest first) and the case's audit trail."""
    case = get_accessible_case(case_uid, db, current_user)
    runs = db.query(Analysis).filter(Analysis.case_id == case.id).order_by(Analysis.created_at.desc(), Analysis.id.desc()).all()
    events = (db.query(AuditLog).filter(AuditLog.case_id == case_uid)
              .order_by(AuditLog.timestamp.desc(), AuditLog.id.desc()).limit(100).all())
    return {
        "case_uid": case_uid,
        "created_at": case.created_at,
        "created_by": case.created_by_email,
        "runs": [{
            "id": a.id, "created_at": a.created_at, "model_version": a.model_version,
            "max_stenosis_percentage": a.max_stenosis_percentage,
            "candidates": len([f for f in cast(List[Dict[str, Any]], a.stenosis_findings_json or []) if f.get("tier", "primary") == "primary"]),
            "uncertain_vessel_fraction": cast(Dict[str, Any], a.reliability_json or {}).get("uncertain_vessel_fraction"),
            "execution_time_seconds": a.execution_time_seconds,
        } for a in runs],
        # Audit details can contain free text; only structured fields are returned.
        "events": [{"timestamp": e.timestamp, "action": e.action, "role": e.user_role} for e in events],
    }


@router.get("/{case_uid}/verdicts")
def list_verdicts(case_uid: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Verdict history for the latest analysis, plus the current verdict per lesion."""
    case = get_accessible_case(case_uid, db, current_user)
    analysis = _latest_analysis(cast(int, case.id), db)
    rows = (db.query(LesionReview).filter(LesionReview.analysis_id == analysis.id)
            .order_by(LesionReview.created_at.desc(), LesionReview.id.desc()).all())
    current: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        current.setdefault(cast(str, r.lesion_id), _row(r))
    return {"analysis_id": analysis.id, "can_review": current_user.role in REVIEW_ROLES,
            "current": current, "history": [_row(r) for r in rows]}


@router.post("/{case_uid}/verdicts", status_code=201)
def add_verdict(case_uid: str, body: VerdictIn, db: Session = Depends(get_db),
                current_user: User = Depends(require_roles(REVIEW_ROLES))):
    """Records a verdict on one candidate of the latest analysis. Previous verdicts are kept."""
    if body.verdict not in VERDICTS:
        raise HTTPException(status_code=422, detail="Verdict must be confirmed, rejected or unsure.")
    case = get_accessible_case(case_uid, db, current_user)
    analysis = _latest_analysis(cast(int, case.id), db)
    known = {f.get("lesion_id") for f in cast(List[Dict[str, Any]], analysis.stenosis_findings_json or [])}
    if body.lesion_id not in known:
        raise HTTPException(status_code=404, detail="Unknown lesion for this analysis.")
    review = LesionReview(analysis_id=analysis.id, lesion_id=body.lesion_id, verdict=body.verdict,
                          note=(body.note or "").strip() or None, reviewer_id=current_user.id,
                          reviewer_email=current_user.email, reviewer_role=current_user.role)
    db.add(review)
    db.commit()
    db.refresh(review)
    log_clinical_audit(user_id=str(current_user.id), role=cast(str, current_user.role), action="LESION_VERDICT_RECORDED",
                       case_id=case_uid, details=f"{body.lesion_id}: {body.verdict}")
    return _row(review)
