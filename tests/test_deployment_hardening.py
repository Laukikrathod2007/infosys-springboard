"""Tests for access control, login throttling, auditing, health endpoints and response headers."""

import uuid

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import settings
from backend.app.core.database import AuthSessionLocal, SessionLocal
from backend.app.core.security import login_throttle
from backend.app.main import app
from backend.app.models.database_models import AuditLog, User
from backend.app.core.security import get_password_hash
from dicom_factory import make_test_dicom_bytes

client = TestClient(app)


def _login(email, password="Password123!"):
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _make_radiologist():
    email = f"rad-{uuid.uuid4().hex[:8]}@example.test"
    with AuthSessionLocal() as db:
        db.add(User(email=email, hashed_password=get_password_hash("StrongPassword1!"), full_name="Second Radiologist",
                    role="radiologist", auth_provider="local"))
        db.commit()
    return email


def _upload(headers):
    res = client.post(
        "/api/v1/cases/upload", headers=headers,
        data={"patient_id": "ANON-OWNERSHIP", "imaging_modality": "CT"},
        files={"file": ("scan.dcm", make_test_dicom_bytes(), "application/dicom")},
    )
    assert res.status_code == 201
    return res.json()["case_uid"]


def test_radiologist_cannot_read_another_radiologists_case():
    owner = _login("dr.laukik@cardio.ai")
    other = _login(_make_radiologist(), "StrongPassword1!")
    case_uid = _upload(owner)

    assert client.get(f"/api/v1/cases/{case_uid}", headers=other).status_code == 404
    assert client.post(f"/api/v1/analysis/run/{case_uid}", headers=other).status_code == 404
    assert client.get(f"/api/v1/reports/json/{case_uid}", headers=other).status_code == 404
    assert case_uid not in [c["case_uid"] for c in client.get("/api/v1/cases", headers=other).json()]
    assert client.get(f"/api/v1/cases/{case_uid}", headers=owner).status_code == 200


def test_researcher_can_read_cases_across_owners():
    owner = _login("dr.laukik@cardio.ai")
    case_uid = _upload(owner)
    researcher = _login("researcher@cardio.ai")
    assert client.get(f"/api/v1/cases/{case_uid}", headers=researcher).status_code == 200


def test_data_scientist_cannot_run_analysis():
    owner = _login("dr.laukik@cardio.ai")
    case_uid = _upload(owner)
    scientist = _login("ai.scientist@cardio.ai")
    assert client.post(f"/api/v1/analysis/run/{case_uid}", headers=scientist).status_code == 403


def test_overlay_endpoint_serves_real_png_after_analysis_and_is_access_controlled():
    owner = _login("dr.laukik@cardio.ai")
    case_uid = _upload(owner)
    assert client.get(f"/api/v1/analysis/overlay/{case_uid}/segmentation", headers=owner).status_code == 404
    assert client.post(f"/api/v1/analysis/run/{case_uid}", headers=owner).status_code == 200
    res = client.get(f"/api/v1/analysis/overlay/{case_uid}/gradcam", headers=owner)
    assert res.status_code == 200 and res.content[:8] == b"\x89PNG\r\n\x1a\n"
    assert client.get(f"/api/v1/analysis/overlay/{case_uid}/bogus", headers=owner).status_code == 404
    other = _login(_make_radiologist(), "StrongPassword1!")
    assert client.get(f"/api/v1/analysis/overlay/{case_uid}/gradcam", headers=other).status_code == 404


def test_login_is_locked_after_repeated_failures_and_recovers_after_reset():
    login_throttle.clear()
    email = "researcher@cardio.ai"
    for _ in range(settings.LOGIN_MAX_FAILURES):
        assert client.post("/api/v1/auth/login", json={"email": email, "password": "wrong-password"}).status_code == 401
    locked = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"})
    assert locked.status_code == 429 and "Retry-After" in locked.headers
    login_throttle.clear()
    assert client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"}).status_code == 200


def test_successful_login_resets_failure_counter():
    login_throttle.clear()
    email = "researcher@cardio.ai"
    for _ in range(settings.LOGIN_MAX_FAILURES - 1):
        client.post("/api/v1/auth/login", json={"email": email, "password": "wrong-password"})
    assert client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"}).status_code == 200
    for _ in range(settings.LOGIN_MAX_FAILURES - 1):
        assert client.post("/api/v1/auth/login", json={"email": email, "password": "wrong-password"}).status_code == 401
    login_throttle.clear()


def test_audit_events_are_persisted_to_the_database():
    owner = _login("dr.laukik@cardio.ai")
    case_uid = _upload(owner)
    with SessionLocal() as db:
        rows = db.query(AuditLog).filter(AuditLog.case_id == case_uid, AuditLog.action == "CASE_UPLOADED").all()
    assert len(rows) == 1


def test_overlong_password_is_rejected_not_truncated():
    login_throttle.clear()
    res = client.post("/api/v1/auth/login", json={"email": "researcher@cardio.ai", "password": "a" * 100})
    assert res.status_code == 401


def test_health_probes_and_security_headers():
    assert client.get("/api/v1/health/live").json() == {"status": "alive"}
    ready = client.get("/api/v1/health/ready")
    assert ready.status_code == 200 and ready.json()["status"] == "ready"
    res = client.get("/api/v1/health")
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert "Content-Security-Policy" in res.headers and res.headers["X-Request-ID"]
    assert res.json()["clinical_use_ready"] is False


def test_production_settings_require_explicit_secret_and_checkpoint(tmp_path):
    from backend.app.core.config import Settings
    with pytest.raises(ValueError):
        Settings(ENVIRONMENT="production", _env_file=None)
    weights = tmp_path / "w.pth"
    weights.write_bytes(b"x")
    with pytest.raises(ValueError):
        Settings(ENVIRONMENT="production", MODEL_WEIGHTS_PATH=weights, _env_file=None)  # secret not set explicitly
    prod = Settings(ENVIRONMENT="production", SECRET_KEY="s" * 40, MODEL_WEIGHTS_PATH=weights, _env_file=None)
    assert prod.public_registration_enabled is False and prod.api_docs_enabled is False


def test_registration_can_be_disabled(monkeypatch):
    monkeypatch.setattr(settings, "ALLOW_PUBLIC_REGISTRATION", False)
    res = client.post("/api/v1/auth/register", json={
        "email": f"x-{uuid.uuid4().hex[:6]}@example.test", "full_name": "X", "password": "StrongPassword1!"})
    assert res.status_code == 403
