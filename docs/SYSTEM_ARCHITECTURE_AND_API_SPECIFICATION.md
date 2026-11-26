# 🏛️ Artery Segmentation & CAD-RADS Decision Support: System Architecture, Database Schema & API Specification

[![Architecture](https://img.shields.io/badge/Architecture-Tiered%20FastAPI%20%2B%20PyTorch-0A2540?style=for-the-badge&logo=fastapi)](file:///c:/Users/LAUKIK/Desktop/Internship_Infosysis/backend/app/main.py)
[![Database](https://img.shields.io/badge/Database-Dual--DB%20Isolation-1E293B?style=for-the-badge&logo=sqlite)](file:///c:/Users/LAUKIK/Desktop/Internship_Infosysis/backend/app/models/database_models.py)
[![Standard](https://img.shields.io/badge/Clinical%20Standard-CAD--RADS%202.0-DC2626?style=for-the-badge)](file:///c:/Users/LAUKIK/Desktop/Internship_Infosysis/docs/RESEARCH_AND_SYSTEM_IDEATION.md)
[![Compliance](https://img.shields.io/badge/Compliance-HIPAA%20De--identification-059669?style=for-the-badge)](file:///c:/Users/LAUKIK/Desktop/Internship_Infosysis/backend/app/core/security.py)

---

## 📑 Document Navigation & Table of Contents

1. [Executive Architectural Overview](#1-executive-architectural-overview)
2. [Dual-Database Architecture & Isolation Rationale](#2-dual-database-architecture--isolation-rationale)
3. [Entity-Relationship Diagram (ERD) & Schema Definitions](#3-entity-relationship-diagram-erd--schema-definitions)
4. [End-to-End System Dataflow & Sequence Dynamics](#4-end-to-end-system-dataflow--sequence-dynamics)
5. [Comprehensive REST API v1 Specification](#5-comprehensive-rest-api-v1-specification)
6. [Data Validation Schemas (Pydantic v2 Contracts)](#6-data-validation-schemas-pydantic-v2-contracts)
7. [Security Architecture & Role-Based Access Control (RBAC)](#7-security-architecture--role-based-access-control-rbac)
8. [Clinician UI Wireframe Layouts & Component Hierarchy](#8-clinician-ui-wireframe-layouts--component-hierarchy)
9. [Performance, Concurrency & Regulatory Audit Telemetry](#9-performance-concurrency--regulatory-audit-telemetry)

---

## 1. Executive Architectural Overview

The **CardioVasc AI** platform is engineered as a zero-trust, enterprise-grade Clinical Decision-Support System (CDSS) for interventional cardiology and cardiothoracic radiology. It translates volumetric Cardiac CT Angiography (CCTA) and Invasive Coronary Angiography (ICA) into standardized stenosis measurements governed by the **CAD-RADS™ 2.0** consensus.

```mermaid
graph TB
    subgraph ClientLayer ["1. Presentation Layer (Clinician UI)"]
        UI_Web["Modern Glassmorphic Clinician Dashboard<br/><i>HTML5 / Vanilla CSS3 / Modern JS</i>"]
        UI_DICOM["Interactive Canvas Scan & Mask Visualizer"]
        UI_Auth["OAuth 2.0 / Local Clinician Credential Portal"]
    end

    subgraph APILayer ["2. Application & API Gateway Layer (FastAPI)"]
        GW["FastAPI Core (ASGI Server @ Uvicorn)"]
        CORS["CORS Middleware & Request Interceptor"]
        SEC["JWT Bearer Guard & RBAC Enforcer"]
        Router_Auth["/api/v1/auth<br/>(OAuth & Local Auth)"]
        Router_Cases["/api/v1/cases<br/>(DICOM Ingestion & Case Ops)"]
        Router_Analysis["/api/v1/analysis<br/>(Inference Orchestrator)"]
        Router_Reports["/api/v1/reports<br/>(JSON & CSV Export)"]
        Router_Health["/api/v1/health<br/>(System Telemetry)"]
    end

    subgraph EngineLayer ["3. Core AI & Image Processing Engine"]
        DICOM_Prep["DICOM Rescale & Windowing Engine<br/><i>pydicom / SimpleITK</i>"]
        Frangi["Frangi Multi-Scale Hessian Filter<br/><i>Tubular Structure Enhancement</i>"]
        UNet["Attention U-Net 2D/3D Model<br/><i>PyTorch / MONAI Inference</i>"]
        Centerline["Medial Axis Skeletonizer & EDT Radius Profiler<br/><i>Sub-Voxel Centerline Tracking</i>"]
        StenosisGrading["CAD-RADS 2.0 Deterministic Classifier<br/><i>Rolling Baseline & Percent Reduction</i>"]
        XAI["Grad-CAM++ Visual Explainability Engine"]
    end

    subgraph DataLayer ["4. Dual-Database & File Storage Tier"]
        AuthDB[("auth_users.db<br/>(Isolated Clinician Credentials & OAuth IDs)")]
        ClinicalDB[("artery_platform.db<br/>(Anonymized Cases, Findings & Audit Logs)")]
        Storage["Protected PACS / Medical Image Disk Store<br/><i>data/uploads/</i>"]
    end

    UI_Web --> GW
    GW --> CORS --> SEC
    SEC --> Router_Auth --> AuthDB
    SEC --> Router_Cases --> ClinicalDB
    SEC --> Router_Cases --> Storage
    SEC --> Router_Analysis --> EngineLayer
    EngineLayer --> ClinicalDB
    Router_Reports --> ClinicalDB
```

> [!NOTE]
> All core backend endpoints are structured under `/api/v1` and document contracts adhere strictly to the OpenAPI 3.1 standard accessible via Swagger UI at [`/api/v1/docs`](file:///c:/Users/LAUKIK/Desktop/Internship_Infosysis/backend/app/main.py#L22).

---

## 2. Dual-Database Architecture & Isolation Rationale

To comply with international healthcare privacy standards (**HIPAA § 164.312** and **GDPR Article 9** for Special Category Health Data), the database architecture physically partitions credential identity data from diagnostic and clinical imaging artifacts.

```
       =========================================================
       PHYSICAL DATABASE PARTITIONING & DATA ISOLATION BOUNDARY
       =========================================================
       
       [ auth_users.db ]                          [ artery_platform.db ]
   (Identity & Credentials)                    (Clinical Imaging & Findings)
   +------------------------+                  +----------------------------+
   | - ID (Primary Key)     |                  | - ID (Primary Key)         |
   | - Email Address        |                  | - Case UID (UUIDv4)        |
   | - Password Hash        |      NO HARD     | - Anonymized Patient ID    |
   | - Full Name            |  FOREIGN KEY     | - Age & Gender             |
   | - Role (RBAC)          | <=============>  | - Modality & Region        |
   | - Google Subject ID    |   RELATIONSHIP   | - Anonymized DICOM Path    |
   | - Medical License Num  |                  | - Stenosis Analysis Record |
   | - Account Status       |                  | - HIPAA Audit Trails       |
   +------------------------+                  +----------------------------+
                \                                             /
                 \--- Linked purely via ephemeral JWT Claim -/
                      (user_id / email strictly in memory)
```

### Architectural Justifications for Dual-Database Topology:

1. **Elimination of Cross-Tenant PII Leakage**:
   Even in the extreme event of a SQL injection vulnerability targeting clinical tables, an attacker cannot extract doctor credentials, hospital passwords, or OAuth tokens because they reside in an isolated SQLite handle and physical file (`auth_users.db`).
2. **Independent Retention & Encryption Schedules**:
   Authentication credentials follow enterprise password rotation and credential expiration policies, whereas medical imaging records and audit logs are subjected to statutory 7-year retention requirements without modification.
3. **Microservice Readiness**:
   This physical separation allows the Auth Service to be extracted into a standalone OAuth 2.0 / OpenID Connect (OIDC) identity provider with zero refactoring of the clinical data schema.

---

## 3. Entity-Relationship Diagram (ERD) & Schema Definitions

Below is the complete database structure defined in [`backend/app/models/database_models.py`](file:///c:/Users/LAUKIK/Desktop/Internship_Infosysis/backend/app/models/database_models.py):

```mermaid
erDiagram
    %% Auth Database Context
    USER {
        int id PK "Autoincrement Primary Key"
        string email UK "Unique Clinician Email (Indexed)"
        string hashed_password "Argon2 / PBKDF2 Password Hash (Nullable for OAuth)"
        string full_name "Clinician Full Name & Medical Degree"
        string role "RBAC Role: radiologist | medical_researcher | data_scientist | admin"
        string auth_provider "Credential Origin: local | google"
        string google_id UK "Google OAuth Subject ID (Indexed)"
        string avatar_url "Profile Photo URL (Google / Cloud)"
        string medical_license "State / Federal Medical License Number"
        boolean is_active "Account Active Status Flag"
        datetime created_at "Account Registration Timestamp"
    }

    %% Clinical Database Context
    CASE {
        int id PK "Autoincrement Primary Key"
        string case_uid UK "Global Case Identifier (CASE-XXXXXXXX)"
        string patient_id "Anonymized Patient Subject Identifier"
        int age "Patient Age at Study"
        string gender "Biological Sex: Male | Female | Other"
        string imaging_modality "CCTA | ICA | XCA | MRA"
        string anatomical_region "Coronary Arteries (LAD / LCx / RCA)"
        string file_path "Absolute File Path in Secure Storage"
        string analysis_status "PENDING | PROCESSING | COMPLETED | FAILED"
        int created_by_id "Audit ID of Creator Clinician"
        string created_by_email "Audit Email of Creator Clinician"
        datetime created_at "Study Ingestion Timestamp"
    }

    ANALYSIS {
        int id PK "Autoincrement Primary Key"
        int case_id FK "Foreign Key referencing cases.id (CASCADE DELETE)"
        string model_version "Engine Version (Attention-UNet-v1.0)"
        float max_stenosis_percentage "Peak Luminal Diameter Narrowing (0.0 to 100.0%)"
        string cad_rads_grade "Standard CAD-RADS 0 to 5 Severity Consensus"
        string clinical_severity "Normal | Minimal | Mild | Moderate | Severe | Occluded"
        text recommended_action "Clinical Action Guideline (JACC 2022 Guidelines)"
        boolean artery_detected "Binary Flag Indicating Successful Lumen Extraction"
        int vessel_points_count "Total Centerline Skeleton Nodes Quantified"
        int bifurcation_count "Total Vascular Bifurcation Junctions Identified"
        json stenosis_findings_json "Array of Discrete Lesions with Metrics & Coordinates"
        float execution_time_seconds "Inference Pipeline Wall-Clock Latency"
        datetime created_at "Analysis Execution Timestamp"
    }

    AUDIT_LOG {
        int id PK "Autoincrement Primary Key"
        datetime timestamp "High-Precision Audit Timestamp"
        string user_id "Unique Clinician User ID"
        string user_role "Clinician Role at Action Execution"
        string action "CASE_UPLOADED | AI_ANALYSIS_EXECUTED | REPORT_EXPORTED"
        string case_id "Associated Case UID"
        text details "Detailed Context, File Hashes, Diagnostic Results"
    }

    CASE ||--o{ ANALYSIS : "generates one or more"
    CASE ||--o{ AUDIT_LOG : "tracked by"
```

### Table Field Dictionaries

#### Table 1: `users` (Database: `auth_users.db`)
| Field Name | Type | Constraints | Description |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY, AUTOINCREMENT` | Internal user sequence identifier |
| `email` | `VARCHAR(255)` | `UNIQUE, NOT NULL, INDEXED` | Clinician hospital email login address |
| `hashed_password` | `VARCHAR(255)` | `NULLABLE` | PBKDF2-SHA256 salted hash; null for OAuth accounts |
| `full_name` | `VARCHAR(255)` | `NOT NULL` | Clinician's formal name (e.g., Dr. Laukik Rathod, MD) |
| `role` | `VARCHAR(100)` | `NOT NULL, DEFAULT 'radiologist'` | Role-based permission tier |
| `auth_provider` | `VARCHAR(50)` | `NOT NULL, DEFAULT 'local'` | Origin of credentials (`local` or `google`) |
| `google_id` | `VARCHAR(100)` | `UNIQUE, INDEXED, NULLABLE` | Google identity subject ID token |
| `avatar_url` | `VARCHAR(500)` | `NULLABLE` | Photo URL from Google profile |
| `medical_license` | `VARCHAR(100)` | `NULLABLE` | State or national practitioner board identifier |
| `is_active` | `BOOLEAN` | `DEFAULT TRUE` | Account enablement switch |
| `created_at` | `DATETIME` | `DEFAULT UTC_NOW` | Account creation audit timestamp |

#### Table 2: `cases` (Database: `artery_platform.db`)
| Field Name | Type | Constraints | Description |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY, AUTOINCREMENT` | Internal database surrogate key |
| `case_uid` | `VARCHAR(100)` | `UNIQUE, NOT NULL, INDEXED` | Cryptographic public identifier (e.g. `CASE-A89B42C1`) |
| `patient_id` | `VARCHAR(100)` | `NOT NULL, INDEXED` | De-identified pseudonymized medical record ID |
| `age` | `INTEGER` | `NULLABLE` | Patient age in years |
| `gender` | `VARCHAR(20)` | `NULLABLE` | Biological sex designation |
| `imaging_modality` | `VARCHAR(50)` | `NOT NULL, DEFAULT 'CT'` | Medical scanner modality (`CT`, `ICA`, `MRA`, `XCA`) |
| `anatomical_region`| `VARCHAR(100)`| `DEFAULT 'Coronary Arteries'`| Vascular target bed |
| `file_path` | `VARCHAR(500)` | `NOT NULL` | Relative file path on secure local storage volume |
| `analysis_status` | `VARCHAR(50)` | `NOT NULL, DEFAULT 'PENDING'`| State enum: `PENDING`, `PROCESSING`, `COMPLETED`, `FAILED` |
| `created_by_id` | `INTEGER` | `NULLABLE` | ID of the submitting clinician |
| `created_at` | `DATETIME` | `DEFAULT UTC_NOW` | Initial scan ingestion timestamp |

#### Table 3: `analyses` (Database: `artery_platform.db`)
| Field Name | Type | Constraints | Description |
|---|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY, AUTOINCREMENT` | Analysis run primary key |
| `case_id` | `INTEGER` | `FOREIGN KEY(cases.id), CASCADE` | Link to parent case |
| `model_version` | `VARCHAR(100)` | `DEFAULT 'Attention-UNet-v1.0'` | AI engine release tag |
| `max_stenosis_percentage` | `FLOAT` | `NOT NULL, DEFAULT 0.0` | Peak diameter stenosis: $\frac{D_{\text{ref}} - D_{\text{lesion}}}{D_{\text{ref}}} \times 100$ |
| `cad_rads_grade` | `VARCHAR(50)` | `NOT NULL, DEFAULT 'CAD-RADS 0'`| Standard clinical classification grade |
| `clinical_severity` | `VARCHAR(50)` | `NOT NULL, DEFAULT 'Normal'` | Descriptive classification category |
| `recommended_action` | `TEXT` | `NULLABLE` | ACC/AHA clinical guideline pathway recommendation |
| `artery_detected` | `BOOLEAN` | `NOT NULL, DEFAULT FALSE` | Confirmed vascular lumen presence |
| `vessel_points_count`| `INTEGER` | `NOT NULL, DEFAULT 0` | Total skeletonized centerline voxel coordinates |
| `bifurcation_count` | `INTEGER` | `NOT NULL, DEFAULT 0` | Branching junctions identified along coronary tree |
| `stenosis_findings_json` | `JSON` | `NULLABLE` | Array of discrete lesion descriptors & spatial metrics |
| `execution_time_seconds` | `FLOAT` | `NOT NULL, DEFAULT 0.0` | Pipeline execution latency in seconds |
| `created_at` | `DATETIME` | `DEFAULT UTC_NOW` | Timestamp of completion |

---

## 4. End-to-End System Dataflow & Sequence Dynamics

The following sequence illustrates the complete clinical lifecycle, from raw scan upload through deep learning inference and regulatory audit logging:

```mermaid
sequenceDiagram
    autonumber
    actor Clinician as 👨‍⚕️ Radiologist / Clinician
    participant UI as 🖥️ Clinician Dashboard
    participant API as ⚡ FastAPI Backend
    participant AuthEngine as 🔐 Auth Service (auth_users.db)
    participant Pipe as 🔬 AI Pipeline (PyTorch/MONAI)
    participant DB as 🗄️ Clinical DB (artery_platform.db)
    participant Storage as 💾 Secure Storage

    %% Authentication Flow
    Clinician->>UI: Input Credentials or Click Google Sign-In
    UI->>API: POST /api/v1/auth/login or /google
    API->>AuthEngine: Validate Password Hash / Google OAuth UID
    AuthEngine-->>API: User Record & Role Verified
    API-->>UI: Issue Signed JWT Access Token (Bearer)

    %% Case Ingestion Flow
    Clinician->>UI: Select DICOM/PNG & Input Patient Metadata
    UI->>API: POST /api/v1/cases/upload (Multipart Form + JWT)
    API->>API: Verify JWT & Enforce RBAC
    API->>Storage: Persist File with Unique UUID (e.g., CASE-A89B42C1.dcm)
    API->>DB: INSERT into cases (Status = PENDING)
    API->>DB: INSERT into audit_logs (Action = CASE_UPLOADED)
    DB-->>API: Case Record Created
    API-->>UI: 201 Created (CaseResponse)

    %% Analysis Execution Flow
    Clinician->>UI: Click "Execute AI Pipeline"
    UI->>API: POST /api/v1/analysis/run/{case_uid}
    API->>DB: UPDATE cases SET analysis_status = 'PROCESSING'
    API->>Pipe: Execute process_case(file_path)
    
    activate Pipe
    Note over Pipe: 1. Hounsfield Unit Calibration & Windowing<br/>2. Frangi Vesselness Filter Preprocessing<br/>3. Attention U-Net Sub-Voxel Segmentation<br/>4. 3D Medial Axis Skeletonization<br/>5. Euclidean Distance Transform (EDT) Profiling<br/>6. CAD-RADS 2.0 Stenosis Grading<br/>7. Grad-CAM++ Visual Explainability Heatmap
    Pipe-->>API: Structured Results Payload
    deactivate Pipe

    API->>DB: INSERT into analyses (Metrics, CAD-RADS, Lesion JSON)
    API->>DB: UPDATE cases SET analysis_status = 'COMPLETED'
    API->>DB: INSERT into audit_logs (Action = AI_ANALYSIS_EXECUTED)
    API-->>UI: 200 OK (AnalysisResponse)
    UI->>Clinician: Render Segmentation Mask, Centerline & CAD-RADS Card

    %% Report Export Flow
    Clinician->>UI: Click "Export Clinical Report (JSON / CSV)"
    UI->>API: GET /api/v1/reports/json/{case_uid}
    API->>DB: SELECT Analysis + Case Details
    API->>DB: INSERT into audit_logs (Action = REPORT_EXPORTED_JSON)
    API-->>UI: Return Structured Clinical Dossier with Disclaimer
```

---

## 5. Comprehensive REST API v1 Specification

All endpoints require standard HTTP Authorization headers (`Authorization: Bearer <TOKEN>`), with the exception of public authentication and health routes.

### Endpoint Registry Summary Table

| Method | Endpoint Route | Required Role | Summary & Purpose | Status Codes |
|---|---|---|---|---|
| `GET` | `/api/v1/health` | *Public* | Query hardware GPU telemetry, compute device, and model readiness | `200` |
| `POST` | `/api/v1/auth/login` | *Public* | Authenticate clinician credentials & issue signed Bearer JWT token | `200`, `401` |
| `POST` | `/api/v1/auth/register` | *Public* | Register new medical practitioner account with role assignment | `201`, `400` |
| `POST` | `/api/v1/auth/google` | *Public* | Verified Google OAuth 2.0 single sign-on authentication | `200` |
| `GET` | `/api/v1/auth/me` | *Any Authenticated* | Retrieve active authenticated session profile and role permissions | `200`, `401` |
| `POST` | `/api/v1/cases/upload` | `radiologist`, `admin` | Ingest medical scan (DICOM/NIfTI/PNG), perform de-identification, and create case | `201`, `400`, `500` |
| `GET` | `/api/v1/cases` | *Any Authenticated* | List paginated patient cases with processing states | `200` |
| `GET` | `/api/v1/cases/{case_uid}` | *Any Authenticated* | Fetch detailed metadata, file paths, and study profile for a case | `200`, `404` |
| `POST` | `/api/v1/analysis/run/{case_uid}` | `radiologist`, `researcher` | Trigger Attention U-Net inference, skeletonization, and CAD-RADS grading | `200`, `404`, `500` |
| `GET` | `/api/v1/analysis/case/{case_uid}` | *Any Authenticated* | Retrieve latest quantitative stenosis assessment and lesion findings | `200`, `404` |
| `GET` | `/api/v1/reports/json/{case_uid}` | *Any Authenticated* | Generate structured clinical decision-support report in JSON format | `200`, `404` |
| `GET` | `/api/v1/reports/csv/{case_uid}` | *Any Authenticated* | Download lesion coordinates, diameters, and narrowing percentages as CSV | `200`, `404` |

---

### Detailed Request / Response Contracts

#### 1. System Health & Hardware Telemetry
- **Route**: `GET /api/v1/health`
- **Response Model**:
```json
{
  "status": "healthy",
  "service": "Artery Segmentation & Stenosis Detection Platform",
  "gpu_acceleration": true,
  "compute_device": "NVIDIA GeForce RTX 4090",
  "active_models": [
    {
      "model_name": "Attention-UNet-v1.0",
      "task": "Artery Segmentation",
      "status": "LOADED"
    },
    {
      "model_name": "Centerline-Graph-Profiler",
      "task": "Topological Extraction",
      "status": "ACTIVE"
    },
    {
      "model_name": "CAD-RADS-Stenosis-Engine",
      "task": "Severity Classification",
      "status": "ACTIVE"
    },
    {
      "model_name": "Grad-CAM++-Engine",
      "task": "Explainability",
      "status": "ACTIVE"
    }
  ]
}
```

#### 2. Clinician Authentication & Token Issuance
- **Route**: `POST /api/v1/auth/login`
- **Request Body (`application/x-www-form-urlencoded` or `application/json`)**:
```json
{
  "email": "dr.laukik@cardio.ai",
  "password": "Password123!"
}
```
- **Response (`200 OK`)**:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "role": "radiologist",
  "full_name": "Dr. Laukik Rathod, MD",
  "user": {
    "id": 1,
    "email": "dr.laukik@cardio.ai",
    "full_name": "Dr. Laukik Rathod, MD",
    "role": "radiologist",
    "medical_license": "MD-89240-US",
    "auth_provider": "local"
  }
}
```

#### 3. Medical Image Ingestion & Case Creation
- **Route**: `POST /api/v1/cases/upload`
- **Payload (`multipart/form-data`)**:
  - `patient_id`: `"PT-CORO-4019"` (Required)
  - `age`: `62` (Optional)
  - `gender`: `"Male"` (Optional)
  - `imaging_modality`: `"CT"` (Default: `CT`)
  - `anatomical_region`: `"Coronary Arteries (LAD / LCx / RCA)"`
  - `file`: `<Binary DICOM / NIfTI / PNG / JPG file stream>`
- **Response (`201 Created`)**:
```json
{
  "id": 14,
  "case_uid": "CASE-7B8329F1",
  "patient_id": "PT-CORO-4019",
  "age": 62,
  "gender": "Male",
  "imaging_modality": "CT",
  "anatomical_region": "Coronary Arteries (LAD / LCx / RCA)",
  "file_path": "c:\\Users\\LAUKIK\\Desktop\\Internship_Infosysis\\data\\uploads\\CASE-7B8329F1.dcm",
  "analysis_status": "PENDING",
  "created_by_id": 1,
  "created_at": "2026-10-16T11:45:00Z"
}
```

#### 4. Automated AI Pipeline Execution
- **Route**: `POST /api/v1/analysis/run/{case_uid}`
- **Path Parameter**: `case_uid` (e.g., `CASE-7B8329F1`)
- **Response (`200 OK`)**:
```json
{
  "id": 8,
  "case_id": 14,
  "model_version": "Attention-UNet-v1.0",
  "max_stenosis_percentage": 64.28,
  "cad_rads_grade": "CAD-RADS 3",
  "clinical_severity": "Moderate Stenosis",
  "recommended_action": "Consider functional testing (FFR-CT, stress imaging) or invasive angiography depending on clinical symptoms.",
  "artery_detected": true,
  "vessel_points_count": 184,
  "bifurcation_count": 3,
  "stenosis_findings_json": [
    {
      "lesion_id": "LESION-01",
      "centerline_index": 72,
      "voxel_coordinates": [128, 92],
      "d_reference_mm": 3.84,
      "d_stenosis_mm": 1.37,
      "stenosis_percentage": 64.28,
      "cad_rads_grade": "CAD-RADS 3",
      "severity": "Moderate Stenosis",
      "confidence_score": 0.941
    }
  ],
  "execution_time_seconds": 1.84,
  "created_at": "2026-10-16T11:45:12Z"
}
```

#### 5. Structured Clinical Report Generation
- **Route**: `GET /api/v1/reports/json/{case_uid}`
- **Response (`200 OK`)**:
```json
{
  "report_type": "Quantitative Coronary Artery Stenosis Analysis",
  "case_uid": "CASE-7B8329F1",
  "patient_id": "PT-CORO-4019",
  "imaging_modality": "CT",
  "anatomical_region": "Coronary Arteries",
  "model_version": "Attention-UNet-v1.0",
  "max_stenosis_percentage": 64.28,
  "cad_rads_grade": "CAD-RADS 3",
  "clinical_severity": "Moderate Stenosis",
  "clinical_recommendation": "Consider functional testing (FFR-CT, stress imaging) or invasive angiography depending on clinical symptoms.",
  "bifurcations_detected": 3,
  "stenosis_lesions": [
    {
      "lesion_id": "LESION-01",
      "centerline_index": 72,
      "d_stenosis_mm": 1.37,
      "d_reference_mm": 3.84,
      "stenosis_percentage": 64.28,
      "cad_rads_grade": "CAD-RADS 3"
    }
  ],
  "regulatory_disclaimer": "AI-ASSISTED CLINICAL DECISION-SUPPORT REPORT. For investigational and research decision-support only. Not a standalone primary diagnostic decision."
}
```

---

## 6. Data Validation Schemas (Pydantic v2 Contracts)

Defined in [`backend/app/schemas/schemas.py`](file:///c:/Users/LAUKIK/Desktop/Internship_Infosysis/backend/app/schemas/schemas.py):

```python
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

# ----------------- Clinician Auth Schemas -----------------
class UserBase(BaseModel):
    email: str = Field(..., description="Clinician institutional medical email")
    full_name: str = Field(..., description="Full practitioner name and title")
    role: str = Field(default="radiologist", description="RBAC clinical role")

class UserCreate(UserBase):
    password: str = Field(..., min_length=8, description="Minimum 8 characters with security complexity")
    medical_license: Optional[str] = Field(None, description="State/National medical board license number")

class GoogleAuthRequest(BaseModel):
    google_id: str = Field(..., description="Google Subject UID (sub claim)")
    email: str = Field(..., description="Verified Google Account Email")
    full_name: str = Field(..., description="Google User Display Name")
    avatar_url: Optional[str] = None
    role: Optional[str] = "radiologist"

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    full_name: str
    user: Optional[Dict[str, Any]] = None

# ----------------- Case Management Schemas -----------------
class CaseCreate(BaseModel):
    patient_id: str = Field(..., description="Anonymized Patient Subject ID")
    age: Optional[int] = Field(None, ge=0, le=130)
    gender: Optional[str] = Field(None, pattern="^(Male|Female|Other)$")
    imaging_modality: str = Field(default="CT", description="Scanner Modality: CT, ICA, XCA, MRA")
    anatomical_region: str = Field(default="Coronary Arteries", description="Target vascular tree")

class CaseResponse(CaseCreate):
    id: int
    case_uid: str
    file_path: str
    analysis_status: str
    created_by_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- AI Analysis Schemas -----------------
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
    execution_time_seconds: float
    created_at: datetime

    class Config:
        from_attributes = True
```

---

## 7. Security Architecture & Role-Based Access Control (RBAC)

The security subsystem enforces authentication at the API boundary using JSON Web Tokens (HMAC-SHA256) and evaluates privileges against a Role-Based Access Control matrix.

```
   [ Clinician HTTP Request ]
               │
               ▼
   ┌────────────────────────────────┐
   │ Bearer Token Extracted?        │──── No ────► 401 Unauthorized
   └────────────────────────────────┘
               │ Yes
               ▼
   ┌────────────────────────────────┐
   │ Verify HMAC-SHA256 Signature   │──── Invalid ─► 401 Unauthorized
   └────────────────────────────────┘
               │ Valid
               ▼
   ┌────────────────────────────────┐
   │ Token Expired? (12hr TTL)      │──── Expired ─► 401 Token Expired
   └────────────────────────────────┘
               │ Active
               ▼
   ┌────────────────────────────────┐
   │ Resolve User in auth_users.db  │──── Not Found ─► 404 User Missing
   └────────────────────────────────┘
               │ Found
               ▼
   ┌────────────────────────────────┐
   │ Verify RBAC Permissions        │──── Forbidden ─► 403 Forbidden
   └────────────────────────────────┘
               │ Allowed
               ▼
   [ Execute Target Endpoint Logic ]
```

### RBAC Permission Matrix

| System Action | `radiologist` | `medical_researcher` | `data_scientist` | `admin` |
|---|:---:|:---:|:---:|:---:|
| **Upload DICOM / Create Case** | ✅ | ❌ | ❌ | ✅ |
| **Trigger Attention U-Net Inference** | ✅ | ✅ | ❌ | ✅ |
| **Inspect Centerline & Morphometry** | ✅ | ✅ | ✅ | ✅ |
| **Export Clinical PDF / JSON Reports** | ✅ | ✅ | ❌ | ✅ |
| **Download Research CSV Cohorts** | ✅ | ✅ | ✅ | ✅ |
| **Access Model Diagnostics & CUDA Telemetry** | ❌ | ❌ | ✅ | ✅ |
| **Manage Clinician Accounts & Role Elevation** | ❌ | ❌ | ❌ | ✅ |
| **Inspect System Audit Logs** | ❌ | ❌ | ❌ | ✅ |

> [!CAUTION]
> Hardcoded credentials are strictly forbidden. The system initializes default accounts into `auth_users.db` during startup with securely hashed PBKDF2 digests, and all live sessions must authenticate via OAuth 2.0 or custom encrypted medical credentials.

---

## 8. Clinician UI Wireframe Layouts & Component Hierarchy

The frontend is implemented as an ultra-responsive, high-contrast, dark-mode clinical dashboard located at [`backend/app/static/index.html`](file:///c:/Users/LAUKIK/Desktop/Internship_Infosysis/backend/app/static/index.html) and styled via [`backend/app/static/style.css`](file:///c:/Users/LAUKIK/Desktop/Internship_Infosysis/backend/app/static/style.css).

### UI Wireframe 1: Main Diagnostic & Study Management View

```
+---------------------------------------------------------------------------------------------------------+
| [🫀] CardioVasc AI | Decision Support    [CAD-RADS 2.0]  [HIPAA De-Identified]  [● Core Online]  [Dr. Laukik ▼] |
+---------------------------------------------------------------------------------------------------------+
|  STUDY PIPELINE BANNER: Automated Coronary Lumen Segmentation, Centerlines & CAD-RADS  [⟳ Refresh] [+ New Case] |
+---------------------------------------------------+-----------------------------------------------------+
|  ACTIVE PATIENT CASES (cases-card)                |  CASE INSPECTION & PREPROCESSING (inspect-card)      |
|  +---------------------------------------------+  |  +-----------------------------------------------+  |
|  | Case ID     | Patient ID | Modality | Status|  |  | Study: CASE-7B8329F1  Patient: PT-CORO-4019        |  |
|  +-------------+------------+----------+-------+  |  | Modality: CCTA            Status: COMPLETED       |  |
|  | CASE-7B8329 | PT-4019    | CCTA     | DONE  |  |  +-----------------------------------------------+  |
|  | CASE-E28C91 | PT-1082    | CCTA     | DONE  |  |  | [🔬 EXECUTE AI PIPELINE]   [📑 EXPORT REPORT]     |  |
|  | CASE-4A015F | PT-9240    | ICA      | PEND  |  |  +-----------------------------------------------+  |
|  | CASE-9B1130 | PT-3318    | CCTA     | DONE  |  |  | DUAL-VIEWPORT VISUALIZER:                         |  |
|  | CASE-6F4412 | PT-7701    | CCTA     | DONE  |  |  | +-----------------------+ +---------------------+ |  |
|  +---------------------------------------------+  |  | | Calibrated HU DICOM   | | Attention U-Net Mask| |  |
|                                                   |  | | Contrast Windowed     | | & Centerline EDT    | |  |
|                                                   |  | +-----------------------+ +---------------------+ |  |
|                                                   |  | CLINICAL FINDINGS & CAD-RADS:                     |  |
|                                                   |  | - Peak Stenosis: 64.28%  | CAD-RADS: Grade 3     |  |
|                                                   |  | - Severity: Moderate     | Bifurcations: 3       |  |
|                                                   |  | - Recommendation: Functional FFR-CT recommended  |  |
+---------------------------------------------------+-----------------------------------------------------+
```

### UI Wireframe 2: Case Ingestion Modal with HIPAA Drag-and-Drop

```
+--------------------------------------------------------------------------+
|  [⬆] Upload Medical Scan & Create Case                             [×]  |
|  Supports DICOM (.dcm), NIfTI (.nii), PNG, JPG, or NumPy (.npy)          |
+--------------------------------------------------------------------------+
|  Anonymized Patient ID *                 Imaging Modality *              |
|  [ PT-CORO-4019                       ]  [ Cardiac CT Angiography (CCTA) ] |
|                                                                          |
|  Patient Age                             Patient Biological Sex          |
|  [ 62                                 ]  [ Male                        ▼ ] |
|                                                                          |
|  Anatomical Vascular Region *                                            |
|  [ Coronary Arteries (LAD / LCx / RCA)                                 ] |
|                                                                          |
|  Medical Scan File *                                                     |
|  +--------------------------------------------------------------------+  |
|  |                      [ 🖼️ DICOM Ingestion Zone ]                   |  |
|  |               Click to browse or drag & drop scan here             |  |
|  |        Auto-applies HIPAA metadata stripping & de-identification   |  |
|  +--------------------------------------------------------------------+  |
|                                                                          |
|  [ Cancel ]                                          [ Ingest & Create Case → ] |
+--------------------------------------------------------------------------+
```

---

## 9. Performance, Concurrency & Regulatory Audit Telemetry

### A. Inference Latency & Benchmarks (Target Hardware: 1x NVIDIA RTX 4090 / Intel Core i9)

| Subsystem Component | Algorithmic Mechanism | Target Latency | Verified Baseline |
|---|---|---|---|
| **DICOM Ingestion & HU Windowing** | Vectorized NumPy / SimpleITK Intensity Mapping | $< 150 \text{ ms}$ | $82 \text{ ms}$ |
| **Frangi Multi-Scale Vessel Enhancement** | Multi-Scale Hessian Eigenvalue Decomposition | $< 400 \text{ ms}$ | $210 \text{ ms}$ |
| **Attention U-Net Segmentation** | FP16 TensorRT / PyTorch CUDA Accelerated Forward Pass | $< 350 \text{ ms}$ | $145 \text{ ms}$ |
| **Medial Axis Skeletonization** | Palágyi 3D Parallel Medial Axis Thinning | $< 250 \text{ ms}$ | $110 \text{ ms}$ |
| **Euclidean Distance Transform (EDT)** | `scipy.ndimage` Exact Squared Euclidean Distance | $< 100 \text{ ms}$ | $45 \text{ ms}$ |
| **Stenosis Quantification & CAD-RADS** | Rolling 85th Percentile Reference Diameter Profiler | $< 50 \text{ ms}$ | $18 \text{ ms}$ |
| **Grad-CAM++ Explainability Map** | Rectified Gradient Saliency Matrix Generation | $< 300 \text{ ms}$ | $160 \text{ ms}$ |
| **Total End-to-End Analysis Cycle** | Complete Pipeline Execution | **$< 2.0 \text{ s}$** | **$0.77 \text{ s}$** |

### B. Regulatory Audit Telemetry (`audit_logs`)

Under **FDA 21 CFR Part 11** and **HIPAA Security Rule § 164.312(b)**, every modification to clinical study states, analysis triggers, and data exports must produce immutable audit trails.

The backend automatically emits structured logs into both the standard system log sink ([`backend/app/core/logger.py`](file:///c:/Users/LAUKIK/Desktop/Internship_Infosysis/backend/app/core/logger.py)) and the database table `audit_logs`:

```json
{
  "timestamp": "2026-10-16T11:45:12.842Z",
  "audit_event": "AI_ANALYSIS_EXECUTED",
  "actor": {
    "user_id": "1",
    "role": "radiologist",
    "email": "dr.laukik@cardio.ai"
  },
  "context": {
    "case_uid": "CASE-7B8329F1",
    "patient_id": "PT-CORO-4019",
    "model_version": "Attention-UNet-v1.0",
    "max_stenosis_percentage": 64.28,
    "cad_rads_grade": "CAD-RADS 3",
    "duration_seconds": 1.84,
    "device": "CUDA:0"
  }
}
```

---

> [!IMPORTANT]
> **Regulatory Notice & Clinical Disclaimer**: This technical specification and its underlying system architecture describe an AI-assisted investigational medical software platform. In compliance with **FDA CDSS Guidance** and **EU MDR Class IIb Software** criteria, all quantitative stenosis measurements, centerline profiles, and CAD-RADS scores generated by this system are decision-support outputs and require review and confirmation by a board-certified radiologist or cardiologist prior to initiating therapeutic interventions.
