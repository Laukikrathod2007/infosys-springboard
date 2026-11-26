"""
Generates a 10-slide executive presentation (CardioVasc_AI_Final_Presentation.pptx)
for the individual Infosys Springboard Internship project by Laukik.
Includes speaker notes on every slide for live delivery.
"""

from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent

# Palette: Clinical Navy + Teal + Slate
BG_DARK = RGBColor(12, 27, 51)
BG_LIGHT = RGBColor(246, 249, 252)
NAVY = RGBColor(15, 38, 72)
TEAL = RGBColor(13, 148, 136)
TEAL_LIGHT = RGBColor(230, 247, 245)
WHITE = RGBColor(255, 255, 255)
TEXT_DARK = RGBColor(28, 35, 45)
TEXT_MUTED = RGBColor(95, 108, 125)
BORDER = RGBColor(210, 220, 232)
AMBER = RGBColor(217, 119, 6)


def set_slide_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, tag: str, slide_num: int) -> None:
    set_slide_bg(slide, BG_LIGHT)
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.12))
    bar.fill.solid()
    bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background()

    # Tag
    tb_tag = slide.shapes.add_textbox(Inches(0.65), Inches(0.28), Inches(8), Inches(0.3))
    p_tag = tb_tag.text_frame.paragraphs[0]
    r_tag = p_tag.add_run()
    r_tag.text = tag.upper()
    r_tag.font.size = Pt(10.5)
    r_tag.font.bold = True
    r_tag.font.color.rgb = TEAL

    # Title
    tb_title = slide.shapes.add_textbox(Inches(0.65), Inches(0.55), Inches(11.5), Inches(0.6))
    p_title = tb_title.text_frame.paragraphs[0]
    r_title = p_title.add_run()
    r_title.text = title
    r_title.font.size = Pt(26)
    r_title.font.bold = True
    r_title.font.color.rgb = NAVY

    # Footer
    tb_ft = slide.shapes.add_textbox(Inches(0.65), Inches(7.05), Inches(12.0), Inches(0.3))
    p_ft = tb_ft.text_frame.paragraphs[0]
    r_ft = p_ft.add_run()
    r_ft.text = f"CardioVasc AI  |  Individual Project by Laukik  |  Investigational Research Software  |  Slide {slide_num}/10"
    r_ft.font.size = Pt(9.5)
    r_ft.font.color.rgb = TEXT_MUTED


def add_card(slide, left: float, top: float, width: float, height: float, title: str, bullets: list[str], accent: RGBColor = TEAL) -> None:
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = WHITE
    card.line.color.rgb = BORDER
    card.line.width = Pt(1)

    # Left accent strip
    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top + 0.12), Inches(0.08), Inches(height - 0.24))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.22), Inches(top + 0.15), Inches(width - 0.35), Inches(height - 0.28))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = title
    r0.font.size = Pt(14.5)
    r0.font.bold = True
    r0.font.color.rgb = NAVY
    p0.space_after = Pt(6)

    for b in bullets:
        p = tf.add_paragraph()
        r = p.add_run()
        r.text = f"•  {b}"
        r.font.size = Pt(12)
        r.font.color.rgb = TEXT_DARK
        p.space_after = Pt(4)


def set_notes(slide, notes_text: str) -> None:
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = notes_text


def main() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ── SLIDE 1: Title Slide ──────────────────────────────────────────────────
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, BG_DARK)

    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.75), Inches(1.1), Inches(0.08))
    accent.fill.solid()
    accent.fill.fore_color.rgb = TEAL
    accent.line.fill.background()

    tb1 = s1.shapes.add_textbox(Inches(0.8), Inches(1.95), Inches(11.5), Inches(2.2))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    p = tf1.paragraphs[0]
    r = p.add_run()
    r.text = "CardioVasc AI"
    r.font.size = Pt(46)
    r.font.bold = True
    r.font.color.rgb = WHITE

    p2 = tf1.add_paragraph()
    r2 = p2.add_run()
    r2.text = "Artery Segmentation & Stenosis Detection Using Advanced Deep Learning"
    r2.font.size = Pt(22)
    r2.font.color.rgb = RGBColor(167, 243, 208)

    tb_meta = s1.shapes.add_textbox(Inches(0.8), Inches(4.5), Inches(11.5), Inches(1.6))
    tf_m = tb_meta.text_frame
    tf_m.word_wrap = True
    for line, col, sz in [
        ("Individual Internship Project  |  Author: Laukik", WHITE, 15),
        ("Infosys Springboard Internship  |  Milestones 1 - 4 Complete", RGBColor(190, 205, 225), 13),
        ("Status: Investigational Research Software (clinical_use_ready: false)  |  November 2026", RGBColor(148, 163, 184), 11.5),
    ]:
        pm = tf_m.add_paragraph()
        rm = pm.add_run()
        rm.text = line
        rm.font.size = Pt(sz)
        rm.font.color.rgb = col
        pm.space_after = Pt(6)

    set_notes(
        s1,
        "OPENING (30s): Hi everyone, I'm Laukik. My individual project is CardioVasc AI—an AI-powered clinical decision "
        "support platform for coronary artery segmentation and stenosis detection. Today I'll walk you through what I researched, "
        "how I engineered the full-stack system across Milestones 1-4, the real problems I solved, and a live demo."
    )

    # ── SLIDE 2: Clinical Problem & Why It Matters ────────────────────────────
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "Clinical Problem & Why Existing Workflows Fall Short", "01  |  Problem Statement", 2)
    add_card(
        s2, 0.65, 1.35, 5.85, 5.3,
        "Manual QCA Limitations",
        [
            "Manual Quantitative Coronary Angiography (QCA) is slow and operator-dependent.",
            "Inter-observer variability in choosing healthy reference vs. stenotic diameters.",
            "Coronary vessels occupy <5% of image pixels amidst tissue and catheter noise.",
            "No standardized automated PDF reporting or visual AI explanation.",
        ],
        accent=AMBER,
    )
    add_card(
        s2, 6.8, 1.35, 5.85, 5.3,
        "CardioVasc AI Solution",
        [
            "Automated 2D vessel lumen segmentation via Attention U-Net.",
            "Deterministic centerline & diameter profiling—no black-box severity guessing.",
            "Standardized CAD-RADS 2.0 grading (<25%, 25-49%, 50-69%, 70-99%, 100%).",
            "Grad-CAM++ heatmaps + instant PDF, CSV, and JSON clinical reports.",
        ],
        accent=TEAL,
    )
    set_notes(
        s2,
        "Doctors currently measure narrowing manually on angiograms, which varies from clinician to clinician. "
        "My platform automates segmentation, uses deterministic geometry for narrowing %, grades with CAD-RADS 2.0, and shows Grad-CAM++ explanations."
    )

    # ── SLIDE 3: Research & Dataset Foundation ────────────────────────────────
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "What I Researched Before Building", "02  |  Research & Dataset", 3)
    add_card(
        s3, 0.65, 1.35, 5.85, 2.5,
        "1. Clinical Standard: CAD-RADS 2.0 (JACC 2022)",
        [
            "Adopted standardized coronary stenosis severity thresholds.",
            "Formula: ((D_ref - D_min) / D_ref) x 100.",
        ],
    )
    add_card(
        s3, 6.8, 1.35, 5.85, 2.5,
        "2. Architecture: Attention U-Net (MIDL 2018)",
        [
            "Additive Attention Gates filter noisy skip connections.",
            "Ideal for extreme <5% thin-vessel class imbalance.",
        ],
    )
    add_card(
        s3, 0.65, 4.1, 5.85, 2.5,
        "3. Morphology & XAI: Frangi + Grad-CAM++",
        [
            "CLAHE + Frangi Vesselness (MICCAI 1998) boosts thin vessels.",
            "Grad-CAM++ (WACV 2018) on decoder1 visualizes model focus.",
        ],
    )
    add_card(
        s3, 6.8, 4.1, 5.85, 2.5,
        "4. Dataset: ARCADE (MICCAI 2023)",
        [
            "Zenodo DOI: 10.5281/zenodo.10390295 (3,000 XCA 512x512 PNGs).",
            "Used `syntax/` split (1,000 train / 200 val) COCO polygon masks.",
        ],
    )
    set_notes(
        s3,
        "Before writing code, I grounded every design choice in peer-reviewed research: CAD-RADS 2.0 for grading, "
        "Attention U-Net for <5% vessel pixels, Frangi + Grad-CAM++ for enhancement and explainability, and ARCADE MICCAI 2023 for real 2D angiogram training."
    )

    # ── SLIDE 4: General Project Timeline (M1 - M4) ───────────────────────────
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "8-Week Execution Timeline (Milestones 1 - 4)", "03  |  Project Roadmap", 4)
    milestones = [
        ("M1  |  Weeks 1-2", "Core Setup & Security", "FastAPI server, Dual-DB (auth + clinical), JWT/RBAC, DICOM ingestion & pseudonymization."),
        ("M2  |  Weeks 3-4", "Segmentation & Morphology", "CLAHE + Frangi, 4-level Attention U-Net (7.89M params), skeletonization & lumen diameter profiling."),
        ("M3  |  Weeks 5-6", "Stenosis & Explainability", "Candidate narrowing %, CAD-RADS 2.0 severity engine, Grad-CAM++ heatmaps & comparison scaffold."),
        ("M4  |  Weeks 7-8", "UI, Exports, Tests & ARCADE", "Clinician dashboard, PDF/CSV/JSON exports, 26/26 pytest, 0 Ruff errors, Colab T4 ARCADE training."),
    ]
    for idx, (wk, ttl, desc) in enumerate(milestones):
        top = 1.4 + idx * 1.32
        add_card(s4, 0.65, top, 12.0, 1.15, f"{wk}  —  {ttl}", [desc], accent=TEAL if idx % 2 == 0 else NAVY)
    set_notes(
        s4,
        "Here is the 8-week progression from October 16 to November 26: M1 laid the secure dual-DB backend, "
        "M2 built segmentation and centerline math, M3 added CAD-RADS and Grad-CAM++, and M4 delivered the dashboard, exports, 26 tests, and real ARCADE training."
    )

    # ── SLIDE 5: End-to-End System Architecture ───────────────────────────────
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "Modular Full-Stack System Architecture", "04  |  Architecture", 5)
    stages = [
        ("1. Frontend UI", "Clinician Dashboard\nLogin, Upload, Viewer,\nHistory & Exports"),
        ("2. FastAPI API", "JWT Auth, Size Caps,\nAsync run_in_threadpool\n& Swagger Docs"),
        ("3. AI Pipeline", "CLAHE + Frangi ->\nAttention U-Net ->\nCenterline + CAD-RADS"),
        ("4. Dual Storage", "auth_users.db (Auth)\nartery_platform.db\n+ PDF/CSV/JSON"),
    ]
    for i, (st_t, st_b) in enumerate(stages):
        left = 0.65 + i * 3.1
        box = s5.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(1.6), Inches(2.75), Inches(2.6))
        box.fill.solid()
        box.fill.fore_color.rgb = NAVY if i % 2 == 0 else TEAL
        box.line.fill.background()
        tb = s5.shapes.add_textbox(Inches(left + 0.15), Inches(1.8), Inches(2.45), Inches(2.2))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = st_t
        r.font.size = Pt(15)
        r.font.bold = True
        r.font.color.rgb = WHITE
        p.space_after = Pt(10)
        p2 = tf.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run()
        r2.text = st_b
        r2.font.size = Pt(12)
        r2.font.color.rgb = WHITE

    add_card(
        s5, 0.65, 4.55, 12.0, 2.1,
        "Why This Architecture Beats Typical Student Projects",
        [
            "Physical database isolation between user credentials (`auth_users.db`) and clinical cases (`artery_platform.db`).",
            "Non-blocking async inference via `run_in_threadpool`—heavy PyTorch forward passes never freeze API requests.",
            "Strict input hardening: bounded upload streaming, `allow_pickle=False`, and restricted public signup roles.",
        ],
    )
    set_notes(
        s5,
        "Walk through the 4 stages left to right. Emphasize dual-DB isolation, async threadpool execution, and security hardening—most intern projects skip all three."
    )

    # ── SLIDE 6: Deep Learning Model & ARCADE Training ────────────────────────
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "Attention U-Net & ARCADE Colab T4 Training", "05  |  AI Engine", 6)
    add_card(
        s6, 0.65, 1.35, 5.85, 5.2,
        "Model Verification (Measured)",
        [
            "Architecture: 4-level Attention U-Net [32, 64, 128, 256] + 512 bottleneck.",
            "Trainable parameters: 7,894,717 (+ 6,886 BN buffers = 7,901,603 state_dict).",
            "Checkpoint: `attention_unet_arcade.pth` (31.6 MB) loaded live.",
            "CPU Forward Pass: 177.0 ms min / 186.1 ms mean (256x256).",
            "Weight drift vs. baseline: 454.24 mean abs diff (confirms real training).",
        ],
    )
    add_card(
        s6, 6.8, 1.35, 5.85, 5.2,
        "ARCADE Training Setup (Colab T4 GPU)",
        [
            "Script: `scripts/train_arcade_unet.py` + `ARCADE_Colab_Training.ipynb`.",
            "On-the-fly COCO polygon rasterization via `cv2.fillPoly`.",
            "Loss: DiceBCELoss (0.4 BCE + 0.6 Soft Dice) for vessel imbalance.",
            "Optimizer: AdamW (lr=1e-3) + CosineAnnealingLR + AMP fp16 (25 epochs).",
            "Server `/api/v1/health` confirms `trained_checkpoint_loaded: true`.",
        ],
    )
    set_notes(
        s6,
        "Show concrete numbers: 7,894,717 trainable parameters, 31.6 MB ARCADE checkpoint trained on Colab T4 GPU with Dice+BCE loss and AMP mixed precision, verified live in FastAPI."
    )

    # ── SLIDE 7: Challenges Faced & Resolutions ───────────────────────────────
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "Real Engineering Problems Faced & Resolved", "06  |  Troubleshooting", 7)
    add_card(
        s7, 0.65, 1.35, 5.85, 5.2,
        "Performance, Config & Quality Fixes",
        [
            "CPU Latency >2000 ms (2696 ms) -> `torch.inference_mode()` + TorchScript -> 1484 ms PASS.",
            "301 Ruff lint errors (`E741 l`, unused imports) -> refactored & cleaned -> 0 errors.",
            "FastAPI `@app.on_event` & Pydantic v1 warnings -> migrated to `lifespan` & `SettingsConfigDict`.",
            "`.env` ignored on startup -> added `env_file` to `config.py` -> checkpoint loaded live.",
        ],
        accent=NAVY,
    )
    add_card(
        s7, 6.8, 1.35, 5.85, 5.2,
        "Security, Data & Integrity Fixes",
        [
            "Public signup privilege escalation & unbounded uploads -> restricted role + 100 MB cap + `allow_pickle=False`.",
            "Wrong Zenodo URL (404) -> verified official DOI `10.5281/zenodo.10390295` (`arcade.zip`).",
            "Legacy synthetic benchmark scores -> disabled `run_system_audits.py`; set `quality_metrics: null`.",
            "GitHub push safety -> excluded `arcade.zip` (>100 MB) and `.env` in `.gitignore`.",
        ],
        accent=TEAL,
    )
    set_notes(
        s7,
        "Mentors love hearing what broke and how you fixed it. Mention the 2.7s -> 1.48s CPU latency fix, 301 -> 0 Ruff lint fix, `.env` config fix, and disabling fake synthetic scores."
    )

    # ── SLIDE 8: Truth & Integrity Audit ──────────────────────────────────────
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "Truth & Integrity Audit: Verified vs. Pending", "07  |  Honest Engineering", 8)
    add_card(
        s8, 0.65, 1.35, 5.85, 5.2,
        "VERIFIED & WORKING (Real Proof)",
        [
            "26/26 automated `pytest` tests passing (E2E, API, Security, Performance).",
            "0 Ruff lint errors across the entire repository.",
            "Real ARCADE-trained weights loaded live (`/api/v1/health`).",
            "Working PDF (ReportLab), CSV, and JSON case report generation.",
        ],
        accent=TEAL,
    )
    add_card(
        s8, 6.8, 1.35, 5.85, 5.2,
        "HONEST GAPS (Not Fabricated)",
        [
            "Tests use synthetic DICOM/image fixtures for workflow verification.",
            "Local ARCADE held-out `test/` Dice/IoU benchmark not yet run—no fake accuracy claimed.",
            "31 `mypy` SQLAlchemy `Column[T]` typing warnings deferred to M5.",
            "`clinical_use_ready: false`—requires external clinical cohort validation.",
        ],
        accent=AMBER,
    )
    set_notes(
        s8,
        "This slide makes you look 10x more credible than anyone claiming 99% accuracy. Clearly separate verified software/training facts from pending clinical validation."
    )

    # ── SLIDE 9: Live Demo Walkthrough ────────────────────────────────────────
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "Live Demo Walkthrough (4-Step Flow)", "08  |  Live Demonstration", 9)
    add_card(
        s9, 0.65, 1.35, 12.0, 5.2,
        "What We Will Demonstrate Live at http://127.0.0.1:8000",
        [
            "Step 1 — Health Probe (`/api/v1/health`): Confirm `Attention-UNet-v1.0: LOADED` and `trained_checkpoint_loaded: true`.",
            "Step 2 — Clinician Dashboard (`/`): Register/Login via JWT + create a new patient imaging case.",
            "Step 3 — AI Analysis (`/api/v1/analysis/upload`): Run preprocessing, Attention U-Net, centerline narrowing %, CAD-RADS 2.0, and Grad-CAM++.",
            "Step 4 — Clinical Export (`/api/v1/reports/{id}/pdf|csv|json`): Download formatted PDF report + inspect Swagger (`/api/v1/docs`).",
        ],
    )
    set_notes(
        s9,
        "Switch out of slides here to your 3 pre-opened browser tabs: /api/v1/health, the Dashboard (/), and /api/v1/docs."
    )

    # ── SLIDE 10: Conclusion & Future Scope ───────────────────────────────────
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "Conclusion & Future Roadmap", "09  |  Summary", 10)
    add_card(
        s10, 0.65, 1.35, 5.85, 5.2,
        "Delivered Today",
        [
            "Complete solo full-stack platform across all 4 milestones.",
            "Real ARCADE-trained Attention U-Net checkpoint integrated live.",
            "Deterministic CAD-RADS 2.0 + Grad-CAM++ + PDF/CSV/JSON exports.",
            "26/26 tests passing, 0 Ruff errors, clean GitHub `review` branch ready.",
        ],
    )
    add_card(
        s10, 6.8, 1.35, 5.85, 5.2,
        "Next Steps (Milestone 5+)",
        [
            "Run local evaluation on ARCADE `test/` split (300 images) for official Dice/IoU.",
            "Joint multi-task training with ARCADE `stenosis/` bounding/mask labels.",
            "SQLAlchemy 2.0 `Mapped[]` migration (0 `mypy` errors) + Docker deployment.",
            "External hospital cohort validation for clinical readiness.",
        ],
        accent=NAVY,
    )
    set_notes(
        s10,
        "CLOSING: CardioVasc AI delivers real trained weights, deterministic clinical math, explainable AI, and hardened engineering with zero fabricated metrics. Thank you—I'm ready for questions."
    )

    out_path = ROOT / "CardioVasc_AI_Final_Presentation.pptx"
    prs.save(out_path)
    print(f"Generated: {out_path.name} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
