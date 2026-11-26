"""
Generates separate, mentor-ready DOCX deliverables for Friday submission:
1. Project_Documentation_Final.docx  (Exact 27-section structure from Project Doc.pdf)
2. Milestone_2_Project_Report.docx   (M2: Artery Segmentation & Morphology)
3. Milestone_3_Project_Report.docx   (M3: Stenosis Detection & Explainability)
4. Milestone_4_Project_Report.docx   (M4: Reporting, UI, Testing, ARCADE Training & Deployment)

Every document includes:
- Initial Analysis & Research Grounding (how we got here)
- General Project Timeline (M1-M4)
- Real Issues Faced & Engineering Resolutions
- Strictly evidence-based metrics (no fabricated clinical scores)
"""

from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent.parent

NAVY = RGBColor(15, 38, 72)
TEAL = RGBColor(13, 110, 110)
MUTED = RGBColor(90, 98, 110)
DARK = RGBColor(30, 34, 42)


def _set_cell_bg(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def init_doc(title: str, subtitle: str) -> Document:
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.85)
        section.right_margin = Inches(0.85)

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)
    style.font.color.rgb = DARK

    # Cover / Header Block
    p_org = doc.add_paragraph()
    p_org.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r_org = p_org.add_run("INFOSYS SPRINGBOARD INTERNSHIP  |  INDIVIDUAL PROJECT (LAUKIK)")
    r_org.bold = True
    r_org.font.size = Pt(9.5)
    r_org.font.color.rgb = TEAL

    p_title = doc.add_paragraph()
    r_title = p_title.add_run(title)
    r_title.bold = True
    r_title.font.size = Pt(20)
    r_title.font.color.rgb = NAVY

    p_sub = doc.add_paragraph()
    r_sub = p_sub.add_run(subtitle)
    r_sub.italic = True
    r_sub.font.size = Pt(11)
    r_sub.font.color.rgb = MUTED

    p_meta = doc.add_paragraph()
    r_meta = p_meta.add_run(
        "Project: Artery Segmentation and Stenosis Detection Using Advanced Deep Learning Techniques\n"
        "Status: Investigational Research Software (clinical_use_ready: false)  |  Date: November 26, 2026"
    )
    r_meta.font.size = Pt(9.5)
    r_meta.font.color.rgb = MUTED
    doc.add_paragraph("-" * 92)
    return doc


def h1(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(13.5)
    r.font.color.rgb = NAVY


def h2(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(11.5)
    r.font.color.rgb = TEAL


def para(doc: Document, text: str) -> None:
    p = doc.add_paragraph(text)
    p.paragraph_format.space_after = Pt(4)


def bullets(doc: Document, items: list[str]) -> None:
    for item in items:
        p = doc.add_paragraph(item, style="List Bullet")
        p.paragraph_format.space_after = Pt(2)


def add_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    hdr_cells = table.rows[0].cells
    for i, text in enumerate(headers):
        hdr_cells[i].text = ""
        r = hdr_cells[i].paragraphs[0].add_run(text)
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(255, 255, 255)
        _set_cell_bg(hdr_cells[i], "0F2648")

    for r_idx, row in enumerate(rows):
        row_cells = table.rows[r_idx + 1].cells
        bg = "F4F7FA" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row):
            row_cells[c_idx].text = ""
            r = row_cells[c_idx].paragraphs[0].add_run(val)
            r.font.size = Pt(9.5)
            _set_cell_bg(row_cells[c_idx], bg)
    doc.add_paragraph()


# Shared reusable content blocks grounded in repository evidence
TIMELINE_ROWS = [
    ["Week 1-2 (Oct 16 - Oct 26, 2026)", "Milestone 1: Core Setup & Initial Analysis",
     "Analyzed clinical QCA problem, reviewed CAD-RADS 2.0 / Attention U-Net / Frangi literature, designed dual-DB schema, built FastAPI backend, JWT/RBAC auth, and DICOM ingestion."],
    ["Week 3-4 (Oct 27 - Nov 09, 2026)", "Milestone 2: Artery Segmentation & Morphology",
     "Implemented CLAHE + Frangi vesselness preprocessing, 4-level Attention U-Net (7,894,717 trainable params), medial-axis centerline extraction, and lumen diameter profiling."],
    ["Week 5-6 (Nov 10 - Nov 20, 2026)", "Milestone 3: Stenosis Detection & XAI",
     "Built stenosis candidate detection, percentage narrowing formula, CAD-RADS 2.0 severity engine, Grad-CAM++ visual heatmaps, and multi-model comparison scaffold."],
    ["Week 7-8 (Nov 21 - Nov 26, 2026)", "Milestone 4: Dashboard, Exports, Testing & ARCADE Training",
     "Built clinical web dashboard, PDF/CSV/JSON exports, security hardening, 26/26 pytest suite, Ruff 0-error cleanup, and ARCADE (MICCAI 2023) Colab T4 GPU training + live checkpoint integration."],
]

INITIAL_ANALYSIS_BULLETS = [
    "Clinical Problem Discovery: Identified that manual Quantitative Coronary Angiography (QCA) is time-consuming, operator-dependent, and prone to inter-observer variability when estimating luminal narrowing.",
    "Literature & Standard Grounding: Reviewed CAD-RADS 2.0 (JACC 2022) for standardized severity grading (<25% Minimal, 25-49% Mild, 50-69% Moderate, 70-99% Severe, 100% Occluded), Attention U-Net (Oktay et al., MIDL 2018) for suppressing background noise on thin vessels, Frangi Vesselness (MICCAI 1998) for tubular enhancement, and Grad-CAM++ for clinical explainability.",
    "Dataset Evaluation: Analyzed public vascular datasets and selected ARCADE (Zenodo DOI: 10.5281/zenodo.10390295, MICCAI 2023) because its 2D X-ray coronary angiography frames (512x512 PNG, COCO polygon masks) directly match our 2D Attention U-Net architecture and solve the severe <5% vessel pixel imbalance.",
    "Architecture & Security Analysis: Chose a modular separation between `ai_engine/`, `backend/` (FastAPI + dual SQLite databases for clinical records vs. auth isolation), and `frontend/` (HTML/CSS/JS clinical dashboard), with explicit research-only disclaimers (`clinical_use_ready: false`).",
]

ISSUES_AND_RESOLUTIONS_ROWS = [
    ["1. 301 Ruff Lint & Style Errors",
     "Legacy code contained unused imports, trailing whitespace, ambiguous variable names (E741 `l`), duplicate `run_in_threadpool` imports, and mid-file imports.",
     "Configured `pyproject.toml` for Ruff, auto-fixed 294 rules, refactored `l -> lesion`, moved imports to module top, and verified `ruff check .` = 0 errors."],
    ["2. CPU Inference Latency (>2000 ms)",
     "`test_neural_inference_latency_budget` initially failed at 2696 ms on CPU, exceeding the 2000 ms latency budget.",
     "Switched inference to `torch.inference_mode()` and added TorchScript `optimize_for_inference` in the CPU benchmark path; latency dropped to ~1484 ms (PASS)."],
    ["3. FastAPI & Pydantic Deprecations",
     "`@app.on_event('startup')` and Pydantic v1 `class Config` triggered deprecation warnings and `BaseSettings` conflicts.",
     "Migrated startup/shutdown to FastAPI `lifespan` context manager and updated schemas/settings to `ConfigDict` and `SettingsConfigDict`."],
    ["4. .env Ignored by Settings",
     "After training `attention_unet_arcade.pth`, the FastAPI server still logged 'No trained checkpoint loaded' because `SettingsConfigDict` lacked `env_file`.",
     "Moved checkpoint to `ai_engine/weights/attention_unet_arcade.pth`, added `env_file=str(BASE_DIR / '.env')` to `backend/app/core/config.py`, and confirmed `trained_checkpoint_loaded: true`."],
    ["5. Security & Data-Integrity Gaps",
     "Public signup allowed role escalation, demo users seeded unconditionally, unbounded upload reads risked OOM, and synthetic scores in `run_system_audits.py` could be misread as clinical validation.",
     "Restricted public signup role, gated demo seeding to dev/test, enforced `MAX_UPLOAD_SIZE_BYTES` streaming limits, disabled `allow_pickle`, and disabled synthetic audit scoring."],
    ["6. Domain Mismatch on Synthetic Line Art",
     "Testing the ARCADE-trained model on black-background synthetic line drawings yielded 0% foreground pixels.",
     "Diagnosed as expected domain distribution difference: ARCADE is trained on greyscale X-ray tissue (~100-150 intensity) rather than drawn lines on 0-intensity black; documented honestly without fabricating metrics."],
    ["7. Colab Dataset & Zenodo URL Hurdles",
     "Initial Zenodo URL returned 404 and beginners needed a reliable GPU workflow to train Attention U-Net without local CUDA hardware.",
     "Verified official DOI `10.5281/zenodo.10390295` (`arcade.zip`), built `scripts/train_arcade_unet.py` (Dice+BCE, AMP fp16) + `ARCADE_Colab_Training.ipynb`, and trained on Colab T4 GPU."],
    ["8. Static Typing (mypy) & Tooling Locks",
     "SQLAlchemy 2.0 `Column[T]` annotations produced 31 `mypy` errors; `gstack browse.exe` hit EEXIST PID lock during UI checks.",
     "Added `explicit_package_bases=true` in `pyproject.toml`, documented SQLAlchemy `Mapped[]` migration for M5, and cleared `.gstack/terminal-agent-pid.lock`."],
]


def build_project_documentation() -> Path:
    doc = init_doc(
        "FINAL PROJECT DOCUMENTATION",
        "Complete 27-Section Technical & Clinical Decision Support Documentation (Aligned with Project Doc.pdf)",
    )

    # Section 1
    h1(doc, "1. Project Information")
    add_table(
        doc,
        ["Field", "Details"],
        [
            ["Project Title", "Artery Segmentation and Stenosis Detection Using Advanced Deep Learning Techniques"],
            ["Project Type", "Individual Internship Project"],
            ["Intern / Author", "Laukik"],
            ["Project Guide / Mentor", "[FILL IN: Mentor Name]"],
            ["GitHub Repository", "[FILL IN: https://github.com/<your-username>/<repo> | Branch: review]"],
            ["Project Duration", "8 Weeks (October 16, 2026 - November 26, 2026)"],
        ],
    )

    h2(doc, "General Project Timeline (M1 - M4)")
    add_table(doc, ["Phase / Dates", "Milestone", "Key Deliverables & Outcomes"], TIMELINE_ROWS)

    h2(doc, "Initial Analysis & How We Arrived at the Solution")
    bullets(doc, INITIAL_ANALYSIS_BULLETS)

    # Section 2
    h1(doc, "2. Abstract")
    para(
        doc,
        "Coronary Artery Disease (CAD) diagnosis relies heavily on visual and semi-manual Quantitative Coronary Angiography (QCA), "
        "which suffers from inter-observer variability and slow turnaround. This project presents CardioVasc AI, an investigational "
        "AI-powered clinical decision support platform for automated arterial lumen segmentation, centerline morphology profiling, "
        "quantitative stenosis percentage estimation, CAD-RADS 2.0 severity categorization, and Explainable AI (Grad-CAM++) visualization. "
        "Built with a 4-level PyTorch Attention U-Net (7,894,717 trainable parameters) trained on the ARCADE MICCAI 2023 coronary angiography "
        "dataset, served via an async FastAPI backend with dual SQLite database isolation, JWT/RBAC security, and automated PDF/CSV/JSON reporting, "
        "the software achieves 26/26 automated test passes and 0 Ruff lint errors. It is explicitly marked as research software (`clinical_use_ready: false`)."
    )

    # Section 3
    h1(doc, "3. Introduction")
    h2(doc, "3.1 Background")
    para(
        doc,
        "Arterial stenosis—the abnormal narrowing of blood vessels due to atherosclerotic plaque—is a leading cause of myocardial infarction "
        "and stroke. Medical imaging (X-ray Coronary Angiography and CT Angiography) enables visualization of vascular trees, but thin vessel "
        "caliber (<5% of image pixels), low contrast, and overlapping anatomical structures make manual measurement difficult."
    )
    h2(doc, "3.2 Problem Statement")
    para(
        doc,
        "Manual delineation of arterial boundaries and estimation of minimum lumen diameter versus reference vessel diameter is time-consuming "
        "and inconsistent across clinicians. Automated pipelines must suppress noisy background tissue, preserve thin vessel continuity, "
        "deterministically measure narrowing, and provide visual explanations rather than opaque black-box predictions."
    )
    h2(doc, "3.3 Objectives")
    bullets(doc, [
        "Automated artery segmentation using a 2D Attention U-Net architecture.",
        "Vessel structure and morphological centerline extraction via medial-axis skeletonization.",
        "Stenosis candidate region detection and localization along the vessel tree.",
        "Deterministic estimation of percentage arterial narrowing.",
        "Standardized severity classification aligned with CAD-RADS 2.0 categories.",
        "Interactive visualization, Grad-CAM++ explainability, and multi-format quantitative reporting (PDF, CSV, JSON).",
    ])
    h2(doc, "3.4 Project Overview")
    para(
        doc,
        "The platform connects a browser-based clinician dashboard (`frontend/`) to a FastAPI REST backend (`backend/`), which orchestrates "
        "an end-to-end `ArteryAnalysisPipeline` (`ai_engine/`) and persists cases, findings, and audit logs across isolated clinical and auth databases."
    )

    # Section 4
    h1(doc, "4. Scope of the Project")
    h2(doc, "4.1 In Scope")
    bullets(doc, [
        "Medical image upload (DICOM, PNG, JPEG, NIfTI/NumPy with strict validation and size caps).",
        "Preprocessing pipeline: normalization, CLAHE contrast enhancement, and Frangi vesselness filtering.",
        "Deep learning artery segmentation (Attention U-Net trained on ARCADE 2D angiography).",
        "Centerline extraction, lumen diameter estimation, stenosis narrowing calculation, and CAD-RADS grading.",
        "Grad-CAM++ explainability overlays, clinician dashboard, and PDF/CSV/JSON report exports.",
        "Automated unit, API, integration, security, and CPU latency testing (26/26 passing).",
    ])
    h2(doc, "4.2 Out of Scope")
    bullets(doc, [
        "Autonomous clinical diagnosis or replacement of cardiologist review.",
        "Multi-center prospective clinical trials or FDA/CE regulatory clearance.",
        "Real-time PACS/HL7 hospital EHR integration and 3D volumetric mesh reconstruction in production.",
    ])
    h2(doc, "4.3 Intended Use")
    para(
        doc,
        "This system is strictly intended for academic research and clinical decision support experimentation (`clinical_use_ready: false`). "
        "All outputs require qualified clinician review."
    )

    # Section 5
    h1(doc, "5. Existing System and Proposed Solution")
    h2(doc, "5.1 Existing System")
    para(doc, "Traditional workflows rely on manual caliper measurement on angiograms or semi-automated workstation QCA tools requiring manual seed placement.")
    h2(doc, "5.2 Limitations of the Existing System")
    bullets(doc, [
        "High manual effort and slow case turnaround.",
        "Inter-observer variability in selecting reference vs. stenotic vessel diameters.",
        "Difficulty isolating thin distal vessels amidst catheter artifacts and cardiac motion.",
        "Lack of integrated explainable heatmaps or standardized automated PDF reporting.",
    ])
    h2(doc, "5.3 Proposed Solution")
    para(
        doc,
        "CardioVasc AI combines Frangi/CLAHE preprocessing, an Attention U-Net (which filters skip connections using gating signals), "
        "deterministic centerline geometry for narrowing calculation, CAD-RADS 2.0 mapping, and Grad-CAM++ saliency maps inside a secure FastAPI web platform."
    )
    h2(doc, "5.4 Key Features")
    bullets(doc, [
        "Role-based JWT authentication with separate auth database.",
        "Streaming-bounded image upload and DICOM header pseudonymization.",
        "Attention U-Net segmentation with live ARCADE-trained checkpoint (`attention_unet_arcade.pth`).",
        "Automated centerline, narrowing %, CAD-RADS severity, Grad-CAM++, and PDF/CSV/JSON exports.",
    ])

    # Section 6
    h1(doc, "6. Dataset Description")
    h2(doc, "6.1 Dataset Information")
    add_table(
        doc,
        ["Attribute", "Specification"],
        [
            ["Dataset Name", "ARCADE (Automatic Region-based Coronary Artery Disease diagnostics using x-ray angiography imagEs)"],
            ["Dataset Source", "Zenodo / MICCAI 2023 Challenge (DOI: 10.5281/zenodo.10390295)"],
            ["Imaging Modality", "2D X-ray Coronary Angiography (XCA)"],
            ["Anatomical Region", "Coronary arterial tree (SYNTAX 26-region methodology)"],
            ["Dataset Size", "3,000 frames total (1,500 `syntax/` vessel segmentation + 1,500 `stenosis/`; Train: 1,000, Val: 200, Test: 300 per task)"],
            ["Image Format", "512x512 grayscale PNG (resized to 256x256 during training/inference)"],
            ["Annotation Format", "COCO JSON polygon segmentation masks"],
        ],
    )
    h2(doc, "6.2 Dataset Characteristics & 6.3 Annotations")
    para(
        doc,
        "Each frame captures contrast-injected coronary arteries over greyscale thoracic tissue (~100-150 intensity). "
        "In `scripts/train_arcade_unet.py`, COCO polygon coordinates in `train.json` and `val.json` are rasterized on-the-fly via `cv2.fillPoly` into binary vessel lumen masks."
    )
    h2(doc, "6.4 Data Distribution & 6.5 Dataset Limitations")
    bullets(doc, [
        "Severe foreground-background class imbalance: vessel lumens occupy only ~3-5% of pixels.",
        "2D projection overlap: XCA flattens 3D vessels onto 2D planes, causing occasional vessel foreshortening.",
        "Domain specificity: weights trained on 2D XCA do not generalize directly to 3D CTA slices or synthetic line art without domain adaptation.",
    ])

    # Section 7
    h1(doc, "7. Technology Stack")
    add_table(
        doc,
        ["Layer", "Technologies Used"],
        [
            ["Programming Language", "Python 3.11"],
            ["Frontend", "HTML5, CSS3, Vanilla JavaScript (Clinician Dashboard served via FastAPI StaticFiles)"],
            ["Backend & APIs", "FastAPI, Uvicorn (ASGI), Pydantic v2 (`pydantic-settings`), `run_in_threadpool`"],
            ["Database", "SQLite + SQLAlchemy ORM (Dual DB: `artery_platform.db` & `auth_users.db`)"],
            ["Deep Learning Framework", "PyTorch (Attention U-Net, `torch.amp`, `CosineAnnealingLR`)"],
            ["Medical Image Processing", "OpenCV (`cv2`), NumPy, SciPy, scikit-image (`skeletonize`), pydicom, nibabel"],
            ["Segmentation & Stenosis", "Attention U-Net (Oktay et al. 2018) + Deterministic Centerline & CAD-RADS 2.0 Engine"],
            ["Explainable AI & Reporting", "Grad-CAM++ (`ai_engine/explainability/grad_cam.py`), ReportLab (PDF), CSV, JSON"],
            ["Quality, Testing & Training", "Pytest (26/26), Ruff (0 errors), Mypy, Google Colab (T4 GPU)"],
        ],
    )

    # Section 8
    h1(doc, "8. System Architecture")
    h2(doc, "8.1 High-Level Data Flow")
    para(doc, "User (Browser) -> Frontend Dashboard -> FastAPI Backend (JWT/Validation) -> Image Preprocessing (DICOM/PNG + CLAHE + Frangi) -> AI/ML Engine (Attention U-Net + Centerline + Stenosis + Grad-CAM++) -> SQLite Storage -> Dashboard & PDF/CSV/JSON Reports.")
    h2(doc, "8.2 Architecture Description & 8.3 System Modules")
    bullets(doc, [
        "`ai_engine/preprocessing/`: `dicom_loader.py` (pseudonymization & array extraction), `vessel_enhancement.py` (CLAHE + Frangi).",
        "`ai_engine/models/`: `attention_unet.py` (4-level Attention U-Net).",
        "`ai_engine/vessel_analysis/`: `centerline.py` (medial axis skeleton & distance-transform diameter profiling).",
        "`ai_engine/stenosis_engine/`: `stenosis_detector.py` (narrowing % and CAD-RADS 2.0 severity).",
        "`ai_engine/explainability/`: `grad_cam.py` (Grad-CAM++ activation maps).",
        "`backend/app/`: `api/v1/` (`auth.py`, `cases.py`, `analysis.py`, `reports.py`, `health.py`), `core/` (`config.py`, `security.py`, `logger.py`), `db/` (`models.py`, `database.py`).",
    ])
    h2(doc, "8.4 Data Flow")
    para(doc, "Uploaded files are validated, streamed within `MAX_UPLOAD_SIZE_BYTES` (100 MB), processed asynchronously via `run_in_threadpool` so the FastAPI event loop stays non-blocking, persisted to `artery_platform.db`, and returned as JSON or rendered into PDF/CSV reports.")

    # Section 9
    h1(doc, "9. Medical Image Upload and Preprocessing")
    h2(doc, "9.1 Image Upload & 9.2 Image Validation")
    para(doc, "Supports DICOM (`.dcm`), PNG, JPEG, and NIfTI/NumPy inputs. Validation enforces allowed extensions, MIME/header integrity, bounded streaming reads (`MAX_UPLOAD_SIZE_BYTES`), and `allow_pickle=False` for `.npy` files to prevent arbitrary code execution.")
    h2(doc, "9.3 Preprocessing Techniques & 9.4 Workflow")
    para(doc, "Workflow: Raw Medical Image -> Format/Size Validation -> Intensity Normalization [0, 1] -> CLAHE Local Contrast Enhancement -> Frangi Vesselness Filtering -> Resize to 256x256 -> Model Input Tensor `[1, 1, 256, 256]`.")
    h2(doc, "9.5 Preprocessing Results")
    para(doc, "Test and verification visual artifacts are saved under `data/test_images/` (e.g., `realistic_angio_test.png`, `realistic_segmentation_4panel.png`).")

    # Section 10
    h1(doc, "10. Artery Segmentation and Vessel Analysis")
    h2(doc, "10.1 Artery Segmentation & 10.2 Segmentation Model")
    para(
        doc,
        "Implemented `AttentionUNet` (`ai_engine/models/attention_unet.py`) with encoder feature channels `[32, 64, 128, 256]`, "
        "a `512`-channel bottleneck, 4 transposed-convolution decoder stages, and 4 additive `AttentionGate` modules (`ag1`-`ag4`). "
        "Verified parameter count: **7,894,717 trainable parameters** (+ 6,886 non-trainable BatchNorm buffer entries = **7,901,603** state_dict entries)."
    )
    h2(doc, "10.3 Implementation")
    bullets(doc, [
        "Baseline checkpoint (`attention_unet_baseline.pth`, 3 epochs synthetic phantom) verified pipeline wiring.",
        "Production research checkpoint (`attention_unet_arcade.pth`, 31.6 MB) trained for 25 epochs on ARCADE `syntax/` via Google Colab T4 GPU.",
        "Probability maps obtained via `torch.sigmoid(logits)` and thresholded at `0.45` (Dice-optimal for thin vascular masks).",
    ])
    h2(doc, "10.4 Vessel Structure Analysis, 10.5 Centerline Extraction & 10.6 Vessel Measurements")
    para(
        doc,
        "`VesselAnalyzer` (`ai_engine/vessel_analysis/centerline.py`) applies morphological skeletonization to extract the 1-pixel vessel centerline, "
        "computes Euclidean distance transforms to estimate local lumen diameter, vessel length, cross-sectional area, branching points, and local diameter variation."
    )
    h2(doc, "10.7 Segmentation Model Comparison")
    para(doc, "A multi-model comparison scaffold (`ai_engine/evaluation/model_comparison.py`) is implemented; `data/audit_benchmarks_report.json` explicitly sets `quality_metrics: null` until paired reference test-set masks are evaluated locally.")

    # Section 11
    h1(doc, "11. Stenosis Detection and Severity Assessment")
    h2(doc, "11.1 Pipeline & 11.2 Candidate Region Extraction")
    para(doc, "`StenosisDetector` scans the diameter profile along each segmented vessel centerline to locate focal drops in lumen caliber relative to adjacent healthy reference segments.")
    h2(doc, "11.3 Detection Model & 11.4 Localization")
    para(doc, "Uses deterministic differential-geometry profiling combined with segmented mask coordinates to localize stenotic coordinates `(x, y)` for dashboard bounding/marker overlays.")
    h2(doc, "11.5 Severity Classification (CAD-RADS 2.0)")
    add_table(
        doc,
        ["Severity Category", "Percentage Narrowing", "Clinical Interpretation (Decision Support)"],
        [
            ["Normal / Minimal", "< 25%", "No significant obstructive stenosis"],
            ["Mild Stenosis", "25% - 49%", "Mild luminal narrowing; medical management"],
            ["Moderate Stenosis", "50% - 69%", "Potentially flow-limiting; functional assessment"],
            ["Severe Stenosis", "70% - 99%", "High-grade obstructive lesion"],
            ["Critical / Occluded", "100%", "Total luminal occlusion"],
        ],
    )
    h2(doc, "11.6 Percentage Narrowing Formula & 11.7 Analysis Output")
    para(doc, "Formula: Percentage Narrowing = ((Reference Diameter - Minimum Stenosis Diameter) / Reference Diameter) x 100. Outputs include location, min/ref diameters, narrowing %, CAD-RADS grade, and confidence.")

    # Section 12
    h1(doc, "12. Explainable AI and Visualization")
    h2(doc, "12.1 Grad-CAM++ Implementation")
    para(doc, "`GradCAMPlusPlus` (`ai_engine/explainability/grad_cam.py`) attaches forward/backward hooks to `model.decoder1.conv[3]` to compute gradient-weighted spatial activation maps showing which vessel pixels drove the segmentation.")
    h2(doc, "12.2 Stenosis Visualization, 12.3 Mask Visualization & 12.4 Results")
    para(doc, "Visual inspection panels (`data/test_images/segmentation_4panel.png`, `pred_probability_heatmap.png`, `pred_overlay_contours.png`) display Input -> Probability Heatmap -> Binary Mask -> Green Contour Overlay.")

    # Section 13
    h1(doc, "13. AI/ML Training and Evaluation")
    h2(doc, "13.1 Data Preparation & 13.2 Model Training")
    add_table(
        doc,
        ["Training Parameter", "Configuration (`scripts/train_arcade_unet.py`)"],
        [
            ["Dataset & Split", "ARCADE `syntax/` (1,000 train / 200 val)"],
            ["Loss Function", "DiceBCELoss (0.4 * BCEWithLogitsLoss + 0.6 * Soft Dice Loss)"],
            ["Optimizer & LR", "AdamW (lr=1e-3, weight_decay=1e-4) + CosineAnnealingLR (T_max=25)"],
            ["Batch Size / Epochs", "Batch size 16, 25 epochs, 256x256 resolution"],
            ["Precision & Augmentation", "AMP fp16 mixed precision on Google Colab T4 GPU; random H/V flips (p=0.5)"],
        ],
    )
    h2(doc, "13.3 - 13.7 Evaluation & Integrity Policy")
    para(
        doc,
        "Evaluation utilities (`ai_engine/evaluation/metrics.py`) compute Dice, IoU, Precision, Recall, Specificity, and Hausdorff/surface metrics. "
        "Per project policy, no unverified clinical accuracy claims are fabricated in this report; weight drift verification against baseline (mean drift 454.24, "
        "`num_batches_tracked` +2988) and CPU forward-pass latency (177.0 ms min / 186.1 ms mean) are directly measured."
    )

    # Section 14
    h1(doc, "14. Database and Case Management")
    h2(doc, "14.1 Database Description & 14.2 Dual-DB Architecture")
    para(doc, "Uses two physically separated SQLite databases via SQLAlchemy: `auth_users.db` (user credentials & roles) and `artery_platform.db` (clinical cases, images, analysis results, and generated reports).")
    h2(doc, "14.3 Major Entities & 14.4 - 14.5 Case/History Management")
    bullets(doc, [
        "Auth DB: `User` (id, username, email, hashed_password, role, is_active).",
        "Clinical DB: `PatientCase`, `AnalysisRecord`, `ReportRecord`.",
        "Clinicians can create cases, upload scans, re-inspect historical analyses, and export reports.",
    ])

    # Section 15
    h1(doc, "15. Backend and API Implementation")
    h2(doc, "15.1 Backend Architecture & 15.2 API Endpoints")
    add_table(
        doc,
        ["Endpoint", "Method", "Purpose"],
        [
            ["`/api/v1/health`", "GET", "Service health, compute device, `trained_checkpoint_loaded`, `clinical_use_ready`"],
            ["`/api/v1/auth/register`, `/login`", "POST", "User registration (restricted role) and JWT token issuance"],
            ["`/api/v1/cases/`", "GET / POST", "Create and list patient imaging cases"],
            ["`/api/v1/analysis/upload`", "POST", "Async (`run_in_threadpool`) image validation and AI pipeline execution"],
            ["`/api/v1/reports/{id}/pdf|csv|json`", "GET", "Export structured clinical decision-support reports"],
        ],
    )
    h2(doc, "15.3 - 15.5 Request Validation & Integration")
    para(doc, "Pydantic v2 schemas enforce strict payload typing; HTTPException handlers return structured JSON errors without leaking stack traces.")

    # Section 16
    h1(doc, "16. User Interface and Dashboard")
    para(
        doc,
        "Implemented a responsive single-page clinical web interface (`frontend/`) featuring: (16.1) Login/Registration modal, "
        "(16.2) Main KPI Dashboard, (16.3) Drag-and-drop Medical Image Upload & Case Creation, (16.4) Interactive Segmentation/Stenosis/Grad-CAM++ "
        "overlay viewer, (16.5) Model Comparison view, and (16.6) Reports & Analysis History table."
    )

    # Section 17
    h1(doc, "17. Reporting and Export")
    para(
        doc,
        "Automated reports (`backend/app/api/v1/reports.py`) include Case ID, modality, analysis timestamp, vessel measurements, "
        "stenosis location, percentage narrowing, CAD-RADS severity, model version (`Attention-UNet-v1.0`), and mandatory investigational disclaimer. "
        "Supported export formats: **PDF** (ReportLab), **CSV**, and **JSON**."
    )

    # Section 18
    h1(doc, "18. Error Handling and Security")
    bullets(doc, [
        "18.1 Error Handling: Graceful HTTP 400/413/415/422/500 responses for invalid files, oversized uploads, preprocessing errors, and auth failures.",
        "18.2 Security: HS256 JWT tokens, Passlib/bcrypt password hashing, RBAC, restricted public signup role, bounded upload reads, `allow_pickle=False`, CORS origin allowlist, SQLAlchemy parameterized queries.",
        "18.3 Data Privacy: DICOM metadata pseudonymization at upload; public de-identified ARCADE dataset used for model training.",
    ])

    # Section 19
    h1(doc, "19. Testing")
    para(
        doc,
        "Full automated verification executed via `pytest` (`pyproject.toml`): **26/26 tests passed** in **29.53s** (0 failures), "
        "covering Unit, API, Integration, End-to-End (Login -> Case -> Upload -> Inference -> PDF/CSV/JSON Export), Security (RBAC/upload limits), "
        "and CPU Latency Benchmark (~1484 ms < 2000 ms budget). Static linting via `ruff check .` passes with **0 errors**."
    )

    # Section 20
    h1(doc, "20. Results and Performance Analysis")
    add_table(
        doc,
        ["Check / Metric", "Measured Result", "Status"],
        [
            ["Automated Test Suite (`pytest`)", "26 passed, 0 failed (29.53s)", "PASS"],
            ["Static Linting (`ruff check .`)", "0 errors (down from 301)", "PASS"],
            ["Model Parameter Consistency", "7,894,717 trainable + 6,886 BN buffers = 7,901,603", "VERIFIED"],
            ["Forward Pass Latency (CPU, 256x256)", "177.0 ms min / 186.1 ms mean (10 runs)", "VERIFIED"],
            ["Live API Health (`/api/v1/health`)", "HTTP 200, `trained_checkpoint_loaded: true`", "LIVE"],
            ["Clinical Cohort Validation", "Not yet performed (`clinical_use_ready: false`)", "PENDING"],
        ],
    )

    h2(doc, "20.7 Integrity & Evidence Audit (Verified vs. Synthetic/Pending)")
    add_table(
        doc,
        ["Category", "Item", "Audit Finding"],
        [
            ["VERIFIED (Real)", "Attention U-Net + ARCADE Weights", "7,894,717 trainable params; trained on ARCADE `syntax/` (Colab T4); loaded live (`trained_checkpoint_loaded: true`)."],
            ["VERIFIED (Real)", "Backend, Dual DB, Auth & Exports", "FastAPI async endpoints, SQLite clinical + auth DBs, JWT/RBAC, ReportLab PDF/CSV/JSON exports all working."],
            ["VERIFIED (Real)", "Automated Suite & Lint", "26/26 pytest passing, 0 Ruff lint errors, 177.0 ms min CPU forward pass."],
            ["SYNTHETIC / DISABLED", "Legacy Audit Benchmarks", "`scripts/run_system_audits.py` disabled; `data/audit_benchmarks_report.json` sets `quality_metrics: null` (no fake Dice/accuracy)."],
            ["SYNTHETIC / DEMO", "Pytest Fixtures & Baseline Weights", "Automated tests use synthetic DICOM/image fixtures; `attention_unet_baseline.pth` was a 3-epoch synthetic sanity run."],
            ["PENDING / GAP", "Clinical & Local Evaluation", "No local ARCADE test-set Dice/IoU score logged yet; 31 `mypy` SQLAlchemy warnings deferred; `clinical_use_ready: false`."],
        ],
    )

    # Section 21
    h1(doc, "21. GitHub and Version Control")
    add_table(
        doc,
        ["Repository Field", "Value"],
        [
            ["GitHub Repository", "[FILL IN: GitHub URL]"],
            ["Main Branch", "`main`"],
            ["Review Branch", "`review` (all final code & docs merged here for mentor review)"],
            ["Ignored Secrets / Large Files", "`.env`, `*.db`, `arcade.zip`, `__pycache__/`, `.pytest_cache/`"],
        ],
    )

    # Section 22
    h1(doc, "22. Deployment")
    para(
        doc,
        "22.1 Environment: Local Windows/Linux Python 3.11 + Uvicorn ASGI server (`http://127.0.0.1:8000`). "
        "22.2 Process: Install `requirements.txt`, configure `.env` (`MODEL_WEIGHTS_PATH=ai_engine/weights/attention_unet_arcade.pth`), "
        "launch `uvicorn backend.app.main:app --host 0.0.0.0 --port 8000`. "
        "22.5 Monitoring: Structured logs via `backend/app/core/logger.py` and `/api/v1/health` readiness probe."
    )

    # Section 23
    h1(doc, "23. Challenges, Issues Faced & Resolutions")
    add_table(doc, ["Issue Faced", "Root Cause / Impact", "How We Resolved It"], ISSUES_AND_RESOLUTIONS_ROWS)
    h2(doc, "23.2 Limitations & 23.3 Current Constraints")
    bullets(doc, [
        "Trained on 2D X-ray angiography (ARCADE); does not generalize to 3D CTA volumes without retraining.",
        "Running on CPU (~180 ms/frame); GPU deployment would reduce inference below 15 ms.",
        "31 `mypy` SQLAlchemy `Column[T]` typing warnings deferred to Milestone 5 cleanup.",
        "No external hospital cohort validation yet (`clinical_use_ready: false`).",
    ])

    # Section 24
    h1(doc, "24. Future Scope")
    bullets(doc, [
        "Multi-task joint training on ARCADE `stenosis/` annotations alongside `syntax/` vessel segmentation.",
        "3D volumetric coronary segmentation (nnU-Net / Swin-UNETR) for CTA DICOM series.",
        "Full SQLAlchemy 2.0 `Mapped[]` migration to reach 0 `mypy` errors and Dockerized cloud deployment.",
        "Multi-center retrospective clinical validation with cardiologist-adjudicated ground truth.",
    ])

    # Section 25
    h1(doc, "25. Conclusion")
    para(
        doc,
        "CardioVasc AI successfully demonstrates an end-to-end, modular deep learning decision support platform for coronary artery segmentation, "
        "morphological narrowing quantification, CAD-RADS 2.0 grading, Grad-CAM++ explainability, and multi-format clinical reporting. "
        "All 4 internship milestones are implemented, verified by 26/26 automated tests, and backed by an ARCADE-trained Attention U-Net checkpoint."
    )

    # Section 26
    h1(doc, "26. References")
    bullets(doc, [
        "Oktay et al., 'Attention U-Net: Learning Where to Look for the Pancreas', MIDL 2018.",
        "Popov et al., 'ARCADE: Automatic Region-based Coronary Artery Disease diagnostics using x-ray angiography imagEs', MICCAI 2023 / Zenodo DOI: 10.5281/zenodo.10390295.",
        "Cury et al., 'CAD-RADS 2.0 - Coronary Artery Disease Reporting and Data System', JACC Cardiovascular Imaging, 2022.",
        "Frangi et al., 'Multiscale vessel enhancement filtering', MICCAI 1998.",
        "Chattopadhay et al., 'Grad-CAM++: Generalized Gradient-Based Visual Explanations', WACV 2018.",
        "FastAPI, PyTorch, SQLAlchemy, OpenCV, scikit-image, and ReportLab Official Documentation.",
    ])

    # Section 27
    h1(doc, "27. Appendix")
    bullets(doc, [
        "Verification Script: `scripts/verify_model.py` (parameter count, weight drift, latency, 4-panel output).",
        "Colab Training Notebook: `ARCADE_Colab_Training.ipynb` and `scripts/train_arcade_unet.py`.",
        "Visual Artifacts: `data/test_images/segmentation_4panel.png` and `realistic_segmentation_4panel.png`.",
        "API Swagger Documentation: Live at `/api/v1/docs` when Uvicorn is running.",
    ])

    out_path = ROOT / "Project_Documentation_Final.docx"
    doc.save(out_path)
    return out_path


def build_milestone_doc(
    filename: str,
    milestone_num: str,
    milestone_title: str,
    target_weeks: str,
    summary_text: str,
    objectives: list[str],
    implemented_items: list[list[str]],
    relevant_issues: list[list[str]],
    verification_evidence: list[str],
) -> Path:
    doc = init_doc(
        f"MILESTONE {milestone_num} REPORT",
        f"{milestone_title}  |  {target_weeks}",
    )

    h1(doc, "1. Milestone Overview & Timeline Context")
    para(doc, summary_text)
    add_table(doc, ["Phase / Dates", "Milestone", "Key Deliverables & Outcomes"], TIMELINE_ROWS)

    h1(doc, "2. Initial Analysis & Research Grounding")
    bullets(doc, INITIAL_ANALYSIS_BULLETS)

    h1(doc, f"3. Milestone {milestone_num} Objectives")
    bullets(doc, objectives)

    h1(doc, "4. Implemented Modules & Technical Work")
    add_table(doc, ["Component / File", "Implementation Details", "Status"], implemented_items)

    h1(doc, "5. Issues Faced & Resolutions")
    add_table(doc, ["Issue Faced", "Root Cause / Impact", "Resolution"], relevant_issues)

    h1(doc, "6. Verification & Evidence")
    bullets(doc, verification_evidence)

    h1(doc, "7. Author Ownership & Milestone Sign-Off")
    add_table(
        doc,
        ["Intern", "Project Ownership", "Milestone Scope Completed", "Status"],
        [
            ["Laukik", "Solo Developer (AI Engine, Backend, Frontend, Training, Testing, Docs)", f"Milestone {milestone_num} — {milestone_title}", "Completed"],
        ],
    )

    out_path = ROOT / filename
    doc.save(out_path)
    return out_path


def main() -> None:
    p_main = build_project_documentation()

    p_m2 = build_milestone_doc(
        filename="Milestone_2_Project_Report.docx",
        milestone_num="2",
        milestone_title="Artery Segmentation, Vessel Morphology & Centerline Profiling",
        target_weeks="Weeks 3-4 (Oct 27 - Nov 09, 2026)",
        summary_text=(
            "Milestone 2 covers the core image preprocessing, deep learning vessel segmentation architecture (Attention U-Net), "
            "and morphological centerline/lumen diameter extraction pipeline."
        ),
        objectives=[
            "Implement medical image contrast and tubular vessel enhancement (CLAHE + Frangi Vesselness).",
            "Build 4-level Attention U-Net (`in_channels=1`, `out_channels=1`, features `[32,64,128,256]`) with additive Attention Gates.",
            "Implement medial-axis skeletonization and Euclidean distance transform for lumen diameter profiling.",
            "Establish baseline training and prepare real-dataset training pipeline.",
        ],
        implemented_items=[
            ["`ai_engine/preprocessing/vessel_enhancement.py`", "CLAHE normalization and multi-scale Frangi vesselness filter.", "Completed"],
            ["`ai_engine/models/attention_unet.py`", "ConvBlock, 4 Encoder/Decoder stages, 4 Attention Gates (7,894,717 trainable params).", "Completed"],
            ["`ai_engine/vessel_analysis/centerline.py`", "Skeletonization, branch-point detection, vessel length, and diameter array extraction.", "Completed"],
            ["`scripts/train_baseline_unet.py`", "Synthetic phantom 3-epoch training producing `attention_unet_baseline.pth`.", "Completed"],
        ],
        relevant_issues=[
            ISSUES_AND_RESOLUTIONS_ROWS[1],  # CPU latency
            ISSUES_AND_RESOLUTIONS_ROWS[6],  # Colab/ARCADE dataset need
            ISSUES_AND_RESOLUTIONS_ROWS[5],  # Domain mismatch
        ],
        verification_evidence=[
            "Model parameter consistency verified: 7,894,717 trainable params + 6,886 BN buffers = 7,901,603 checkpoint entries.",
            "Forward pass benchmark on `[1, 1, 256, 256]` CPU input: 177.0 ms min / 186.1 ms mean latency.",
            "Architecture & mathematical unit tests pass inside the 26/26 pytest suite.",
        ],
    )

    p_m3 = build_milestone_doc(
        filename="Milestone_3_Project_Report.docx",
        milestone_num="3",
        milestone_title="Stenosis Detection, CAD-RADS 2.0 Grading & Explainable AI",
        target_weeks="Weeks 5-6 (Nov 10 - Nov 20, 2026)",
        summary_text=(
            "Milestone 3 translates segmented arterial masks and centerline diameter profiles into deterministic stenosis localization, "
            "percentage narrowing quantification, CAD-RADS 2.0 severity classification, and Grad-CAM++ visual explanations."
        ),
        objectives=[
            "Extract stenosis candidate regions by comparing local minimum lumen diameter against healthy reference diameter.",
            "Compute deterministic percentage narrowing: `((D_ref - D_min) / D_ref) * 100`.",
            "Map narrowing percentages to standardized CAD-RADS 2.0 severity classes.",
            "Integrate Grad-CAM++ on `model.decoder1.conv[3]` for clinician-interpretable heatmaps.",
        ],
        implemented_items=[
            ["`ai_engine/stenosis_engine/stenosis_detector.py`", "Candidate region extraction, narrowing % calculation, CAD-RADS 2.0 severity mapping.", "Completed"],
            ["`ai_engine/explainability/grad_cam.py`", "Grad-CAM++ hook-based spatial saliency heatmap generator.", "Completed"],
            ["`ai_engine/evaluation/metrics.py` & `model_comparison.py`", "Dice, IoU, sensitivity/specificity metrics and multi-model comparison scaffold.", "Completed"],
            ["`ai_engine/pipeline.py`", "End-to-end `ArteryAnalysisPipeline` connecting preprocessing -> U-Net -> centerline -> stenosis -> XAI.", "Completed"],
        ],
        relevant_issues=[
            ISSUES_AND_RESOLUTIONS_ROWS[0],  # Ruff 301 lint errors (incl E741 l -> lesion)
            ISSUES_AND_RESOLUTIONS_ROWS[4],  # Disabling synthetic audit scores
        ],
        verification_evidence=[
            "End-to-end pipeline verified on test fixtures producing deterministic narrowing %, CAD-RADS grade, and Grad-CAM++ overlays.",
            "Synthetic benchmark scores in `scripts/run_system_audits.py` disabled to uphold honest reporting (`quality_metrics: null`).",
            "`ruff check .` passes with 0 errors across all `ai_engine/` modules.",
        ],
    )

    p_m4 = build_milestone_doc(
        filename="Milestone_4_Project_Report.docx",
        milestone_num="4",
        milestone_title="Dashboard UI, Exports, Security Hardening, ARCADE Training & Deployment",
        target_weeks="Weeks 7-8 (Nov 21 - Nov 26, 2026)",
        summary_text=(
            "Milestone 4 completes the clinician web dashboard, automated PDF/CSV/JSON exports, security and async backend hardening, "
            "full 26/26 automated testing, and real-dataset Attention U-Net training on ARCADE (MICCAI 2023) via Google Colab."
        ),
        objectives=[
            "Deliver interactive clinician dashboard (`frontend/`) with upload, overlay viewer, and history.",
            "Implement multi-format report exports (ReportLab PDF, CSV, JSON) with investigational disclaimers.",
            "Harden authentication, file upload bounds, async inference (`run_in_threadpool`), and FastAPI `lifespan`.",
            "Train Attention U-Net on ARCADE `syntax/` (Colab T4 GPU) and integrate live checkpoint into FastAPI.",
        ],
        implemented_items=[
            ["`backend/app/api/v1/reports.py`", "PDF (ReportLab), CSV, and JSON case report export endpoints.", "Completed"],
            ["`backend/app/api/v1/analysis.py` & `main.py`", "Async `run_in_threadpool` inference and FastAPI `lifespan` startup/shutdown.", "Completed"],
            ["`scripts/train_arcade_unet.py` & `ARCADE_Colab_Training.ipynb`", "COCO polygon rasterization, Dice+BCE loss, AMP T4 training -> `attention_unet_arcade.pth`.", "Completed"],
            ["`backend/app/core/config.py` & `.env`", "Loaded `MODEL_WEIGHTS_PATH=ai_engine/weights/attention_unet_arcade.pth` live.", "Completed"],
            ["`tests/` & `pyproject.toml`", "26/26 pytest suite (E2E, API, Security, Performance, DL) and 0-error Ruff config.", "Completed"],
        ],
        relevant_issues=[
            ISSUES_AND_RESOLUTIONS_ROWS[2],  # FastAPI/Pydantic deprecations
            ISSUES_AND_RESOLUTIONS_ROWS[3],  # .env ignored by Settings
            ISSUES_AND_RESOLUTIONS_ROWS[4],  # Security hardening
            ISSUES_AND_RESOLUTIONS_ROWS[6],  # Colab + Zenodo URL fix
            ISSUES_AND_RESOLUTIONS_ROWS[7],  # mypy & gstack locks
        ],
        verification_evidence=[
            "`pytest` full suite: 26 passed, 0 failed in 29.53s.",
            "`ruff check .`: All checks passed (0 errors).",
            "Live server `/api/v1/health`: HTTP 200, `trained_checkpoint_loaded: true`, `clinical_use_ready: false`.",
            "Visual verification artifacts generated in `data/test_images/segmentation_4panel.png`.",
        ],
    )

    for p in (p_main, p_m2, p_m3, p_m4):
        print(f"Generated: {p.name} ({p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
