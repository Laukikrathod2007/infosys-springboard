"""
API v1: Clinical Report Generation & Export Endpoints
Generates formal clinician reports with CAD-RADS categorization and required disclaimers.
Supports PDF, CSV, and JSON export formats.
"""

import csv
import io
from typing import Any, Dict, List, cast
from xml.sax.saxutils import escape
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models.database_models import Analysis, User
from backend.app.api.deps import get_accessible_case, get_current_user
from backend.app.core.logger import log_clinical_audit

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

router = APIRouter(prefix="/reports", tags=["Clinical Report Generation"])

@router.get("/json/{case_uid}")
def export_json_report(
    case_uid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generates structured JSON clinical analysis report."""
    case = get_accessible_case(case_uid, db, current_user)

    analysis = db.query(Analysis).filter(Analysis.case_id == case.id).order_by(Analysis.created_at.desc()).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="No analysis found for this case.")

    report = {
        "report_type": "Quantitative Coronary Artery Stenosis Analysis",
        "case_uid": case.case_uid,
        "patient_id": case.patient_id,
        "imaging_modality": case.imaging_modality,
        "anatomical_region": case.anatomical_region,
        "model_version": analysis.model_version,
        "max_stenosis_percentage": analysis.max_stenosis_percentage,
        "cad_rads_grade": analysis.cad_rads_grade,
        "clinical_severity": analysis.clinical_severity,
        "clinical_recommendation": analysis.recommended_action,
        "bifurcations_detected": analysis.bifurcation_count,
        "stenosis_lesions": analysis.stenosis_findings_json,
        "regulatory_disclaimer": "AI-ASSISTED CLINICAL DECISION-SUPPORT REPORT. For investigational and research decision-support only. Not a standalone primary diagnostic decision."
    }

    log_clinical_audit(user_id=str(current_user.id), role=cast(str, current_user.role), action="REPORT_EXPORTED_JSON", case_id=case_uid)
    return report

@router.get("/csv/{case_uid}")
def export_csv_report(
    case_uid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Exports detected stenotic lesions as a CSV table for medical research cohorts."""
    case = get_accessible_case(case_uid, db, current_user)

    analysis = db.query(Analysis).filter(Analysis.case_id == case.id).order_by(Analysis.created_at.desc()).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="No analysis found for this case.")

    csv_output = io.StringIO(newline="")
    writer = csv.writer(csv_output)
    writer.writerow(["lesion_id", "centerline_index", "stenosis_diameter_mm", "ref_diameter_mm", "stenosis_pct", "cad_rads", "severity", "confidence"])
    findings = cast(List[Dict[str, Any]], analysis.stenosis_findings_json or [])
    if findings:
        for lesion in findings:
            row = [lesion.get(key, "") for key in (
                "lesion_id", "centerline_index", "d_stenosis_mm", "d_reference_mm",
                "stenosis_percentage", "cad_rads_grade", "severity", "confidence_score",
            )]
            # Spreadsheet applications may execute formula-like cells on open.
            writer.writerow([f"'{value}" if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")) else value for value in row])
    else:
        writer.writerow(["NO_LESION", "N/A", "N/A", "N/A", 0.0, "CAD-RADS 0", "Normal", 1.0])

    csv_data = csv_output.getvalue()
    log_clinical_audit(user_id=str(current_user.id), role=cast(str, current_user.role), action="REPORT_EXPORTED_CSV", case_id=case_uid)
    return Response(content=csv_data, media_type="text/csv", headers={"Content-Disposition": f"attachment; filename=stenosis_report_{case_uid}.csv"})

@router.get("/pdf/{case_uid}")
def export_pdf_report(
    case_uid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generates a formal clinical decision-support PDF report with CAD-RADS consensus scoring."""
    case = get_accessible_case(case_uid, db, current_user)

    analysis = db.query(Analysis).filter(Analysis.case_id == case.id).order_by(Analysis.created_at.desc()).first()
    if not analysis:
        raise HTTPException(status_code=404, detail="No analysis found for this case.")

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#0f172a')
    )
    subtitle_style = ParagraphStyle(
        'DocSub',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#64748b')
    )
    section_heading = ParagraphStyle(
        'SecHead',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#0284c7'),
        spaceBefore=10,
        spaceAfter=6
    )
    cell_style = ParagraphStyle(
        'CellText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#334155')
    )
    cell_bold = ParagraphStyle(
        'CellBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#0f172a')
    )
    disclaimer_style = ParagraphStyle(
        'Disclaimer',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor('#94a3b8')
    )

    story = []

    # 1. Header
    story.append(Paragraph("CardioVasc AI | Clinical Stenosis Decision Support", title_style))
    story.append(Paragraph("Automated Artery Segmentation, Centerline Extraction & CAD-RADS™ 2.0 Assessment", subtitle_style))
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#0284c7'), spaceAfter=14))

    # 2. Patient & Study Profile Table
    story.append(Paragraph("1. Study & Patient Demographics", section_heading))
    patient_data = [
        [Paragraph("Case Identifier", cell_bold), Paragraph(escape(str(case.case_uid)), cell_style),
         Paragraph("Imaging Modality", cell_bold), Paragraph(escape(str(case.imaging_modality)), cell_style)],
        [Paragraph("Anonymized Patient ID", cell_bold), Paragraph(escape(str(case.patient_id)), cell_style),
         Paragraph("Target Vascular Bed", cell_bold), Paragraph(escape(str(case.anatomical_region)), cell_style)],
        [Paragraph("Age / Biological Sex", cell_bold), Paragraph(f"{escape(str(case.age or 'N/A'))} yrs / {escape(str(case.gender or 'N/A'))}", cell_style),
         Paragraph("Study Timestamp", cell_bold), Paragraph(str(case.created_at.strftime('%Y-%m-%d %H:%M UTC') if case.created_at else 'N/A'), cell_style)],
    ]
    t_patient = Table(patient_data, colWidths=[130, 140, 130, 132])
    t_patient.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_patient)
    story.append(Spacer(1, 12))

    # 3. AI Quantitative Stenosis Summary Card
    story.append(Paragraph("2. AI Quantitative Stenosis & CAD-RADS™ Consensus", section_heading))

    # Severity Color
    grade = analysis.cad_rads_grade or "CAD-RADS 0"
    if "CAD-RADS 0" in grade:
        grade_bg = colors.HexColor('#ecfdf5')
        grade_text_color = colors.HexColor('#047857')
    elif "CAD-RADS 1" in grade or "CAD-RADS 2" in grade:
        grade_bg = colors.HexColor('#fefce8')
        grade_text_color = colors.HexColor('#b45309')
    else:
        grade_bg = colors.HexColor('#fef2f2')
        grade_text_color = colors.HexColor('#b91c1c')

    cad_rads_style = ParagraphStyle(
        'CADRadsStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=grade_text_color
    )

    summary_data = [
        [Paragraph("Standard CAD-RADS™ Grade", cell_bold), Paragraph(grade, cad_rads_style)],
        [Paragraph("Maximum Diameter Narrowing", cell_bold), Paragraph(f"<b>{analysis.max_stenosis_percentage:.2f}%</b>", cell_style)],
        [Paragraph("Clinical Severity Category", cell_bold), Paragraph(escape(str(analysis.clinical_severity or "N/A")), cell_style)],
        [Paragraph("Centerline Nodes / Bifurcations", cell_bold), Paragraph(f"{analysis.vessel_points_count} points / {analysis.bifurcation_count} bifurcations", cell_style)],
        [Paragraph("AI Engine & Model Version", cell_bold), Paragraph(f"{analysis.model_version} (Inference: {analysis.execution_time_seconds:.2f}s)", cell_style)],
        [Paragraph("Guideline Recommended Action", cell_bold), Paragraph(escape(str(analysis.recommended_action or "N/A")), cell_style)]
    ]
    t_summary = Table(summary_data, colWidths=[180, 352])
    t_summary.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f1f5f9')),
        ('BACKGROUND', (1,0), (1,0), grade_bg),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('PADDING', (0,0), (-1,-1), 6),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(t_summary)
    story.append(Spacer(1, 14))

    # 4. Discrete Lesion Breakdown
    story.append(Paragraph("3. Discrete Lesion Spatial Breakdown", section_heading))
    lesion_headers = [
        Paragraph("Lesion ID", cell_bold),
        Paragraph("Centerline Index", cell_bold),
        Paragraph("Lesion Diameter", cell_bold),
        Paragraph("Ref Diameter", cell_bold),
        Paragraph("Narrowing %", cell_bold),
        Paragraph("CAD-RADS", cell_bold),
        Paragraph("Confidence", cell_bold)
    ]
    lesion_rows = [lesion_headers]
    findings = cast(List[Dict[str, Any]], analysis.stenosis_findings_json or [])
    if findings:
        for lesion in findings:
            lesion_rows.append([
                Paragraph(escape(str(lesion.get("lesion_id", "L-01"))), cell_style),
                Paragraph(str(lesion.get("centerline_index", "N/A")), cell_style),
                Paragraph(f"{lesion.get('d_stenosis_mm', 0):.2f} mm", cell_style),
                Paragraph(f"{lesion.get('d_reference_mm', 0):.2f} mm", cell_style),
                Paragraph(f"<b>{lesion.get('stenosis_percentage', 0):.1f}%</b>", cell_style),
                Paragraph(escape(str(lesion.get("cad_rads_grade", "-"))), cell_style),
                Paragraph(
                    f"{lesion['confidence_score'] * 100:.1f}%" if lesion.get("confidence_score") is not None else "n/a",
                    cell_style,
                ),
            ])
    else:
        lesion_rows.append([
            Paragraph("No discrete stenosis detected above clinical threshold (>=25%). Lumen is patent.", cell_style),
            "", "", "", "", "", ""
        ])

    t_lesions = Table(lesion_rows, colWidths=[70, 85, 75, 75, 75, 75, 77])
    t_lesions.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#e2e8f0')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('PADDING', (0,0), (-1,-1), 5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    if not findings:
        t_lesions.setStyle(TableStyle([
            ('SPAN', (0,1), (-1,1)),
            ('BACKGROUND', (0,1), (-1,1), colors.HexColor('#f8fafc')),
        ]))
    story.append(t_lesions)
    story.append(Spacer(1, 20))

    # 5. Regulatory & Clinical Disclaimer
    story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor('#cbd5e1'), spaceAfter=8))
    story.append(Paragraph(
        "<b>REGULATORY NOTICE & CLINICAL DISCLAIMER:</b> This report is generated by CardioVasc AI as an investigational "
        "Clinical Decision-Support System (CDSS) in compliance with CAD-RADS™ 2.0 consensus criteria. "
        "It does not constitute an autonomous primary diagnostic device. All luminal boundary tracings, centerline topologies, "
        "and stenosis percentages must be reviewed and confirmed by a board-certified radiologist or cardiologist prior to initiating therapy.",
        disclaimer_style
    ))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"Exported by: {escape(str(current_user.full_name))} ({escape(str(current_user.role))}) | Export event recorded in the application audit log.",
        disclaimer_style
    ))

    doc.build(story)
    buffer.seek(0)
    pdf_bytes = buffer.getvalue()

    log_clinical_audit(user_id=str(current_user.id), role=cast(str, current_user.role), action="REPORT_EXPORTED_PDF", case_id=case_uid)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=stenosis_report_{case_uid}.pdf"}
    )
