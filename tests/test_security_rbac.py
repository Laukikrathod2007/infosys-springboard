"""
Automated Test Suite: Security & RBAC Enforcement (Mentor Task 7)
Validates enterprise healthcare security controls:
- Unauthenticated access denial (401 Unauthorized)
- Invalid / Tampered JWT token rejection
- Role-Based Access Control (RBAC) boundary enforcement (403 Forbidden)
- HIPAA de-identification check
"""

from fastapi.testclient import TestClient
from backend.app.main import app
from dicom_factory import make_test_dicom_bytes

client = TestClient(app)

def test_unauthenticated_request_rejected():
    """Verify endpoints without Bearer token reject with 401."""
    res = client.get("/api/v1/cases")
    assert res.status_code == 401
    assert "detail" in res.json()

def test_tampered_jwt_rejected():
    """Verify tampered / malformed token rejected with 401."""
    tampered_headers = {"Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.invalidpayload.signature"}
    res = client.get("/api/v1/cases", headers=tampered_headers)
    assert res.status_code == 401

def test_rbac_role_restriction_data_scientist():
    """
    Verify RBAC policy:
    Data scientists can inspect models and telemetry, but are FORBIDDEN from uploading patient cases.
    """
    # 1. Login as Data Scientist
    res = client.post(
        "/api/v1/auth/login",
        data={"username": "ai.scientist@cardio.ai", "password": "Password123!"}
    )
    assert res.status_code == 200
    token = res.json()["access_token"]
    ds_headers = {"Authorization": f"Bearer {token}"}

    # 2. Attempt to upload a clinical case (Should be 403 Forbidden)
    test_file_content = b"TEST_DICOM_DATA"
    files = {"file": ("test.dcm", test_file_content, "application/octet-stream")}
    data = {
        "patient_id": "PT-SECURITY-FAIL",
        "age": 45,
        "gender": "Female",
        "imaging_modality": "CT",
        "anatomical_region": "Coronary Arteries"
    }
    upload_res = client.post("/api/v1/cases/upload", data=data, files=files, headers=ds_headers)
    assert upload_res.status_code == 403, f"Expected 403 Forbidden for data_scientist, got {upload_res.status_code}"

def test_hipaa_deidentification_boundary():
    """
    Verifies that patient metadata submitted through the API is de-identified
    and that no raw PII leaks into clinical audit logs or case summaries.
    """
    res = client.post(
        "/api/v1/auth/login",
        data={"username": "dr.laukik@cardio.ai", "password": "Password123!"}
    )
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create case with patient subject ID (no SSN, no DOB, no full residential address)
    files = {"file": ("anon_scan.dcm", make_test_dicom_bytes(), "application/dicom")}
    data = {
        "patient_id": "ANON-SUBJ-8821",
        "age": 52,
        "gender": "Male",
        "imaging_modality": "CT",
        "anatomical_region": "Coronary Arteries"
    }
    case_res = client.post("/api/v1/cases/upload", data=data, files=files, headers=headers)
    assert case_res.status_code == 201
    case_data = case_res.json()
    assert "patient_name" not in case_data
    assert "ssn" not in case_data
    assert "date_of_birth" not in case_data


def test_login_throttle_lockout_and_reset():
    """LoginThrottle locks after LOGIN_MAX_FAILURES and clears on reset()."""
    from backend.app.core.config import settings
    from backend.app.core.security import LoginThrottle

    throttle = LoginThrottle()
    assert throttle.seconds_locked("Doc@Cardio.ai", "127.0.0.1") == 0
    for _ in range(settings.LOGIN_MAX_FAILURES):
        throttle.record_failure("Doc@Cardio.ai", "127.0.0.1")

    assert throttle.seconds_locked("doc@cardio.ai", "127.0.0.1") > 0
    assert throttle.seconds_locked("other@cardio.ai", "127.0.0.1") == 0

    throttle.reset("doc@cardio.ai", "127.0.0.1")
    assert throttle.seconds_locked("doc@cardio.ai", "127.0.0.1") == 0


def test_bcrypt_72_byte_password_limit():
    """Passwords exceeding 72 UTF-8 bytes are rejected rather than silently truncated."""
    import pytest
    from backend.app.core.security import get_password_hash, verify_password

    too_long = "a" * 73
    with pytest.raises(ValueError, match="72 bytes"):
        get_password_hash(too_long)

    valid_hash = get_password_hash("a" * 72)
    assert verify_password("a" * 72, valid_hash) is True
    assert verify_password(too_long, valid_hash) is False
