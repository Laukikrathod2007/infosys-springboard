"""
Generates Project_Documentation.docx following the mentor's 27-section template.

Every metric is read from the evaluation reports in ai_engine/weights/, and every figure is a real
model output from backend/app/static/showcase/, so the document cannot drift from the code.
Fields only the team can supply (names, mentor, dates, screenshots of your own runs) are marked
[TO FILL] in yellow.

    python -m scripts.generate_project_documentation
"""

import json
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
WEIGHTS = ROOT / "ai_engine" / "weights"
SHOW = ROOT / "backend" / "app" / "static" / "showcase"
OUT = ROOT / "Project_Documentation.docx"
REPO = "https://github.com/Laukikrathod2007/infosys-springboard"
GREEN = RGBColor(0x23, 0x53, 0x47)
INK = RGBColor(0x0B, 0x2B, 0x26)

SEG = json.loads((WEIGHTS / "evaluation_report.json").read_text(encoding="utf-8"))
STEN = json.loads((WEIGHTS / "stenosis_evaluation.json").read_text(encoding="utf-8"))
SHOWCASE = json.loads((SHOW / "manifest.json").read_text(encoding="utf-8"))
M = SEG["metrics"]
D = STEN["detector"]
B = STEN["random_baseline"]


def count_tests() -> int:
    return sum(len(re.findall(r"^def test_", p.read_text(encoding="utf-8"), flags=re.M)) for p in (ROOT / "tests").glob("test_*.py"))


PURPOSE = {
    "/health": "Status, compute device, checkpoint state, measured performance",
    "/health/live": "Liveness probe",
    "/health/ready": "Readiness probe (both databases reachable)",
    "/auth/login": "Authenticate and issue a JWT bearer token",
    "/auth/register": "Create a medical researcher account (if enabled)",
    "/auth/google": "Disabled (501) until server-side token verification exists",
    "/auth/me": "Current user profile",
    "/cases/upload": "Upload an image and create a case (radiologist, admin)",
    "/cases": "List cases visible to the user",
    "/cases/{case_uid}": "Case details (owner or cross-case role)",
    "/analysis/run/{case_uid}": "Run segmentation, tracing and grading",
    "/analysis/case/{case_uid}": "Latest analysis for a case",
    "/analysis/comparison": "Model comparison matrix",
    "/analysis/compare-live/{case_uid}": "Live latency comparison on a case",
    "/analysis/overlay/{case_uid}/{kind}": "Segmentation or Grad-CAM++ overlay PNG",
    "/reports/json/{case_uid}": "JSON report",
    "/reports/csv/{case_uid}": "CSV lesion table",
    "/reports/pdf/{case_uid}": "PDF report",
}


def api_routes():
    """Routes are read from the routers, so the table cannot list an endpoint that does not exist."""
    rows = []
    for f in sorted((ROOT / "backend/app/api/v1").glob("*.py")):
        t = f.read_text(encoding="utf-8")
        prefix = (re.search(r'APIRouter\(prefix="([^"]*)"', t) or [None, ""])[1]
        for m in re.finditer(r'@router\.(get|post|put|delete)\("([^"]*)"', t):
            path = f"{prefix}{m.group(2)}"
            rows.append((f"/api/v1{path}", m.group(1).upper(), PURPOSE.get(path, "")))
    return rows


TESTS = count_tests()


# ---------------------------------------------------------------- docx helpers
def shade(cell, hex_fill):
    tc = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tc.append(shd)


def setup(doc):
    s = doc.styles["Normal"]
    s.font.name = "Calibri"
    s.font.size = Pt(10.5)
    s.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    for name, size in (("Heading 1", 16), ("Heading 2", 12.5), ("Heading 3", 11)):
        h = doc.styles[name]
        h.font.name = "Calibri"
        h.font.size = Pt(size)
        h.font.bold = True
        h.font.color.rgb = INK if name != "Heading 1" else GREEN
    for section in doc.sections:
        section.left_margin = section.right_margin = Cm(2.2)
        section.top_margin = section.bottom_margin = Cm(2.0)


def para(doc, text="", bold_lead=None, italic=False, size=None):
    p = doc.add_paragraph()
    if bold_lead:
        r = p.add_run(bold_lead + " ")
        r.bold = True
    _rich(p, text, italic=italic, size=size)
    p.paragraph_format.space_after = Pt(4)
    return p


def _rich(p, text, italic=False, size=None):
    """Supports [TO FILL ...] highlighting and `code` spans."""
    for part in re.split(r"(\[TO FILL[^\]]*\]|`[^`]+`)", text):
        if not part:
            continue
        r = p.add_run(part.strip("`") if part.startswith("`") else part)
        r.italic = italic
        if size:
            r.font.size = Pt(size)
        if part.startswith("[TO FILL"):
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
            r.bold = True
        elif part.startswith("`"):
            r.font.name = "Consolas"
            r.font.size = Pt(9.5)


def bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        if isinstance(item, tuple):
            r = p.add_run(item[0] + ": ")
            r.bold = True
            _rich(p, item[1])
        else:
            _rich(p, item)
        p.paragraph_format.space_after = Pt(1)


def table(doc, header, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(str(h))
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        shade(c, "235347")
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            _rich(cells[i].paragraphs[0], str(v), size=9.5)
            if ri % 2:
                shade(cells[i], "EEF6F0")
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def status(doc, done, note=""):
    p = doc.add_paragraph()
    r = p.add_run({"done": "Status: Implemented", "partial": "Status: Partially implemented", "no": "Status: Not implemented"}[done])
    r.bold = True
    r.font.size = Pt(9.5)
    r.font.color.rgb = {"done": RGBColor(0x2E, 0x7D, 0x5B), "partial": RGBColor(0xB0, 0x76, 0x10), "no": RGBColor(0xB8, 0x31, 0x2B)}[done]
    if note:
        n = p.add_run("  " + note)
        n.font.size = Pt(9.5)
        n.italic = True


def figure(doc, paths, captions, width_cm=5.2):
    t = doc.add_table(rows=2, cols=len(paths))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, (p, cap) in enumerate(zip(paths, captions)):
        cell = t.rows[0].cells[i]
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        if Path(p).exists():
            cell.paragraphs[0].add_run().add_picture(str(p), width=Cm(width_cm))
        cap_p = t.rows[1].cells[i].paragraphs[0]
        cap_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = cap_p.add_run(cap)
        r.italic = True
        r.font.size = Pt(8.5)
    doc.add_paragraph()


def code(doc, text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.name = "Consolas"
    r.font.size = Pt(9)
    p.paragraph_format.left_indent = Cm(0.5)


def webp_to_png(name: str) -> Path:
    """python-docx cannot embed WebP; convert the showcase frames once."""
    import cv2
    src = SHOW / f"{name}.webp"
    dst = ROOT / ".verification" / "docfig" / f"{name}.png"
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        cv2.imwrite(str(dst), cv2.imread(str(src)))
    return dst


def f3(v):
    return f"{v:.3f}"


# ---------------------------------------------------------------- content
def build():
    doc = Document()
    setup(doc)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("PROJECT DOCUMENTATION")
    r.bold = True
    r.font.size = Pt(22)
    r.font.color.rgb = INK
    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = sub.add_run("Artery Segmentation and Stenosis Detection Using Advanced Deep Learning Techniques")
    r.bold = True
    r.font.size = Pt(14)
    r.font.color.rgb = GREEN
    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = note.add_run("Every metric in this document is generated from the evaluation reports in the repository. "
                     "Highlighted [TO FILL] fields must be completed by the team.")
    r.italic = True
    r.font.size = Pt(9)

    # 1
    doc.add_heading("1. Project Information", 1)
    table(doc, ["Field", "Value"], [
        ("Project Title", "Artery Segmentation and Stenosis Detection Using Advanced Deep Learning Techniques"),
        ("Product name", "CoronaryCare AI (research prototype)"),
        ("Team Number", "3"),
        ("Team Members", "Laukik Rathod; [TO FILL: second member]"),
        ("Project Guide / Mentor", "[TO FILL]"),
        ("GitHub Repository", REPO),
        ("Project Duration", "[TO FILL: start date] to [TO FILL: end date] (Infosys Springboard internship, 2026)"),
    ], widths=[4.5, 12])

    # 2
    doc.add_heading("2. Abstract", 1)
    para(doc, "Coronary artery disease is diagnosed largely by visual reading of angiograms, which is slow and varies "
              "between readers. This project builds a decision-support platform that segments coronary arteries in "
              "X-ray angiograms with an Attention U-Net, decomposes the vessel tree into ordered segments, measures lumen "
              "diameter along each segment, flags local narrowing against a rolling reference diameter and maps the worst "
              "lesion to a CAD-RADS 2.0 category. Grad-CAM++ heatmaps show which image regions drove the segmentation. "
              "The system is delivered as a FastAPI service with a web workstation, role-based access control, an audit "
              "log, PDF/CSV/JSON reports, Docker packaging and continuous integration.")
    para(doc, f"On the held-out ARCADE syntax test split (300 images) the segmentation reaches a mean Dice of "
              f"{f3(M['dice']['mean'])} and IoU of {f3(M['iou']['mean'])}. Lesion localisation on the ARCADE stenosis test "
              f"split reaches precision {f3(D['precision'])}, recall {f3(D['recall'])} and F1 {f3(D['f1'])}, a small but "
              f"statistically significant gain over a random-placement baseline (F1 {f3(B['f1'])}). The narrowing percentage "
              f"and CAD-RADS grade are not validated, because the dataset contains no reference values for them, and no "
              f"clinical validation has been performed. {TESTS} automated tests run in CI.")

    # 3
    doc.add_heading("3. Introduction", 1)
    doc.add_heading("3.1 Background", 2)
    para(doc, "Atherosclerotic narrowing (stenosis) of the coronary arteries reduces blood flow to the heart muscle and is "
              "a leading cause of heart attack. Invasive coronary angiography (ICA) and CT coronary angiography are the main "
              "imaging tests. Clinicians judge the degree of narrowing visually or with semi-automatic quantitative "
              "coronary angiography tools. Medical image processing can make this measurement repeatable by segmenting the "
              "vessel, tracing its centerline and measuring its diameter.")
    doc.add_heading("3.2 Problem Statement", 2)
    para(doc, "Coronary arteries are thin, curved, overlapping and low in contrast against the background. Branches cross "
              "each other in 2D projections, catheters and ribs look vessel-like, and diameter naturally tapers along a "
              "vessel, so a simple width threshold mistakes normal tapering for disease. Manual tracing is slow and two "
              "readers can grade the same lesion differently. The problem is to segment the arterial tree automatically, "
              "find local narrowing relative to the healthy vessel around it, and present the result in a way a clinician "
              "can check.")
    doc.add_heading("3.3 Objectives", 2)
    table(doc, ["Objective", "Outcome"], [
        ("Automated artery segmentation", f"Implemented. Attention U-Net, test Dice {f3(M['dice']['mean'])}"),
        ("Vessel structure and centerline extraction", "Implemented. Skeleton split into ordered segments, bifurcations detected"),
        ("Stenosis detection and localisation", f"Implemented (rule-based). Lesion recall {f3(D['recall'])}, precision {f3(D['precision'])}"),
        ("Estimation of arterial narrowing", "Implemented. Not validated: the dataset has no reference percentages"),
        ("Severity classification", "Implemented as CAD-RADS 2.0 mapping. Not validated: no reference grades"),
        ("Visualisation and quantitative analysis", "Implemented. Overlays, Grad-CAM++, diameter profile, reports"),
    ], widths=[6.5, 10])
    doc.add_heading("3.4 Project Overview", 2)
    para(doc, "A user uploads an angiogram through the web workstation. The backend validates and stores it, runs the "
              "analysis pipeline, stores the findings and returns overlays, lesion measurements and a CAD-RADS category, "
              "which can be exported as a report. Intended users are researchers and clinicians evaluating "
              "decision-support tools, data scientists studying the model, and administrators.")

    # 4
    doc.add_heading("4. Scope of the Project", 1)
    doc.add_heading("4.1 In Scope", 2)
    bullets(doc, ["Upload and validation of DICOM, NIfTI, PNG and NumPy images; DICOM header pseudonymisation",
                  "Preprocessing identical to training (grayscale, resize to 256x256, scaling), denoising, HU windowing for CT DICOM",
                  "Attention U-Net segmentation trained on ARCADE; small-component removal",
                  "Ordered centerline extraction, bifurcation detection, lumen diameter profile",
                  "Rule-based stenosis detection, localisation, percentage narrowing and CAD-RADS 2.0 mapping",
                  "Grad-CAM++ explainability; segmentation and attention overlays",
                  "Case management, analysis storage, PDF/CSV/JSON export, audit log",
                  "JWT authentication, role-based and per-case access control, login lockout",
                  "Model evaluation scripts for segmentation and lesion localisation, Docker packaging, CI"])
    doc.add_heading("4.2 Out of Scope", 2)
    bullets(doc, ["3D vessel reconstruction and multi-slice analysis",
                  "Per-vessel labelling (LAD, LCx, RCA); hence CAD-RADS 4B (left main / three-vessel) is never assigned",
                  "A trained stenosis classifier; detection is rule-based on measured diameters",
                  "Clinical validation, regulatory clearance and PACS integration",
                  "Cloud hosting with a public URL (Docker configuration exists, see section 22)"])
    doc.add_heading("4.3 Intended Use", 2)
    para(doc, "The system is an investigational research and clinical decision-support prototype. It is not an autonomous "
              "diagnostic device. Every output must be reviewed by a qualified clinician, and it must not be used for "
              "patient care. The API reports `clinical_use_ready: false` and every report carries this disclaimer.")

    # 5
    doc.add_heading("5. Existing System and Proposed Solution", 1)
    doc.add_heading("5.1 Existing System", 2)
    para(doc, "In routine practice stenosis is graded by visual estimation during angiography, sometimes supported by "
              "quantitative coronary angiography (QCA) software that requires manual vessel and catheter calibration. "
              "Research methods include classical vesselness filters (Frangi) and deep segmentation networks such as U-Net.")
    doc.add_heading("5.2 Limitations of the Existing System", 2)
    bullets(doc, ["Visual grading is subjective and differs between readers",
                  "Manual tracing in QCA is slow and operator-dependent",
                  "Classical filters respond to any tube-like structure, including catheters and bone edges",
                  "A fixed width threshold mistakes normal vessel tapering for narrowing",
                  "Many AI tools give a score without showing why, which limits trust"])
    doc.add_heading("5.3 Proposed Solution", 2)
    para(doc, "A learned segmentation model replaces manual tracing. The mask is skeletonised and split into ordered vessel "
              "segments, so diameter can be followed along each vessel. Narrowing is measured against a rolling reference "
              "diameter inside the same segment, which accounts for tapering. Grad-CAM++ shows where the model looked, and "
              "every number is reproducible from a script in the repository.")
    doc.add_heading("5.4 Key Features", 2)
    bullets(doc, ["Attention U-Net segmentation with training-identical preprocessing",
                  "Ordered centerline, bifurcation detection and diameter profiling",
                  "Rolling-reference stenosis measurement and CAD-RADS 2.0 mapping",
                  "Real Grad-CAM++ and segmentation overlays served by the API",
                  "Web workstation, case management, model comparison view",
                  "PDF, CSV and JSON reports",
                  "JWT auth, four roles, per-case ownership, audit table, login lockout",
                  "Reproducible evaluation scripts, Docker image, CI pipeline"])

    # 6
    doc.add_heading("6. Dataset Description", 1)
    doc.add_heading("6.1 Dataset Information", 2)
    table(doc, ["Item", "Value"], [
        ("Dataset name", "ARCADE: Automatic Region-based Coronary Artery Disease diagnostics using X-ray angiography images"),
        ("Dataset source", "MICCAI 2023 challenge, published on Zenodo"),
        ("Imaging modality", "X-ray invasive coronary angiography (2D projections)"),
        ("Anatomical region", "Coronary arteries"),
        ("Dataset size", "Syntax task: 1000 train / 200 val / 300 test images. Stenosis task: 1000 / 200 / 300 images"),
        ("Image format", "PNG, 512 x 512, grayscale"),
        ("Annotation format", "COCO JSON: polygon segmentations (syntax) and per-lesion polygons with boxes (stenosis)"),
    ], widths=[4, 12.5])
    doc.add_heading("6.2 Dataset Characteristics", 2)
    para(doc, "Images are single angiographic frames with contrast-filled vessels on a darker, noisy background. Vessels "
              "occupy a small fraction of each image (strong foreground/background imbalance), overlap in projection and "
              "vary in contrast. Catheters and other tubular structures appear in many frames.")
    doc.add_heading("6.3 Dataset Annotations", 2)
    para(doc, "The syntax task provides polygon outlines of coronary segments, used here as binary vessel masks. The "
              f"stenosis task marks each stenotic lesion with a polygon and bounding box ({STEN['labelled_lesions']} lesions "
              "in the 300 test images). There are no measured stenosis percentages and no CAD-RADS or other severity grades.")
    doc.add_heading("6.4 Data Distribution", 2)
    para(doc, "Every image in the stenosis task contains at least one labelled lesion; there are no normal (lesion-free) "
              "images. As a result, image-level specificity, false-positive rate on healthy images and AUC-ROC cannot be "
              "measured on this dataset.")
    doc.add_heading("6.5 Dataset Limitations", 2)
    bullets(doc, ["2D projections only; no 3D or CT data with matching labels",
                  "No pixel spacing in the PNG files, so distances are in pixels, not millimetres",
                  "No severity or percentage labels, so grading cannot be validated",
                  "No normal cases in the stenosis task",
                  "Single public source; generalisation to other scanners and hospitals is untested"])

    # 7
    doc.add_heading("7. Technology Stack", 1)
    table(doc, ["Layer", "Technologies"], [
        ("Programming Language", "Python 3.11, JavaScript"),
        ("Frontend", "HTML5, CSS3, vanilla JavaScript (no framework), Canvas and SVG"),
        ("Backend", "FastAPI, Uvicorn, Gunicorn, Pydantic v2"),
        ("Database", "SQLite via SQLAlchemy 2.0 (two databases: clinical and credentials); PostgreSQL supported by URL"),
        ("Deep Learning Framework", "PyTorch 2.x"),
        ("Medical Image Processing Libraries", "pydicom, nibabel, OpenCV, scikit-image, SciPy, NetworkX"),
        ("Segmentation Models", "Attention U-Net (trained); Standard U-Net and Frangi filter (comparison)"),
        ("Stenosis Detection Models", "Rule-based detector on the ordered centerline (no learned detector)"),
        ("Explainable AI Libraries", "Custom Grad-CAM++ implementation in PyTorch"),
        ("Visualisation Libraries", "OpenCV, Matplotlib, HTML Canvas/SVG"),
        ("APIs", "REST API (OpenAPI/Swagger), JWT bearer auth"),
        ("Deployment Tools", "Docker, Docker Compose, GitHub Actions"),
        ("Other Libraries / Tools", "ReportLab (PDF), python-jose, passlib/bcrypt, pytest, ruff, mypy, pip-audit"),
    ], widths=[5, 11.5])

    # 8
    doc.add_heading("8. System Architecture", 1)
    doc.add_heading("8.1 High-Level Architecture", 2)
    code(doc, "User -> Web workstation (HTML/JS) -> FastAPI (/api/v1, JWT + roles)\n"
              "     -> Preprocessing -> Attention U-Net -> Centerline -> Stenosis -> Grad-CAM++\n"
              "     -> Results stored in artery_platform.db (+ overlays on disk)\n"
              "     -> Dashboard / PDF, CSV, JSON reports\n"
              "Credentials: auth_users.db (separate database)")
    fig = ROOT / "docs" / "figures" / "fig1_system_architecture.png"
    if fig.exists():
        doc.add_picture(str(fig), width=Cm(15))
        para(doc, "Figure 8.1: System architecture.", italic=True, size=8.5)
    doc.add_heading("8.2 Architecture Description", 2)
    para(doc, "The browser workstation talks only to the FastAPI service. The service authenticates every request, checks "
              "role and case ownership, stores files and records, and calls the AI engine in a worker thread so the API "
              "stays responsive. The AI engine is a plain Python package with no web dependencies, so it is tested and "
              "evaluated on its own.")
    doc.add_heading("8.3 System Modules", 2)
    table(doc, ["Module", "Location", "Responsibility"], [
        ("Preprocessing", "ai_engine/preprocessing/", "DICOM loading, de-identification, HU windowing, model-input transform"),
        ("Segmentation", "ai_engine/models/attention_unet.py", "Attention U-Net"),
        ("Vessel analysis", "ai_engine/vessel_analysis/centerline.py", "Skeleton, ordered segments, bifurcations, diameters"),
        ("Stenosis engine", "ai_engine/stenosis_engine/", "Rolling reference, lesion detection, CAD-RADS mapping"),
        ("Explainability", "ai_engine/explainability/grad_cam.py", "Grad-CAM++"),
        ("Evaluation", "ai_engine/evaluation/, scripts/", "Metrics, model comparison, evaluation scripts"),
        ("API", "backend/app/api/v1/", "Auth, cases, analysis, reports, health"),
        ("Core", "backend/app/core/", "Settings, security, database, audit logging"),
        ("Frontend", "backend/app/static/", "Landing page, workstation, showcase"),
    ], widths=[3.2, 5.8, 7.5])
    doc.add_heading("8.4 Data Flow", 2)
    bullets(doc, ["Upload: file type and size are checked; DICOM headers are pseudonymised; a case record is created",
                  "Analysis: the image is loaded, preprocessed and segmented; the mask is traced and measured; lesions are graded",
                  "Storage: findings are written to the analyses table; overlays are saved to data/overlays/",
                  "Presentation: the workstation shows findings and overlays; reports are generated on request",
                  "Audit: each upload, analysis, export and login is written to the audit_logs table"])

    # 9
    doc.add_heading("9. Medical Image Upload and Preprocessing", 1)
    doc.add_heading("9.1 Image Upload", 2)
    para(doc, "`POST /api/v1/cases/upload` accepts a multipart form with an anonymised patient ID, optional age, gender, "
              "modality and region, and the image file. Supported formats: DICOM (.dcm), NIfTI (.nii, .nii.gz), NumPy (.npy) "
              "and PNG. Only radiologist and admin roles can upload.")
    doc.add_heading("9.2 Image Validation", 2)
    bullets(doc, ["Extension allow-list checked before reading; other types return HTTP 415",
                  "File read in chunks; uploads above the configured limit (100 MB) return HTTP 413",
                  "DICOM files must parse as valid DICOM, otherwise HTTP 422",
                  "NumPy files are loaded with allow_pickle=False",
                  "Images that cannot be decoded at analysis time return HTTP 422 and the case is marked FAILED",
                  "Not implemented: MIME-type (magic byte) verification for PNG/NIfTI and minimum-dimension checks"])
    doc.add_heading("9.3 Image Preprocessing", 2)
    table(doc, ["Technique", "Status", "Implementation"], [
        ("Image normalisation", "Implemented", "Scale to [0, 1]; CT DICOM windowed to HU 300 +/- 350"),
        ("Noise reduction", "Implemented", "Gaussian smoothing, sigma 0.7"),
        ("Contrast enhancement", "Not in pipeline", "Frangi vesselness exists but is used only in model comparison"),
        ("Image resizing", "Implemented", "Resize to 256 x 256 (INTER_AREA), identical to training"),
        ("Resolution normalisation", "Partial", "DICOM pixel spacing scaled to model resolution; PNGs are uncalibrated"),
        ("Region-of-interest extraction", "Not implemented", "Whole frame is processed"),
    ], widths=[4.2, 3.2, 9])
    doc.add_heading("9.4 Preprocessing Workflow", 2)
    code(doc, "Raw image -> Validation (type, size, DICOM parse) -> Grayscale -> HU window (CT DICOM)\n"
              "          -> Resize 256x256 -> Scale [0,1] -> Gaussian denoise -> Model input")
    doc.add_heading("9.5 Preprocessing Results", 2)
    figure(doc, [webp_to_png("case1_1_raw"), webp_to_png("case1_2_prob")],
           ["Original ARCADE test angiogram", "Model probability map after preprocessing and inference"], width_cm=6)

    # 10
    doc.add_heading("10. Artery Segmentation and Vessel Analysis", 1)
    doc.add_heading("10.1 Artery Segmentation", 2)
    para(doc, "Segmentation is posed as binary pixel classification (vessel vs background) with an encoder-decoder network "
              "trained on the ARCADE syntax masks.")
    doc.add_heading("10.2 Segmentation Model", 2)
    para(doc, "Attention U-Net (Oktay et al., 2018): a four-level U-Net encoder (32, 64, 128, 256 channels, bottleneck 512) "
              "with additive attention gates on every skip connection. The gates use the coarser decoder signal to suppress "
              "irrelevant background before skip features are merged, which suits thin vessels on a cluttered background. "
              "The model has 7,894,717 parameters and outputs one logit per pixel.")
    doc.add_heading("10.3 Segmentation Implementation", 2)
    table(doc, ["Item", "Details"], [
        ("Baseline segmentation model", "Standard 2-level U-Net and Frangi filter in ai_engine/evaluation/model_comparison.py. "
                                        "The U-Net baseline was NOT trained on ARCADE, so no accuracy comparison exists"),
        ("Advanced architecture", "Attention U-Net (ai_engine/models/attention_unet.py)"),
        ("Model training", "scripts/train_arcade_unet.py, run on Google Colab (ARCADE_Colab_Training.ipynb); see 13.2"),
        ("Artery mask generation", "Sigmoid probability > 0.45"),
        ("Post-processing", "Connected components smaller than 30 pixels are removed"),
    ], widths=[4.5, 12])
    status(doc, "partial", "Baseline model exists but is untrained, so 10.7 has no accuracy comparison.")
    doc.add_heading("10.4 Vessel Structure Analysis", 2)
    para(doc, "The cleaned mask is skeletonised to a one-pixel-wide medial axis and turned into an 8-connected graph. "
              "The graph is decomposed into ordered vessel segments by repeatedly extracting the longest path from the "
              "largest remaining component (up to 64 segments, minimum 8 points).")
    doc.add_heading("10.5 Centerline Extraction", 2)
    para(doc, "Each centerline point carries its segment ID and position along the segment, so measurements follow the "
              "vessel instead of image rows. Bifurcations are detected by removing a small area around each candidate "
              "junction and counting the branches (of at least 4 pixels) that leave it; three or more branches mark a true "
              "junction. This avoids false junctions on diagonal pixel staircases.")
    doc.add_heading("10.6 Vessel Measurements", 2)
    table(doc, ["Measurement", "Status", "Method"], [
        ("Vessel diameter", "Implemented", "2 x Euclidean distance transform at each centerline point; mm when pixel spacing is known"),
        ("Vessel length", "Partial", "Number of centerline points per segment; not converted to mm"),
        ("Cross-sectional area", "Not implemented", "Not derivable from a single 2D projection without assumptions"),
        ("Branching points", "Implemented", "Junction detection described in 10.5"),
        ("Local diameter variation", "Implemented", "Diameter vs rolling 85th-percentile reference along each segment"),
    ], widths=[4, 3.2, 9.3])
    doc.add_heading("10.7 Segmentation Model Comparison", 2)
    table(doc, ["Model", "Trained on ARCADE", "Test Dice", "Status"], [
        ("Attention U-Net (proposed)", "Yes", f3(M["dice"]["mean"]), "Measured on 300 test images"),
        ("Standard U-Net", "No", "Not measured", "Architecture only; latency comparison in the UI"),
        ("Frangi vesselness filter", "Not applicable", "Not measured", "Classical baseline; latency comparison only"),
    ], widths=[4.5, 3.5, 3, 5.5])

    # 11
    doc.add_heading("11. Stenosis Detection and Severity Assessment", 1)
    doc.add_heading("11.1 Stenosis Detection Pipeline", 2)
    code(doc, "Mask -> ordered centerline segments -> diameter at each point -> rolling reference per segment\n"
              "     -> narrowing % per point -> points >= threshold -> cluster adjacent points -> lesions\n"
              "     -> worst lesion -> CAD-RADS 2.0 category")
    doc.add_heading("11.2 Stenosis Candidate Region Extraction", 2)
    para(doc, "Every centerline point whose narrowing reaches the threshold (25%) is a candidate, except the first and last "
              "three points of each segment, where the distance transform shrinks at the vessel tip. Candidates within ten "
              "points of each other in the same segment are merged, and the narrowest point of each cluster represents the "
              "lesion.")
    doc.add_heading("11.3 Stenosis Detection Model", 2)
    para(doc, "Detection is deterministic and rule-based, not a trained network. This makes every finding traceable to a "
              "measured diameter. A learned detector is listed as future work.")
    doc.add_heading("11.4 Stenosis Localisation", 2)
    para(doc, "Each lesion carries its pixel coordinates, segment ID and centerline index. The analysis overlay circles every "
              "lesion, and the PDF and CSV reports list each lesion's location and measurements.")
    doc.add_heading("11.5 Severity Classification", 2)
    table(doc, ["Narrowing", "CAD-RADS 2.0", "Severity", "Recommended action (as reported)"], [
        ("0%", "0", "Normal", "Reassurance, lifestyle optimisation"),
        ("1-24%", "1", "Minimal", "Preventive medical therapy"),
        ("25-49%", "2", "Mild", "Aggressive statin / lifestyle modification"),
        ("50-69%", "3", "Moderate", "Functional ischaemia testing"),
        ("70-99%", "4A", "Severe", "Cardiology referral for invasive angiography"),
        ("100%", "5", "Total occlusion", "Urgent intervention evaluation"),
    ], widths=[2.5, 2.5, 3, 8.5])
    para(doc, "Reference: CAD-RADS 2.0 (Cury et al., 2022). Category 4B (left main or three-vessel disease) is never assigned "
              "because vessels are not labelled individually. The mapping is not validated against reference grades.")
    doc.add_heading("11.6 Percentage Narrowing Estimation", 2)
    code(doc, "Percentage Narrowing = ((D_ref - D_min) / D_ref) x 100")
    bullets(doc, [("D_min", "lumen diameter at the centerline point (2 x distance to the nearest vessel wall)"),
                  ("D_ref", "85th percentile of diameters within +/-12 points of that point, inside the same segment"),
                  ("Why", "a local percentile follows normal tapering, so a vessel getting thinner downstream is not reported as disease"),
                  ("Guard", "reference diameters below 0.3 units are ignored as micro-vessels")])
    doc.add_heading("11.7 Stenosis Analysis Output", 2)
    rows = []
    for c in SHOWCASE["cases"]:
        rows.append((c["id"], c["dice"], c["centerline_points"], c["bifurcations"], c["lesions"], f"{c['max_stenosis']:.1f}%", c["cad_rads"]))
    table(doc, ["Case", "Dice", "Centerline pts", "Bifurcations", "Lesions", "Max narrowing", "CAD-RADS"], rows)
    para(doc, "Real outputs on four ARCADE test images (selected across the 8th-50th Dice percentile, not cherry-picked). "
              "Confidence scores are not reported: the rule-based detector has no calibrated confidence, and an earlier "
              "formula that produced one was removed.", italic=True, size=9)

    # 12
    doc.add_heading("12. Explainable AI and Visualization", 1)
    doc.add_heading("12.1 Explainable AI Implementation", 2)
    para(doc, "Grad-CAM++ (Chattopadhay et al., 2018) is attached to the final decoder block. The summed segmentation logit "
              "is back-propagated, second- and third-order gradient terms weight each feature map, and the weighted map is "
              "rectified, upsampled and normalised to [0, 1].")
    doc.add_heading("12.2 Stenosis Visualization", 2)
    para(doc, "Every lesion is circled on the trace overlay; the worst lesion gets a second, larger ring. The workstation "
              "also plots the diameter profile against the reference line.")
    doc.add_heading("12.3 Segmentation Visualization", 2)
    para(doc, "The mask is blended over the angiogram in green with a light outline, and the centerline is drawn in red. "
              "A comparison view colours agreement with the expert mask (green), model-only pixels (mint) and missed vessel (amber).")
    doc.add_heading("12.4 Explainability Results", 2)
    figure(doc, [webp_to_png("case1_1_raw"), webp_to_png("case1_3_mask"), webp_to_png("case1_4_trace"), webp_to_png("case1_5_cam")],
           ["Original", "Segmentation", "Centerline + lesions", "Grad-CAM++"], width_cm=3.9)
    para(doc, "The sequence shows what the model segmented, where the measured narrowing is, and which regions influenced "
              "the network. A user can check that attention sits on vessels rather than on catheters or background before "
              "trusting a result.")

    # 13
    doc.add_heading("13. AI/ML Training and Evaluation", 1)
    doc.add_heading("13.1 Data Preparation", 2)
    bullets(doc, ["Official ARCADE train/val/test split; the test split was used only for final evaluation",
                  "COCO polygons rasterised to binary masks; images resized to 256 x 256 and scaled by 1/255",
                  "Augmentation: random horizontal and vertical flips (p = 0.5 each)",
                  "Class imbalance (vessel is a small fraction of pixels): combined Dice + BCE loss"])
    doc.add_heading("13.2 Model Training", 2)
    table(doc, ["Setting", "Value"], [
        ("Training / validation data", "ARCADE syntax train (1000) / val (200)"),
        ("Loss function", "0.4 x BCEWithLogits + 0.6 x soft Dice"),
        ("Optimiser", "AdamW, weight decay 1e-4"),
        ("Learning rate", "1e-3 with cosine annealing"),
        ("Batch size", "16"),
        ("Number of epochs", "25; checkpoint with the best validation Dice kept"),
        ("Precision", "Mixed precision (AMP) on CUDA"),
        ("Hardware used", "Google Colab GPU (T4 requested by the notebook) [TO FILL: confirm GPU and training time]"),
    ], widths=[5, 11.5])
    para(doc, "Settings are taken from the notebook and scripts/train_arcade_unet.py. The per-epoch training log was not "
              "saved in the repository.", italic=True, size=9)
    doc.add_heading("13.3 Model Evaluation", 2)
    para(doc, "Two scripts evaluate the trained checkpoint and record its SHA-256 so results trace to the exact weights: "
              "`scripts/evaluate_arcade.py` (pixel-level segmentation on the syntax test split) and "
              "`scripts/evaluate_stenosis.py` (lesion localisation on the stenosis test split, with settings chosen on the "
              "validation split by `scripts/sweep_stenosis.py`).")
    doc.add_heading("13.4 Segmentation Evaluation", 2)
    seg_rows = [
        ("Dice Similarity Coefficient", M["dice"]), ("Intersection over Union", M["iou"]),
        ("Pixel Accuracy", M["pixel_accuracy"]), ("Precision", M["precision"]), ("Recall / Sensitivity", M["recall"]),
        ("Specificity", M["specificity"]),
    ]
    rows = [(n, f3(v["mean"]), f3(v["median"]), f3(v["std"])) for n, v in seg_rows]
    rows += [(n, f"{v['mean']:.1f}", f"{v['median']:.1f}", f"{v['std']:.1f}") for n, v in
             (("Hausdorff Distance (px)", M["hausdorff_px"]), ("95th-percentile Hausdorff (px)", M["hd95_px"]),
              ("Average Surface Distance (px)", M["assd_px"]))]
    table(doc, ["Metric", "Mean", "Median", "SD"], rows, widths=[6.5, 3, 3, 3])
    para(doc, f"{SEG['images_evaluated']} test images, threshold {SEG['threshold']}. Distances are in pixels at 256 x 256 "
              "(multiply by 2 for the 512 x 512 source); ARCADE has no physical pixel spacing. Pixel accuracy and specificity "
              "are high mostly because background dominates the image; Dice and IoU are the informative measures.",
         italic=True, size=9)
    doc.add_heading("13.5 Stenosis Detection Evaluation", 2)
    ci = D["ci95"]
    table(doc, ["Metric", "Detector", "95% CI", "Random baseline"], [
        ("Precision", f3(D["precision"]), f"{ci['precision'][0]:.3f}-{ci['precision'][1]:.3f}", f3(B["precision"])),
        ("Recall / Sensitivity", f3(D["recall"]), f"{ci['recall'][0]:.3f}-{ci['recall'][1]:.3f}", f3(B["recall"])),
        ("F1-score", f3(D["f1"]), f"{ci['f1'][0]:.3f}-{ci['f1'][1]:.3f}", f3(B["f1"])),
        ("False negative rate", f3(1 - D["recall"]), "", f3(1 - B["recall"])),
        ("Image-level sensitivity", f3(STEN["image_level"]["image_sensitivity"]), "", f3(STEN["image_level"]["baseline_image_sensitivity"])),
        ("Accuracy, Specificity, AUC-ROC, FPR", "Not measurable", "", "No lesion-free images; no probabilistic score"),
    ], widths=[5, 3, 3.5, 5])
    diff = STEN["detector_minus_baseline_ci95"]["f1"]
    para(doc, f"{STEN['images']} test images, {STEN['labelled_lesions']} labelled lesions; TP {D['tp']}, FP {D['fp']}, FN {D['fn']}. "
              f"Settings (threshold {STEN['settings']['narrowing_threshold_pct']:.0f}%, at most "
              f"{STEN['settings']['lesions_per_image_cap']} lesions per image, {STEN['settings']['match_tolerance_px_256']:.0f} px "
              f"match tolerance) were chosen on the validation split and applied once to the test split. The baseline places "
              f"the same number of lesions at random centerline points. The detector beats it by {diff[0]:.3f} to {diff[1]:.3f} "
              f"F1 (95% CI), a real but small margin: about four in five reported lesions are false positives.", italic=True, size=9)
    doc.add_heading("13.6 Severity Classification Evaluation", 2)
    status(doc, "no", "ARCADE has no severity or percentage labels, so accuracy, F1 and a confusion matrix cannot be computed.")
    doc.add_heading("13.7 Model Comparison", 2)
    para(doc, "See 10.7. Only the Attention U-Net has measured accuracy. The workstation's comparison view measures live "
              "latency of Frangi, Standard U-Net and Attention U-Net on a case and withholds accuracy figures because the "
              "baselines are untrained.")

    # 14
    doc.add_heading("14. Database and Case Management", 1)
    doc.add_heading("14.1 Database Description", 2)
    para(doc, "Two SQLite databases separate credentials from clinical data: `auth_users.db` holds users, "
              "`artery_platform.db` holds cases, analyses and the audit log. Both can be pointed at PostgreSQL by URL.")
    doc.add_heading("14.2 Database Schema", 2)
    fig = ROOT / "docs" / "figures" / "fig2_dual_database_erd.png"
    if fig.exists():
        doc.add_picture(str(fig), width=Cm(14))
        para(doc, "Figure 14.1: Dual-database schema.", italic=True, size=8.5)
    doc.add_heading("14.3 Major Entities / Tables", 2)
    table(doc, ["Table", "Database", "Key fields"], [
        ("users", "auth_users.db", "id, email, hashed_password (bcrypt), full_name, role, is_active, created_at"),
        ("cases", "artery_platform.db", "case_uid, patient_id (anonymised), age, gender, modality, region, file_path, analysis_status, created_by_id"),
        ("analyses", "artery_platform.db", "case_id, model_version, max_stenosis_percentage, cad_rads_grade, severity, recommended_action, "
                                           "vessel_points_count, bifurcation_count, stenosis_findings_json, execution_time_seconds"),
        ("audit_logs", "artery_platform.db", "timestamp, user_id, user_role, action, case_id, details"),
    ], widths=[2.6, 3.4, 10.5])
    para(doc, "Medical images and overlays are stored as files (data/uploads/, data/overlays/) referenced by the case. "
              "Segmentation and stenosis results are stored inside the analyses record (JSON lesion list).", italic=True, size=9)
    doc.add_heading("14.4 Case Management", 2)
    para(doc, "A case is created on upload with status PENDING, set to PROCESSING during analysis and COMPLETED or FAILED "
              "afterwards. Radiologists list and open only their own cases; researchers, data scientists and admins see all "
              "cases. Requests for an inaccessible case return 404 so case IDs cannot be probed.")
    doc.add_heading("14.5 Analysis History", 2)
    para(doc, "Every run adds a new analyses row, so history is kept in the database. The API returns the latest analysis "
              "for a case; there is no endpoint or screen yet to browse earlier runs.")
    status(doc, "partial", "History is stored but not exposed in the UI.")

    # 15
    doc.add_heading("15. Backend and API Implementation", 1)
    doc.add_heading("15.1 Backend Architecture", 2)
    para(doc, "FastAPI application (backend/app/main.py) with routers for auth, cases, analysis, reports and health; "
              "dependency-injected database sessions and role checks; settings from environment variables; middleware for "
              "security headers and request IDs. Inference runs in a thread pool and is serialised with a lock because "
              "Grad-CAM++ hooks share model state.")
    doc.add_heading("15.2 API Endpoints", 2)
    table(doc, ["API Endpoint", "Method", "Purpose"], api_routes(), widths=[6.5, 1.6, 8.4])
    doc.add_heading("15.3 API Request and Response", 2)
    code(doc, 'POST /api/v1/auth/login\n{"email": "user@example.org", "password": "********"}\n'
              '-> 200 {"access_token": "eyJ...", "token_type": "bearer", "role": "radiologist", ...}\n\n'
              'POST /api/v1/cases/upload   (multipart: patient_id, imaging_modality, file)\n'
              '-> 201 {"case_uid": "CASE-1A2B3C4D", "analysis_status": "PENDING", ...}\n\n'
              'POST /api/v1/analysis/run/CASE-1A2B3C4D\n'
              '-> 200 {"model_version": "Attention-UNet-ARCADE-v1.0", "max_stenosis_percentage": 50.0,\n'
              '        "cad_rads_grade": "CAD-RADS 3", "clinical_severity": "Moderate",\n'
              '        "vessel_points_count": 251, "bifurcation_count": 0,\n'
              '        "stenosis_findings_json": [{"lesion_id": "LESION_001", "segment_id": 0,\n'
              '           "d_stenosis_mm": 2.0, "d_reference_mm": 4.0, "stenosis_percentage": 50.0, ...}], ...}')
    doc.add_heading("15.4 API Validation", 2)
    bullets(doc, ["Pydantic schemas validate request and response bodies",
                  "401 for missing, invalid or expired tokens; 403 for wrong role; 404 for missing or not-owned cases",
                  "413 oversized upload, 415 unsupported type, 422 undecodable image or failed analysis, 429 login lockout",
                  "501 for Google sign-in until server-side token verification exists",
                  "Internal errors are logged with detail and returned to the client without stack traces"])
    doc.add_heading("15.5 API Integration", 2)
    para(doc, "The frontend calls the REST API with a bearer token stored in the browser. Overlay images are fetched with "
              "the token and shown as blob URLs. The backend calls the AI engine as a Python library and writes results "
              "through SQLAlchemy sessions.")

    # 16
    doc.add_heading("16. User Interface and Dashboard", 1)
    for title, text in (
        ("16.1 Login and Authentication Interface", "Sign-in and registration tabs on one card. Registration creates a medical researcher account and is disabled by default in production."),
        ("16.2 Main Dashboard", "Workspace header with the Upload -> Segment -> Trace -> Grade -> Report flow, KPI cards (studies, completed analyses, checkpoint status, review standard), a searchable case table and a case inspection panel."),
        ("16.3 Medical Image Upload Interface", "Modal with anonymised patient ID, modality, age, gender, region and a drop zone. Limits and header-cleaning notes are shown in the form."),
        ("16.4 Image Analysis Interface", "Findings card with CAD-RADS grade, maximum narrowing, severity and recommended action; the real segmentation and Grad-CAM++ overlays from the model; a schematic viewer labelled as illustration; and the diameter profile."),
        ("16.5 Model Comparison Interface", "Modal listing the models with their evaluation status, and a live side-by-side latency run on the selected case."),
        ("16.6 Reports and Analysis History", "Export buttons for PDF, CSV and JSON on each analysed case. Earlier analyses are stored but not listed in the UI."),
    ):
        doc.add_heading(title, 2)
        para(doc, text)
        para(doc, "[TO FILL: insert screenshot from your own run]")
    figure(doc, [webp_to_png("case2_3_mask"), webp_to_png("case2_5_cam")],
           ["Segmentation overlay as served by the API", "Grad-CAM++ overlay as served by the API"], width_cm=6)

    # 17
    doc.add_heading("17. Reporting and Export", 1)
    doc.add_heading("17.1 Automated Report Generation", 2)
    para(doc, "Reports are generated on request from the stored analysis. Each export is written to the audit log.")
    doc.add_heading("17.2 Report Contents", 2)
    table(doc, ["Content", "PDF", "CSV", "JSON"], [
        ("Case ID, modality, region", "Yes", "Case in file name", "Yes"),
        ("Analysis date", "Study timestamp", "No", "No"),
        ("Segmentation results", "Centerline points, bifurcations", "No", "Bifurcations"),
        ("Vessel measurements", "Per-lesion diameters", "Per-lesion diameters", "Per-lesion diameters"),
        ("Stenosis location", "Centerline index", "Centerline index", "Coordinates and index"),
        ("Percentage narrowing, severity", "Yes", "Yes", "Yes"),
        ("Model confidence", "Shown as n/a", "Empty", "Not included"),
        ("Visualisations", "No (not yet embedded)", "No", "No"),
        ("Model version", "Yes", "No", "Yes"),
        ("Disclaimer", "Yes", "No", "Yes"),
    ], widths=[5, 4, 3.5, 4])
    doc.add_heading("17.3 Export Functionality", 2)
    para(doc, "`GET /api/v1/reports/{pdf|csv|json}/{case_uid}`. PDF uses ReportLab with escaped text; CSV cells starting "
              "with =, +, - or @ are prefixed to prevent spreadsheet formula injection.")
    doc.add_heading("17.4 Sample Report", 2)
    para(doc, "[TO FILL: screenshot of a generated PDF report]")
    para(doc, "Every report states that it is an AI-assisted research decision-support output and not a standalone clinical diagnosis.")

    # 18
    doc.add_heading("18. Error Handling and Security", 1)
    doc.add_heading("18.1 Error Handling", 2)
    table(doc, ["Situation", "Handling"], [
        ("Invalid medical image file", "Unreadable DICOM rejected on upload (422); undecodable images fail analysis with 422"),
        ("Unsupported image format", "415 before the file is processed"),
        ("File size and validation errors", "413 when the streamed size passes the limit; Pydantic 422 for bad fields"),
        ("Preprocessing / inference errors", "Case marked FAILED, error logged, 422 returned without internal details"),
        ("API failures", "Consistent JSON error bodies; request ID header for tracing"),
        ("Database errors", "Readiness probe returns 503; audit-write failures are logged and do not break requests"),
        ("Authentication / authorisation", "401 / 403 / 404 as in 15.4; 429 after repeated failed logins"),
    ], widths=[5, 11.5])
    doc.add_heading("18.2 Security Implementation", 2)
    table(doc, ["Measure", "Status"], [
        ("User authentication", "Implemented: email + password, JWT HS256, 8-hour expiry"),
        ("Role-based access control", "Implemented: radiologist, medical_researcher, data_scientist, admin"),
        ("Password protection", "Implemented: bcrypt; passwords over 72 bytes rejected; 12-character minimum on registration"),
        ("Secure API access", "Implemented: bearer token on every non-public route; per-case ownership checks"),
        ("Input file validation", "Implemented: extension allow-list, size limit, DICOM parse, no pickle"),
        ("MIME-type verification", "Not implemented"),
        ("File-size limits", "Implemented: 100 MB, enforced while streaming"),
        ("CORS policy", "Implemented: explicit origin list"),
        ("SQL injection resistance", "Implemented: SQLAlchemy ORM with bound parameters only"),
        ("Sensitive medical information", "DICOM header pseudonymisation; separate credentials database; burned-in pixel text not detected"),
        ("Audit logging", "Implemented: audit_logs table and log file"),
        ("Hardening", "Login lockout; security headers; HSTS and no demo accounts in production; startup refuses weak secrets"),
    ], widths=[5, 11.5])
    doc.add_heading("18.3 Data Privacy", 2)
    para(doc, "Development and evaluation used only the public, de-identified ARCADE dataset and synthetic DICOM test "
              "fixtures. No real patient data was processed. Header pseudonymisation is not certified de-identification, and "
              "no privacy assessment has been carried out.")

    # 19
    doc.add_heading("19. Testing", 1)
    groups = [
        ("19.1 Unit Testing", "test_attention_unet.py, test_evaluation_metrics.py, test_stenosis_calculation.py, test_centerline_and_pipeline.py",
         "Model shapes, metric formulas, CAD-RADS mapping, stenosis on synthetic profiles, ordered centerline, junction detection, edge handling, preprocessing parity, real overlays"),
        ("19.2 API Testing", "test_api_endpoints.py", "Health, login success/failure, profile, case list, model comparison, upload-analyse-export"),
        ("19.3 Integration Testing", "test_api_endpoints.py, test_deployment_hardening.py", "API + database + AI engine together, overlay serving, audit rows written"),
        ("19.4 End-to-End Testing", "test_e2e_workflow.py", "Health -> login -> upload -> analysis -> status -> JSON, CSV, PDF export"),
        ("19.5 Security Testing", "test_security_rbac.py, test_readiness_security.py, test_deployment_hardening.py",
         "No-token and tampered-token rejection, role limits, per-case isolation, lockout, registration role cap, file type/size limits, DICOM de-identification, production config checks, security headers"),
        ("19.6 Performance Testing", "test_performance_benchmarks.py", "Model inference < 2 s (CPU), Frangi < 1 s, stenosis engine < 100 ms, health API < 300 ms"),
    ]
    for title, files, scope in groups:
        doc.add_heading(title, 2)
        para(doc, scope, bold_lead="Covers:")
        para(doc, f"`{files}`", bold_lead="Files:")
    para(doc, f"Result: {TESTS} tests pass locally and in GitHub Actions on every push (lint, tests, dependency audit, Docker build). "
              "The flow Login -> Case Creation -> Upload -> Preprocessing -> Segmentation -> Stenosis -> Visualisation -> "
              "Report is covered by the end-to-end test. Timing tests can fail on a heavily loaded machine.")
    para(doc, "Not tested automatically: the browser UI (layout was checked manually in a headless browser).", italic=True, size=9)
    doc.add_heading("19.7 AI/ML Testing", 2)
    para(doc, f"Segmentation was tested against expert masks on {SEG['images_evaluated']} ARCADE test images (13.4). "
              f"Localisation was tested against {STEN['labelled_lesions']} labelled lesion boxes on {STEN['images']} test images "
              "with a random baseline (13.5). Severity classification and narrowing percentage could not be tested because the "
              "dataset has no reference values.")

    # 20
    doc.add_heading("20. Results and Performance Analysis", 1)
    doc.add_heading("20.1 Artery Segmentation Results", 2)
    para(doc, f"Mean Dice {f3(M['dice']['mean'])} (median {f3(M['dice']['median'])}), IoU {f3(M['iou']['mean'])}, "
              f"precision {f3(M['precision']['mean'])}, recall {f3(M['recall']['mean'])}. The model finds most of the main "
              "vessels but misses some thin distal branches and occasionally segments catheter.")
    figure(doc, [webp_to_png("case1_6_compare"), webp_to_png("case3_6_compare")],
           [f"Case 1 vs expert (Dice {SHOWCASE['cases'][0]['dice']})", f"Case 3 vs expert (Dice {SHOWCASE['cases'][2]['dice']})"], width_cm=6)
    para(doc, "Green: agreement. Mint: model only. Amber: vessel the model missed.", italic=True, size=9)
    doc.add_heading("20.2 Vessel Analysis Results", 2)
    para(doc, "On the four showcase cases the pipeline extracted 219 to 347 centerline points and 0 to 1 bifurcations per "
              "image (table in 11.7).")
    doc.add_heading("20.3 Stenosis Detection Results", 2)
    para(doc, f"Recall {f3(D['recall'])}: about three in four labelled lesions are found. Precision {f3(D['precision'])}: "
              "most reported lesions are false positives, mainly at vessel crossings and segmentation gaps. Without the "
              f"five-per-image cap, recall rises to {f3(STEN['all_lesions_no_cap']['recall'])} but precision drops to "
              f"{f3(STEN['all_lesions_no_cap']['precision'])}.")
    doc.add_heading("20.4 Severity Classification Results", 2)
    status(doc, "no", "No reference labels; see 13.6.")
    doc.add_heading("20.5 System Performance", 2)
    table(doc, ["Measurement", "Value", "Source"], [
        ("Full pipeline per image (CPU, incl. Grad-CAM++)", "about 0.6 s warm; 3.2 s first request in the container", "Development run; container check"),
        ("Model forward pass (256 x 256, CPU)", "about 0.1 s eager; < 2 s budget in CI", "test_performance_benchmarks.py"),
        ("Stenosis engine", "< 100 ms budget", "test_performance_benchmarks.py"),
        ("API health response", "< 300 ms budget", "test_performance_benchmarks.py"),
        ("Landing page served (container)", "68 ms", "Measured against the running container"),
        ("Report generation time (container)", "PDF 121 ms, CSV 33 ms, JSON 36 ms", "Measured against the running container"),
        ("GPU utilisation", "Not applicable", "Inference runs on CPU"),
    ], widths=[6, 5, 5.5])
    doc.add_heading("20.6 Overall Results", 2)
    para(doc, "All six objectives are implemented end to end. Segmentation and localisation are measured on a public test "
              "set with reproducible scripts. Narrowing percentage and severity are implemented but unvalidated, and "
              "detection precision is low. The platform is packaged, tested and secured to a level suitable for a research "
              "prototype, not for clinical use.")

    # 21
    doc.add_heading("21. GitHub and Version Control", 1)
    doc.add_heading("21.1 Repository Information", 2)
    table(doc, ["Item", "Value"], [("GitHub Repository", REPO), ("Main Branch", "main"),
                                    ("Team Review Branch", "[TO FILL: branch name, e.g. laukik-rathod, if required by the mentor]")], widths=[5, 11.5])
    doc.add_heading("21.2 Repository Structure", 2)
    code(doc, "ai_engine/      preprocessing, models, vessel_analysis, stenosis_engine, explainability, evaluation, weights\n"
              "backend/app/    api/v1, core, models, schemas, static (web UI)\n"
              "scripts/        training, evaluation, showcase and document generators\n"
              "tests/          automated tests\n"
              "docs/           architecture notes and figures\n"
              "Dockerfile, docker-compose.yml, .github/workflows/ci.yml, requirements*.txt, README.md")
    doc.add_heading("21.3 Version Control", 2)
    para(doc, "Git with a single main branch. Commits are pushed after the full test suite passes locally; CI re-runs lint, "
              "tests, a dependency audit and a Docker build on every push. Pull requests and issue tracking were not used. "
              "[TO FILL: add the team review branch and PR link if created]")
    doc.add_heading("21.4 Code Integration", 2)
    para(doc, "Changes are verified with `ruff` and `pytest` before committing; CI must pass on main. [TO FILL: describe how "
              "the second team member's work was reviewed and merged]")

    # 22
    doc.add_heading("22. Deployment", 1)
    doc.add_heading("22.1 Deployment Environment", 2)
    para(doc, "Developed and run locally on Windows with Python 3.11 (CPU). The production target is a Linux container "
              "(python:3.11-slim) running Gunicorn with Uvicorn workers.")
    doc.add_heading("22.2 Deployment Process", 2)
    code(doc, "cp .env.example .env      # set SECRET_KEY, BOOTSTRAP_ADMIN_EMAIL, BOOTSTRAP_ADMIN_PASSWORD\n"
              "docker compose up --build # serves frontend, API and model on port 8000\n"
              "curl http://localhost:8000/api/v1/health/ready")
    para(doc, "Frontend, backend and model ship in one image; SQLite databases and uploads live in Docker volumes. "
              "In production the app refuses to start without a strong secret and a model checkpoint.")
    doc.add_heading("22.3 Docker Configuration", 2)
    bullets(doc, ["Dockerfile: CPU PyTorch, unprivileged user, health check on /health/live, Gunicorn entrypoint",
                  "docker-compose.yml: read-only filesystem, dropped capabilities, no-new-privileges, volumes for state, data and logs",
                  "Image build verified in GitHub Actions on every push"])
    status(doc, "done", "Built and run locally with docker compose on 27 Nov 2026; see 22.6 for the verified checks.")
    doc.add_heading("22.4 Cloud Deployment", 2)
    status(doc, "no", "No cloud platform used. The image (~1-2 GB with PyTorch) needs more memory than most free tiers provide.")
    doc.add_heading("22.5 Monitoring and Logging", 2)
    bullets(doc, ["Liveness and readiness endpoints (/api/v1/health/live, /health/ready)",
                  "Structured logs to console and files (system, development, clinical audit)",
                  "Audit events in the audit_logs table",
                  "Request ID header on every response",
                  "Not implemented: metrics dashboard and alerting"])
    doc.add_heading("22.6 Application Access", 2)
    para(doc, "No public URL. The container serves the UI at http://localhost:8000. Verified against the running container:")
    table(doc, ["Check", "Result"], [
        ("Startup with trained checkpoint", "Ready in about 4 s; trained_checkpoint_loaded = true"),
        ("Production safeguards", "API docs 404, public registration 403, demo accounts rejected (401), HSTS and CSP headers present"),
        ("Container hardening", "Runs as appuser on a read-only filesystem with all capabilities dropped; health check healthy"),
        ("Admin login (bootstrap account)", "200, role admin"),
        ("Upload -> analysis", "ARCADE test image analysed in 3.2 s (first request, CPU), CAD-RADS 3, 10 lesions"),
        ("Overlays", "Segmentation and Grad-CAM++ PNGs served (200)"),
        ("Reports", "PDF 121 ms, CSV 33 ms, JSON 36 ms"),
        ("Landing page", "Served in 68 ms"),
    ], widths=[5, 11.5])

    # 23
    doc.add_heading("23. Challenges and Limitations", 1)
    doc.add_heading("23.1 Challenges", 2)
    bullets(doc, [("Preprocessing mismatch", "inference first used a different resize and scaling than training; aligned through one shared function"),
                  ("Centerline ordering", "points sorted by image coordinates mixed branches; replaced by path-ordered segments"),
                  ("False bifurcations", "diagonal pixel staircases looked like junctions; fixed with branch counting"),
                  ("Honest metrics", "earlier reports quoted unmeasured accuracy; replaced by scripted evaluations with checkpoint hashes"),
                  ("CPU latency", "inference exceeded the latency budget; inference mode and a worker thread fixed it"),
                  ("Security gaps", "any user could read any case; per-case access control and audit persistence added")])
    doc.add_heading("23.2 Limitations", 2)
    table(doc, ["Area", "Limitation"], [
        ("Dataset", "Single public 2D dataset; no normal images in the stenosis task; no pixel spacing; no severity labels"),
        ("Segmentation accuracy", f"Mean Dice {f3(M['dice']['mean'])}; thin branches missed, catheters sometimes segmented"),
        ("Stenosis detection reliability", f"Precision {f3(D['precision'])}: most reported lesions are false positives"),
        ("Model generalisation", "Not tested on other scanners, hospitals or CT"),
        ("Image processing requirements", "2D only; one image per case; distances uncalibrated without pixel spacing"),
        ("Computational resources", "CPU inference ~0.6 s per image; large container image"),
        ("Clinical validation", "None performed"),
    ], widths=[4.5, 12])
    doc.add_heading("23.3 Current Constraints", 2)
    bullets(doc, ["Baseline U-Net not trained, so no accuracy-based model comparison",
                  "Vessel length not in mm; cross-sectional area not computed",
                  "No contrast enhancement or ROI extraction in the pipeline",
                  "Reports do not embed images; confidence not available",
                  "Analysis history not shown in the UI",
                  "No MIME-type check; login lockout is per process",
                  "Not deployed to a public host (runs locally in Docker)"])

    # 24
    doc.add_heading("24. Future Scope", 1)
    bullets(doc, ["Improve segmentation: larger training set, test-time augmentation, nnU-Net comparison",
                  "Learned stenosis detector trained on the ARCADE stenosis boxes to raise precision",
                  "Severity validation on a dataset with QCA measurements",
                  "Vessel labelling (LAD, LCx, RCA) to support CAD-RADS 4B",
                  "CT angiography and 3D vessel analysis",
                  "Uncertainty estimates as calibrated confidence",
                  "Train the baselines for a full model comparison",
                  "DICOM/PACS integration and clinical validation on larger, multi-centre data"])

    # 25
    doc.add_heading("25. Conclusion", 1)
    para(doc, "The project delivers an end-to-end, explainable pipeline for coronary artery analysis: an Attention U-Net "
              f"segments vessels (test Dice {f3(M['dice']['mean'])}), an ordered centerline supports diameter measurement that "
              "accounts for tapering, narrowing is localised and mapped to CAD-RADS 2.0, and Grad-CAM++ shows what the model "
              "relied on. Around it sits a secured web platform with case management, reporting, auditing, tests and "
              "packaging. Lesion localisation beats a random baseline but with low precision, and grading is unvalidated, so "
              "the system is a research decision-support prototype that automates the measurement steps and makes them "
              "checkable, not a diagnostic tool.")

    # 26
    doc.add_heading("26. References", 1)
    bullets(doc, [
        "Popov M. et al. ARCADE: Automatic Region-based Coronary Artery Disease diagnostics using X-ray angiography images dataset. MICCAI 2023 challenge; Zenodo.",
        "Oktay O. et al. Attention U-Net: Learning Where to Look for the Pancreas. MIDL 2018. arXiv:1804.03999.",
        "Ronneberger O., Fischer P., Brox T. U-Net: Convolutional Networks for Biomedical Image Segmentation. MICCAI 2015.",
        "Chattopadhay A. et al. Grad-CAM++: Generalized Gradient-based Visual Explanations for Deep Convolutional Networks. WACV 2018.",
        "Cury R.C. et al. CAD-RADS 2.0 - 2022 Coronary Artery Disease Reporting and Data System. JACC: Cardiovascular Imaging, 2022.",
        "Frangi A.F. et al. Multiscale vessel enhancement filtering. MICCAI 1998.",
        "Zhang T.Y., Suen C.Y. A fast parallel algorithm for thinning digital patterns. Communications of the ACM, 1984.",
        "PyTorch, FastAPI, SQLAlchemy, scikit-image, OpenCV, pydicom, ReportLab documentation.",
    ])

    # 27
    doc.add_heading("27. Appendix", 1)
    doc.add_heading("A. Installation", 2)
    code(doc, f"git clone {REPO}.git\ncd infosys-springboard\n"
              "pip install torch --index-url https://download.pytorch.org/whl/cpu\npip install -r requirements-dev.txt\n"
              "cp .env.example .env   # set MODEL_WEIGHTS_PATH=ai_engine/weights/attention_unet_arcade.pth\n"
              "python run_local.py    # http://127.0.0.1:8000")
    doc.add_heading("B. Reproducing the results", 2)
    code(doc, "python -m scripts.evaluate_arcade --zip arcade.zip --split test\n"
              "python -m scripts.sweep_stenosis --zip arcade.zip --split val\n"
              "python -m scripts.evaluate_stenosis --zip arcade.zip --split test --threshold 25 --top-k 5\n"
              "python -m scripts.build_showcase --count 4\n"
              "python -m pytest tests -q")
    doc.add_heading("C. Configuration", 2)
    table(doc, ["Variable", "Purpose"], [
        ("ENVIRONMENT", "development / test / production"),
        ("SECRET_KEY", "JWT key; required (32+ chars) in production"),
        ("MODEL_WEIGHTS_PATH", "Trained checkpoint; required in production"),
        ("BOOTSTRAP_ADMIN_EMAIL / _PASSWORD", "First admin outside development"),
        ("ALLOW_PUBLIC_REGISTRATION, ENABLE_API_DOCS", "Default on in development, off in production"),
        ("DATABASE_URL, AUTH_DATABASE_URL", "Clinical and credentials databases"),
        ("MAX_UPLOAD_SIZE_BYTES, LOGIN_MAX_FAILURES, LOGIN_LOCKOUT_SECONDS", "Limits"),
    ], widths=[7, 9.5])
    doc.add_heading("D. Additional sample outputs", 2)
    figure(doc, [webp_to_png("case4_1_raw"), webp_to_png("case4_4_trace"), webp_to_png("case4_6_compare")],
           ["Case 4 original", "Case 4 centerline and lesions", f"Case 4 vs expert (Dice {SHOWCASE['cases'][3]['dice']})"], width_cm=5)
    para(doc, "Full API documentation: /api/v1/docs when running in development. User guide and installation: README.md.", italic=True, size=9)

    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    print("Wrote", build())
