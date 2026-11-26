"""Regression coverage for the public API security and upload boundaries."""

from pathlib import Path
import uuid

import pydicom
from fastapi.testclient import TestClient
from backend.app.api.v1.auth import seed_default_users
from backend.app.core.config import settings
from backend.app.main import app
from dicom_factory import make_test_dicom_bytes

client = TestClient(app)


def clinician_headers():
    # Tests run against an isolated test database with the documented demo account.
    seed_default_users()
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "dr.laukik@cardio.ai", "password": "Password123!"},
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_public_registration_cannot_grant_privileged_role():
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"untrusted-role-{uuid.uuid4().hex}@example.test",
            "full_name": "New Account",
            "password": "StrongPassword1!",
            "role": "admin",
        },
    )
    assert response.status_code == 201
    assert response.json()["role"] == "medical_researcher"


def test_google_login_rejects_client_supplied_identity():
    response = client.post(
        "/api/v1/auth/google",
        json={
            "google_id": "forged-id",
            "email": "victim@example.test",
            "full_name": "Forged User",
            "role": "admin",
        },
    )
    assert response.status_code == 501


def test_dicom_upload_removes_direct_identifiers():
    response = client.post(
        "/api/v1/cases/upload",
        headers=clinician_headers(),
        data={"patient_id": "ANON-CASE-1", "imaging_modality": "CT"},
        files={"file": ("scan.dcm", make_test_dicom_bytes(), "application/dicom")},
    )
    assert response.status_code == 201
    case_file = Path(settings.UPLOAD_DIR) / f"{response.json()['case_uid']}.dcm"
    stored = pydicom.dcmread(case_file)
    assert str(stored.PatientName) == "ANONYMIZED"
    assert str(stored.PatientID) == "ANON-CASE-1"
    assert "PatientBirthDate" not in stored
    assert "PatientAddress" not in stored
    assert "InstitutionName" not in stored
    assert stored.pixel_array.shape == (64, 64)


def test_upload_rejects_unsupported_file_type():
    response = client.post(
        "/api/v1/cases/upload",
        headers=clinician_headers(),
        data={"patient_id": "ANON-CASE-2"},
        files={"file": ("payload.exe", b"not a medical image", "application/octet-stream")},
    )
    assert response.status_code == 415


def test_upload_rejects_files_over_configured_limit(monkeypatch):
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_BYTES", 64)
    response = client.post(
        "/api/v1/cases/upload",
        headers=clinician_headers(),
        data={"patient_id": "ANON-CASE-3"},
        files={"file": ("scan.png", b"x" * 65, "image/png")},
    )
    assert response.status_code == 413


def test_live_comparison_rejects_undecodable_image_instead_of_substituting_demo_data():
    response = client.post(
        "/api/v1/cases/upload",
        headers=clinician_headers(),
        data={"patient_id": "ANON-BAD-IMAGE"},
        files={"file": ("invalid.png", b"not a png image", "image/png")},
    )
    assert response.status_code == 201
    case_uid = response.json()["case_uid"]

    comparison = client.post(
        f"/api/v1/analysis/compare-live/{case_uid}",
        headers=clinician_headers(),
    )
    assert comparison.status_code == 422
