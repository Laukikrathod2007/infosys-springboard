"""
Automated Test Suite: API Endpoint Functional Verification (Mentor Task 6)
Validates all core REST API endpoints:
- System Health & Telemetry
- Clinician Authentication & Token Issuance
- Case Ingestion & Retrieval
- AI Pipeline Execution
- Multi-Model Benchmarks
- Automated Clinical Report Exports (PDF, CSV, JSON)
"""

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from dicom_factory import make_test_dicom_bytes

client = TestClient(app)

@pytest.fixture(scope="module")
def auth_headers():
    """Authenticates demo clinician and yields valid Bearer token headers."""
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "dr.laukik@cardio.ai", "password": "Password123!"}
    )
    assert response.status_code == 200, f"Login failed: {response.text}"
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_system_health():
    """Verify hardware telemetry and active model statuses."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "active_models" in data
    assert any(m["model_name"] == "Attention-UNet-v1.0" for m in data["active_models"])

def test_auth_login_invalid():
    """Verify rejection of invalid credentials."""
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "dr.laukik@cardio.ai", "password": "WrongPassword!"}
    )
    assert response.status_code == 401

def test_auth_me(auth_headers):
    """Verify token validation and clinician session profile."""
    response = client.get("/api/v1/auth/me", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "dr.laukik@cardio.ai"
    assert data["role"] == "radiologist"

def test_list_cases(auth_headers):
    """Verify case listing endpoint."""
    response = client.get("/api/v1/cases", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_model_comparison_benchmark(auth_headers):
    """Verify multi-model comparison matrix retrieval (Mentor Task 4)."""
    response = client.get("/api/v1/analysis/comparison", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "dataset_summary" in data
    assert "models" in data
    assert len(data["models"]) >= 3
    # Measured values come from the evaluation report; untrained baselines must stay empty.
    assert data["dataset_summary"]["status"] == "measured"
    att = next(m for m in data["models"] if m["model_id"] == "attention_unet")
    assert att["evaluation_status"] == "measured" and 0 < att["dice_similarity_coefficient"] < 1
    assert all(m["dice_similarity_coefficient"] is None for m in data["models"] if m["model_id"] != "attention_unet")

def test_e2e_case_ingest_analysis_and_export(auth_headers):
    """Executes upload -> analysis -> report exports (PDF/CSV/JSON)."""
    # 1. Ingest Case
    test_file_content = make_test_dicom_bytes()
    files = {"file": ("test_slice.dcm", test_file_content, "application/octet-stream")}
    data = {
        "patient_id": "PT-TEST-API-9901",
        "age": 58,
        "gender": "Male",
        "imaging_modality": "CT",
        "anatomical_region": "Coronary Arteries (LAD)"
    }
    create_res = client.post("/api/v1/cases/upload", data=data, files=files, headers=auth_headers)
    assert create_res.status_code == 201
    case_uid = create_res.json()["case_uid"]

    # 2. Run Analysis
    run_res = client.post(f"/api/v1/analysis/run/{case_uid}", headers=auth_headers)
    assert run_res.status_code == 200
    analysis = run_res.json()
    assert "cad_rads_grade" in analysis
    assert "max_stenosis_percentage" in analysis

    # 2b. Reliability and per-lesion evidence are stored; crops are files, never base64 in the database.
    reliability = analysis["reliability_json"]
    assert reliability is not None and "uncertain_vessel_fraction" in reliability
    for finding in analysis["stenosis_findings_json"] or []:
        assert "crop_png_b64" not in finding
        assert finding["tier"] in ("primary", "additional")
    for kind in ("segmentation", "uncertainty", "gradcam"):
        overlay = client.get(f"/api/v1/analysis/overlay/{case_uid}/{kind}", headers=auth_headers)
        assert overlay.status_code == 200 and overlay.content.startswith(b"\x89PNG")
    if analysis["stenosis_findings_json"]:
        crop = client.get(f"/api/v1/analysis/overlay/{case_uid}/lesion-1", headers=auth_headers)
        assert crop.status_code == 200 and crop.content.startswith(b"\x89PNG")
    for bad in ("lesion-0", "lesion-21", "..%2Fsecret", "lesion-1.png"):
        assert client.get(f"/api/v1/analysis/overlay/{case_uid}/{bad}", headers=auth_headers).status_code == 404

    # 3. Export JSON Report
    json_res = client.get(f"/api/v1/reports/json/{case_uid}", headers=auth_headers)
    assert json_res.status_code == 200
    json_data = json_res.json()
    assert json_data["case_uid"] == case_uid
    assert "regulatory_disclaimer" in json_data

    # 4. Export CSV Report
    csv_res = client.get(f"/api/v1/reports/csv/{case_uid}", headers=auth_headers)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "lesion_id,centerline_index" in csv_res.text

    # 5. Export PDF Report (Mentor Task 3)
    pdf_res = client.get(f"/api/v1/reports/pdf/{case_uid}", headers=auth_headers)
    assert pdf_res.status_code == 200
    assert "application/pdf" in pdf_res.headers["content-type"]
    assert pdf_res.content.startswith(b"%PDF-"), "Generated content is not a valid PDF file"


def test_latest_analysis_returns_newest_run_on_rerun(auth_headers):
    """Back-to-back analysis runs within the same second must return the latest run."""
    files = {"file": ("rerun_slice.dcm", make_test_dicom_bytes(), "application/octet-stream")}
    create_res = client.post(
        "/api/v1/cases/upload",
        data={"patient_id": "PT-RERUN-001", "imaging_modality": "CT"},
        files=files,
        headers=auth_headers,
    )
    assert create_res.status_code == 201
    case_uid = create_res.json()["case_uid"]

    first = client.post(f"/api/v1/analysis/run/{case_uid}", headers=auth_headers)
    second = client.post(f"/api/v1/analysis/run/{case_uid}", headers=auth_headers)
    assert first.status_code == 200 and second.status_code == 200
    assert second.json()["id"] > first.json()["id"]

    latest = client.get(f"/api/v1/analysis/case/{case_uid}", headers=auth_headers)
    assert latest.status_code == 200
    assert latest.json()["id"] == second.json()["id"]
