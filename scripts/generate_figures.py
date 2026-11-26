"""
Script to generate high-resolution professional diagrams for the formal Word document.
"""

import os
import matplotlib.pyplot as plt
import matplotlib.patches as patches

os.makedirs("docs/figures", exist_ok=True)

# ----------------- DIAGRAM 1: Multi-Tier Architecture -----------------
def generate_architecture_diagram():
    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.5)
    ax.axis('off')
    
    # Background
    fig.patch.set_facecolor('#F8FAFC')
    ax.set_facecolor('#F8FAFC')
    
    # Title
    ax.text(5, 5.15, "CardioVasc AI: Multi-Tier Enterprise Architecture Topology", 
            ha='center', va='center', fontsize=14, fontweight='bold', color='#0A2540', fontfamily='sans-serif')
    
    # Layer 1: Presentation
    p1 = patches.FancyBboxPatch((0.5, 3.8), 9.0, 0.95, boxstyle="round,pad=0.1,rounding_size=0.15", 
                                facecolor='#EFF6FF', edgecolor='#3B82F6', linewidth=1.5)
    ax.add_patch(p1)
    ax.text(0.7, 4.45, "1. PRESENTATION LAYER (Clinician Web Interface)", fontsize=9.5, fontweight='bold', color='#1D4ED8')
    ax.text(0.7, 4.05, "• Glassmorphic Clinician Dashboard (HTML5 / Vanilla CSS3 / Modern JS)   • DICOM Canvas Visualizer\n• Dual-Viewport Windowing View   • Google OAuth 2.0 / Medical Credentials Access Portal", fontsize=8, color='#334155')

    # Arrow 1->2
    ax.annotate('', xy=(5, 3.4), xytext=(5, 3.8), arrowprops=dict(arrowstyle="->", color="#64748B", lw=1.5))

    # Layer 2: API Gateway
    p2 = patches.FancyBboxPatch((0.5, 2.45), 9.0, 0.95, boxstyle="round,pad=0.1,rounding_size=0.15", 
                                facecolor='#F0FDF4', edgecolor='#10B981', linewidth=1.5)
    ax.add_patch(p2)
    ax.text(0.7, 3.1, "2. API GATEWAY & APPLICATION LAYER (FastAPI / Uvicorn ASGI)", fontsize=9.5, fontweight='bold', color='#047857')
    ax.text(0.7, 2.7, "• /api/v1/auth (OAuth & JWT Tokens)   • /api/v1/cases (DICOM Ingestion & HIPAA De-identification)\n• /api/v1/analysis (Inference Orchestrator)   • /api/v1/reports (JSON/CSV)   • RBAC Security Guard", fontsize=8, color='#334155')

    # Arrow 2->3
    ax.annotate('', xy=(5, 2.05), xytext=(5, 2.45), arrowprops=dict(arrowstyle="->", color="#64748B", lw=1.5))

    # Layer 3: AI Engine & Data
    p3 = patches.FancyBboxPatch((0.5, 0.3), 4.3, 1.7, boxstyle="round,pad=0.1,rounding_size=0.15", 
                                facecolor='#FAF5FF', edgecolor='#8B5CF6', linewidth=1.5)
    ax.add_patch(p3)
    ax.text(0.7, 1.75, "3. DEEP LEARNING & IMAGING CORE", fontsize=9, fontweight='bold', color='#6D28D9')
    ax.text(0.7, 0.55, "• HU Calibration & Cardiac Windowing\n• Frangi Multi-Scale Hessian Eigen Filter\n• Attention U-Net with Spatial Gating\n• 3D Medial Axis Skeletonization\n• Sub-Voxel Euclidean Distance Transform\n• CAD-RADS 2.0 Adaptive Stenosis Classifier", fontsize=7.8, color='#334155')

    p4 = patches.FancyBboxPatch((5.2, 0.3), 4.3, 1.7, boxstyle="round,pad=0.1,rounding_size=0.15", 
                                facecolor='#FEF2F2', edgecolor='#EF4444', linewidth=1.5)
    ax.add_patch(p4)
    ax.text(5.4, 1.75, "4. DUAL-DATABASE & STORAGE TIER", fontsize=9, fontweight='bold', color='#B91C1C')
    ax.text(5.4, 0.55, "• auth_users.db: Isolated Clinician Passwords,\n  PBKDF2 Hashes & Google OAuth Subject UIDs\n• artery_platform.db: Anonymized Scan Cases,\n  Sub-Voxel Findings & Statutory Audit Logs\n• Storage: Protected PACS DICOM Store", fontsize=7.8, color='#334155')

    plt.tight_layout()
    out_path = "docs/figures/fig1_system_architecture.png"
    plt.savefig(out_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {out_path}")

# ----------------- DIAGRAM 2: Dual Database & ERD -----------------
def generate_erd_diagram():
    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.2)
    ax.axis('off')
    
    fig.patch.set_facecolor('#F8FAFC')
    ax.set_facecolor('#F8FAFC')
    
    ax.text(5, 4.9, "Dual-Database Partitioning & HIPAA Data Boundary", 
            ha='center', va='center', fontsize=13, fontweight='bold', color='#0A2540')
    
    # Left Box: auth_users.db
    p_auth = patches.FancyBboxPatch((0.5, 0.5), 4.1, 4.0, boxstyle="round,pad=0.1,rounding_size=0.15",
                                    facecolor='#FFFFFF', edgecolor='#0284C7', linewidth=1.8)
    ax.add_patch(p_auth)
    
    # Header Auth
    p_auth_hdr = patches.Rectangle((0.5, 4.0), 4.1, 0.5, facecolor='#0284C7')
    ax.add_patch(p_auth_hdr)
    ax.text(2.55, 4.25, "DATABASE 1: auth_users.db (Identity)", ha='center', va='center', color='white', fontweight='bold', fontsize=9)
    
    ax.text(0.7, 3.65, "TABLE: users", fontweight='bold', fontsize=9, color='#0F172A')
    ax.text(0.7, 1.0, 
            "• id (INTEGER, PK, AutoIncrement)\n"
            "• email (VARCHAR(255), UNIQUE, INDEX)\n"
            "• hashed_password (VARCHAR(255), PBKDF2)\n"
            "• full_name (VARCHAR(255), NOT NULL)\n"
            "• role (radiologist | researcher | admin)\n"
            "• auth_provider (local | google)\n"
            "• google_id (VARCHAR(100), UNIQUE)\n"
            "• medical_license (VARCHAR(100))\n"
            "• is_active (BOOLEAN)\n"
            "• created_at (DATETIME, UTC)", fontsize=8, color='#334155', linespacing=1.4)
    
    # Right Box: artery_platform.db
    p_clin = patches.FancyBboxPatch((5.4, 0.5), 4.1, 4.0, boxstyle="round,pad=0.1,rounding_size=0.15",
                                    facecolor='#FFFFFF', edgecolor='#059669', linewidth=1.8)
    ax.add_patch(p_clin)
    
    # Header Clin
    p_clin_hdr = patches.Rectangle((5.4, 4.0), 4.1, 0.5, facecolor='#059669')
    ax.add_patch(p_clin_hdr)
    ax.text(7.45, 4.25, "DATABASE 2: artery_platform.db (Clinical)", ha='center', va='center', color='white', fontweight='bold', fontsize=9)
    
    ax.text(5.6, 3.65, "TABLE: cases", fontweight='bold', fontsize=8.5, color='#0F172A')
    ax.text(5.6, 2.7, 
            "• id (PK)   • case_uid (UNIQUE UUID)\n"
            "• patient_id (Anonymized)   • modality (CT)\n"
            "• file_path   • analysis_status (COMPLETED)", fontsize=7.5, color='#334155', linespacing=1.3)
    
    ax.text(5.6, 2.35, "TABLE: analyses (FK -> cases.id)", fontweight='bold', fontsize=8.5, color='#0F172A')
    ax.text(5.6, 1.45, 
            "• id (PK)   • max_stenosis_percentage (FLOAT)\n"
            "• cad_rads_grade (CAD-RADS 0 to 5)\n"
            "• clinical_severity   • bifurcation_count\n"
            "• stenosis_findings_json   • execution_time", fontsize=7.5, color='#334155', linespacing=1.3)
    
    ax.text(5.6, 1.15, "TABLE: audit_logs (HIPAA Compliance)", fontweight='bold', fontsize=8.5, color='#0F172A')
    ax.text(5.6, 0.65, "• id (PK)   • timestamp   • user_id   • action   • details", fontsize=7.5, color='#334155')

    # Middle Boundary Wall
    ax.plot([4.95, 4.95], [0.5, 4.5], color='#DC2626', linestyle='--', linewidth=1.5)
    ax.text(4.95, 2.5, "HIPAA PRIVACY\nWALL", ha='center', va='center', rotation=90, 
            fontsize=8, fontweight='bold', color='#DC2626', bbox=dict(boxstyle="round,pad=0.2", facecolor="#FEE2E2", edgecolor="#DC2626"))

    plt.tight_layout()
    out_path = "docs/figures/fig2_dual_database_erd.png"
    plt.savefig(out_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {out_path}")

# ----------------- DIAGRAM 3: AI Pipeline Flow -----------------
def generate_pipeline_diagram():
    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.8)
    ax.axis('off')
    
    fig.patch.set_facecolor('#F8FAFC')
    ax.set_facecolor('#F8FAFC')
    
    ax.text(5, 4.5, "End-to-End Deep Learning & CAD-RADS 2.0 Quantification Pipeline", 
            ha='center', va='center', fontsize=13, fontweight='bold', color='#0A2540')
    
    stages = [
        ("1. DICOM Ingestion\n& HU Calibration", "pydicom Rescale Slope/Intercept\nDynamic Windowing (150-500 HU)", "#EFF6FF", "#3B82F6"),
        ("2. Vascular\nEnhancement", "Frangi Hessian Filter\nEigenvalue Tubular Response", "#F5F3FF", "#8B5CF6"),
        ("3. Attention U-Net\nSegmentation", "Spatial Attention Gates\nSub-Voxel Lumen Boundaries", "#ECFDF5", "#10B981"),
        ("4. Skeleton & EDT\nRadius Profiling", "3D Medial Axis Thinning\nEuclidean Distance Transform", "#FFFBEB", "#F59E0B"),
        ("5. CAD-RADS 2.0\nQuantification", "Rolling 85th Baseline D_ref\nClinical Grades (0 to 5)", "#FEF2F2", "#EF4444")
    ]
    
    box_w = 1.7
    box_h = 2.8
    y_pos = 1.0
    
    for i, (title, sub, bg, border) in enumerate(stages):
        x = 0.35 + i * 1.95
        p = patches.FancyBboxPatch((x, y_pos), box_w, box_h, boxstyle="round,pad=0.08,rounding_size=0.12",
                                    facecolor=bg, edgecolor=border, linewidth=1.5)
        ax.add_patch(p)
        ax.text(x + box_w/2, y_pos + box_h - 0.45, title, ha='center', va='center', fontsize=8, fontweight='bold', color='#0F172A')
        ax.text(x + box_w/2, y_pos + 0.9, sub, ha='center', va='center', fontsize=7, color='#475569')
        
        # Connectors
        if i < 4:
            ax.annotate('', xy=(x + box_w + 0.22, y_pos + box_h/2), xytext=(x + box_w + 0.03, y_pos + box_h/2),
                        arrowprops=dict(arrowstyle="->", color="#64748B", lw=1.5))
            
    # Bottom Benchmark Annotation
    p_bench = patches.FancyBboxPatch((0.35, 0.25), 9.3, 0.55, boxstyle="round,pad=0.05,rounding_size=0.08",
                                     facecolor='#F1F5F9', edgecolor='#CBD5E1', linewidth=1)
    ax.add_patch(p_bench)
    ax.text(5, 0.52, "Total End-to-End Latency: 0.77 Seconds (Target: < 2.0s) • GPU Accelerated (CUDA) / CPU Fallback", 
            ha='center', va='center', fontsize=8, fontweight='bold', color='#1E293B')

    plt.tight_layout()
    out_path = "docs/figures/fig3_ai_pipeline_flow.png"
    plt.savefig(out_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {out_path}")

# ----------------- DIAGRAM 4: UI Wireframe -----------------
def generate_ui_diagram():
    fig, ax = plt.subplots(figsize=(10, 5.0), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.0)
    ax.axis('off')
    
    fig.patch.set_facecolor('#0F172A') # Dark Mode UI
    ax.set_facecolor('#0F172A')
    
    # Outer Frame
    p_frame = patches.FancyBboxPatch((0.2, 0.2), 9.6, 4.6, boxstyle="round,pad=0.05,rounding_size=0.1",
                                    facecolor='#1E293B', edgecolor='#334155', linewidth=1.5)
    ax.add_patch(p_frame)
    
    # Top Navbar
    p_nav = patches.Rectangle((0.2, 4.2), 9.6, 0.6, facecolor='#0F172A')
    ax.add_patch(p_nav)
    ax.text(0.5, 4.5, "CardioVasc AI | Decision Support Platform", fontsize=9.5, fontweight='bold', color='#38BDF8', va='center')
    ax.text(4.5, 4.5, "[CAD-RADS 2.0]  [HIPAA De-Identified]  [Core Online]", fontsize=7.5, color='#94A3B8', va='center')
    ax.text(8.8, 4.5, "Dr. Laukik (Lead Radiologist) [v]", fontsize=8, color='#F8FAFC', va='center', ha='right')

    # Sub-header
    ax.text(0.5, 3.9, "STUDY PIPELINE: Automated Coronary Lumen Segmentation & Stenosis Grading", fontsize=8, color='#CBD5E1')
    ax.text(9.5, 3.9, "[+ New Case / Upload Scan]", fontsize=8, fontweight='bold', color='#38BDF8', ha='right')

    # Left Column: Cases Table
    p_tbl = patches.FancyBboxPatch((0.5, 0.5), 4.2, 3.1, boxstyle="round,pad=0.05,rounding_size=0.08",
                                  facecolor='#0F172A', edgecolor='#334155', linewidth=1)
    ax.add_patch(p_tbl)
    ax.text(0.7, 3.35, "ACTIVE PATIENT CASES", fontsize=8, fontweight='bold', color='#F8FAFC')
    
    rows = [
        ("CASE-7B8329F1", "PT-CORO-4019", "CCTA", "COMPLETED", "#10B981"),
        ("CASE-E28C91A4", "PT-CORO-1082", "CCTA", "COMPLETED", "#10B981"),
        ("CASE-4A015FB2", "PT-CORO-9240", "ICA", "PROCESSING", "#F59E0B"),
        ("CASE-9B1130D8", "PT-CORO-3318", "CCTA", "COMPLETED", "#10B981"),
        ("CASE-6F4412E9", "PT-CORO-7701", "CCTA", "PENDING", "#94A3B8")
    ]
    for idx, (cid, pid, mod, st, clr) in enumerate(rows):
        y = 2.95 - idx * 0.48
        bg_col = "#1E293B" if idx % 2 == 1 else "#0F172A"
        ax.add_patch(patches.Rectangle((0.6, y - 0.15), 4.0, 0.4, facecolor=bg_col))
        ax.text(0.7, y, cid[:11], fontsize=7, color='#CBD5E1', va='center')
        ax.text(2.1, y, pid, fontsize=7, color='#94A3B8', va='center')
        ax.text(3.3, y, mod, fontsize=7, color='#94A3B8', va='center')
        ax.text(4.4, y, st, fontsize=6.5, fontweight='bold', color=clr, va='center', ha='right')

    # Right Column: Viewport & Diagnosis
    p_insp = patches.FancyBboxPatch((4.9, 0.5), 4.7, 3.1, boxstyle="round,pad=0.05,rounding_size=0.08",
                                   facecolor='#0F172A', edgecolor='#334155', linewidth=1)
    ax.add_patch(p_insp)
    ax.text(5.1, 3.35, "CASE INSPECTION: CASE-7B8329F1", fontsize=8, fontweight='bold', color='#F8FAFC')
    ax.text(9.4, 3.35, "[🔬 RUN AI]  [📑 REPORT]", fontsize=7, fontweight='bold', color='#38BDF8', ha='right')

    # Viewport Boxes
    p_v1 = patches.Rectangle((5.1, 1.7), 2.1, 1.4, facecolor='#1E293B', edgecolor='#475569')
    ax.add_patch(p_v1)
    ax.text(6.15, 2.4, "Calibrated DICOM\nContrast Window", fontsize=7, color='#94A3B8', ha='center', va='center')

    p_v2 = patches.Rectangle((7.35, 1.7), 2.1, 1.4, facecolor='#1E293B', edgecolor='#475569')
    ax.add_patch(p_v2)
    ax.text(8.4, 2.4, "Attention U-Net Mask\n& Centerline Skeleton", fontsize=7, color='#38BDF8', ha='center', va='center')

    # CAD-RADS Card
    p_res = patches.Rectangle((5.1, 0.65), 4.35, 0.9, facecolor='#1E293B', edgecolor='#059669', linewidth=1.2)
    ax.add_patch(p_res)
    ax.text(5.3, 1.3, "CAD-RADS 3 • MODERATE STENOSIS", fontsize=7.5, fontweight='bold', color='#34D399')
    ax.text(5.3, 1.05, "Peak Diameter Narrowing: 64.28%  |  Bifurcations: 3  |  Confidence: 94.1%", fontsize=6.8, color='#CBD5E1')
    ax.text(5.3, 0.8, "Action: Functional FFR-CT or stress imaging recommended before cath.", fontsize=6.5, color='#94A3B8')

    plt.tight_layout()
    out_path = "docs/figures/fig4_ui_wireframe.png"
    plt.savefig(out_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {out_path}")

if __name__ == "__main__":
    generate_architecture_diagram()
    generate_erd_diagram()
    generate_pipeline_diagram()
    generate_ui_diagram()
