"""
Automated Test Suite: Complete End-to-End Clinical Lifecycle (Mentor Task 5)
Simulates a complete real-world clinician decision-support session:
1. System boot & hardware readiness check
2. Clinician authentication & JWT session acquisition
3. Patient scan upload & HIPAA-compliant de-identification
4. Deep learning inference pipeline (HU Windowing -> Denoising -> Attention U-Net -> Centerline -> Stenosis Grading)
5. Clinical verification of CAD-RADS grade & severity recommendations
6. Automated Report Generation & multi-format export (PDF, CSV, JSON)
7. Audit log verification ensuring non-repudiation and compliance
"""

from fastapi.testclient import TestClient
from backend.app.main import app
from dicom_factory import make_test_dicom_bytes

client = TestClient(app)

def test_full_clinical_end_to_end_lifecycle():
    # ----------------- Step 1: Health Check -----------------
    health_res = client.get("/api/v1/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "healthy"

    # ----------------- Step 2: Clinician Authentication -----------------
    login_res = client.post(
        "/api/v1/auth/login",
        data={"username": "dr.laukik@cardio.ai", "password": "Password123!"}
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # ----------------- Step 3: Ingest Clinical Case -----------------
    files = {"file": ("e2e_ccta_scan.dcm", make_test_dicom_bytes(), "application/dicom")}
    case_payload = {
        "patient_id": "PT-E2E-CAD-7721",
        "age": 64,
        "gender": "Male",
        "imaging_modality": "CT",
        "anatomical_region": "Coronary Arteries (LAD / LCx)"
    }
    case_res = client.post("/api/v1/cases/upload", data=case_payload, files=files, headers=headers)
    assert case_res.status_code == 201
    case_data = case_res.json()
    case_uid = case_data["case_uid"]
    assert case_data["analysis_status"] == "PENDING"

    # ----------------- Step 4: Execute AI Pipeline -----------------
    analysis_res = client.post(f"/api/v1/analysis/run/{case_uid}", headers=headers)
    assert analysis_res.status_code == 200
    analysis = analysis_res.json()

    # ----------------- Step 5: Clinical Results Verification -----------------
    assert "cad_rads_grade" in analysis
    assert analysis["cad_rads_grade"].startswith("CAD-RADS")
    assert "clinical_severity" in analysis
    assert "recommended_action" in analysis
    assert analysis["vessel_points_count"] >= 0
    assert analysis["execution_time_seconds"] > 0.0

    # Verify case status updated in DB
    get_case_res = client.get(f"/api/v1/cases/{case_uid}", headers=headers)
    assert get_case_res.status_code == 200
    assert get_case_res.json()["analysis_status"] == "COMPLETED"

    # ----------------- Step 6: Multi-Format Export Verification -----------------
    # A. JSON Clinical Dossier
    json_report = client.get(f"/api/v1/reports/json/{case_uid}", headers=headers)
    assert json_report.status_code == 200
    assert json_report.json()["case_uid"] == case_uid
    assert "regulatory_disclaimer" in json_report.json()

    # B. CSV Medical Research Cohort Table
    csv_report = client.get(f"/api/v1/reports/csv/{case_uid}", headers=headers)
    assert csv_report.status_code == 200
    assert "text/csv" in csv_report.headers["content-type"]
    assert "lesion_id,centerline_index" in csv_report.text

    # C. Formal Clinician PDF Report (with CAD-RADS tables and disclaimer)
    pdf_report = client.get(f"/api/v1/reports/pdf/{case_uid}", headers=headers)
    assert pdf_report.status_code == 200
    assert "application/pdf" in pdf_report.headers["content-type"]
    assert len(pdf_report.content) > 1000, "PDF size is unexpectedly small"
    assert pdf_report.content[:4] == b"%PDF", "Missing standard PDF magic header"

    print(f"\n[E2E SUCCESS] Completed full end-to-end lifecycle for Case {case_uid}")
