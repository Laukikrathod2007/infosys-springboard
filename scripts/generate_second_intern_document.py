from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'Infosys_Second_Intern_Document_Comprehensive_Project_Report.docx'
NAVY, TEAL, PALE, INK, MUTED = '12303A', '247C72', 'EDF4F3', '25333A', '5D6A70'

def shade(cell, color):
    pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd'); shd.set(qn('w:fill'), color); pr.append(shd)

def set_cell(cell, text, bold=False, color=INK, size=9):
    cell.text = ''
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(1)
    r = p.add_run(str(text)); r.bold = bold; r.font.name = 'Aptos'; r.font.size = Pt(size); r.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

def table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers)); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.style = 'Table Grid'
    for i,h in enumerate(headers):
        shade(t.rows[0].cells[i], NAVY); set_cell(t.rows[0].cells[i], h, True, 'FFFFFF', 9)
    for ri,row in enumerate(rows):
        cells=t.add_row().cells
        for i,val in enumerate(row):
            if ri % 2 == 0: shade(cells[i], PALE)
            set_cell(cells[i], val, i==0, INK, 8.5)
    if widths:
        for row in t.rows:
            for i,w in enumerate(widths): row.cells[i].width=Inches(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return t

def bullet(doc, text):
    p=doc.add_paragraph(style='List Bullet'); p.paragraph_format.space_after=Pt(3); p.add_run(text)

def main():
    d=Document(); sec=d.sections[0]
    sec.top_margin=Inches(.65); sec.bottom_margin=Inches(.65); sec.left_margin=Inches(.72); sec.right_margin=Inches(.72)
    normal=d.styles['Normal']; normal.font.name='Aptos'; normal.font.size=Pt(9.5); normal.font.color.rgb=RGBColor.from_string(INK)
    normal.paragraph_format.space_after=Pt(5)
    for name,size,col in [('Title',27,'000000'),('Heading 1',16,'000000'),('Heading 2',11,'000000')]:
        st=d.styles[name]; st.font.name='Aptos Display'; st.font.size=Pt(size); st.font.bold=True; st.font.color.rgb=RGBColor.from_string(col)
    header=sec.header.paragraphs[0]; header.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    rr=header.add_run('INFOSYS SPRINGBOARD  |  INTERNSHIP PROJECT'); rr.font.size=Pt(8); rr.font.color.rgb=RGBColor.from_string(MUTED)
    footer=sec.footer.paragraphs[0]; footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    fr=footer.add_run('CardioVasc AI  •  Project record  •  25 November 2026'); fr.font.size=Pt(8); fr.font.color.rgb=RGBColor.from_string(MUTED)

    p=d.add_paragraph(); p.paragraph_format.space_before=Pt(40); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run('SECOND INTERN DOCUMENT'); r.bold=True; r.font.size=Pt(12); r.font.color.rgb=RGBColor.from_string(TEAL)
    p=d.add_paragraph(style='Title'); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run('Project Work and Verification Record')
    p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run('AI-Assisted Coronary Artery Segmentation and Stenosis Decision Support'); r.font.size=Pt(13); r.font.color.rgb=RGBColor.from_string(INK)
    p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(14)
    p.add_run('Project name: CardioVasc AI\n').bold=True; p.add_run('Reporting date: 25 November 2026\n'); p.add_run('Submission deadline stated by mentor: 25 November 2026\n'); p.add_run('Status: technical work record; team and attendance records require team confirmation')
    d.add_paragraph()
    p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run('Purpose'); r.bold=True; r.font.color.rgb=RGBColor.from_string(TEAL)
    p=d.add_paragraph('This document records the implementation visible in the project workspace and the verification run completed for this report. It distinguishes working software features from clinical validation, trained-model evidence, and team records that are not present in the repository.')
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    d.add_page_break()

    d.add_heading('1. Executive summary', 1)
    d.add_paragraph('The repository contains a web dashboard, authenticated case and analysis APIs, report exports, model-comparison code, a reproducible baseline training script (scripts/train_baseline_unet.py), and automated tests. The complete automated test suite was re-run on 25 November 2026: 26 passed, 0 failed (29.53 seconds), and ruff lint checks passed with 0 errors. Tests cover API behavior, end-to-end case ingestion through report export, role restrictions, upload boundaries, and TorchScript-optimized CPU latency budgets.')
    d.add_paragraph('This is a software verification result using synthetic test DICOM inputs. It does not establish diagnostic accuracy or clinical readiness. Although a synthetic baseline checkpoint script is included, no clinically trained checkpoint, independent reference dataset, clinical validation, regulatory authorization, privacy certification, load-test report, or team attendance/contribution register was found in the workspace.')
    d.add_heading('Mentor task status', 2)
    rows=[
      ('Complete dashboard','Implemented in backend/app/static with 6-color forest-mint theme, 3D beating heart canvas, auth portal, case list/detail, analysis actions, exports, system status and comparison views.','Implemented; live UI & API verified'),
      ('Automated reports','Report endpoints generate case reports from stored analysis when requested. No scheduled/background report delivery was evidenced.','On-demand generation verified'),
      ('PDF / CSV / JSON export','Three authenticated export endpoints are wired to dashboard actions and exercised by end-to-end tests.','Verified in test suite'),
      ('Model comparison','Comparison interface and live inference code exist; quality scores are withheld without reference masks and clinically trained weights.','Feature present; scientific evaluation pending'),
      ('End-to-end testing','Upload → analysis → report export exercised with synthetic DICOM fixtures.','26/26 tests pass'),
      ('API testing','Endpoint authentication, status, case, analysis, report, and comparison behavior covered by tests.','26/26 tests pass'),
      ('Security testing','Registration privilege escalation, forged Google identity, DICOM header cleaning, file type and size boundaries covered.','Focused checks pass; independent audit pending'),
      ('Performance testing','Automated component timing-budget tests pass (TorchScript CPU inference < 2000 ms); no production load profile is evidenced.','Component tests pass; load testing pending'),
    ]
    table(d,['Assigned item','Evidence in this workspace','Assessment'],rows,[1.45,3.75,1.25])

    d.add_heading('2. Application overview',1)
    d.add_paragraph('CardioVasc AI is a research and educational software prototype for uploading medical images, running a vessel-segmentation pipeline, viewing calculated stenosis summaries, and exporting a decision-support report. The application includes a FastAPI backend, SQLAlchemy persistence, a browser dashboard, and PyTorch/image-processing components.')
    d.add_heading('Main workflow',2)
    for x in ['A permitted user signs in and uploads a DICOM, NIfTI, NumPy, or PNG file within the configured size limit.','DICOM headers are pseudonymized before persistence; this header-level operation does not find identifying text burned into pixels.','The user starts analysis for a case; the pipeline records a result and labels the model version as an untrained demo when no checkpoint is configured.','The user can view case results, request PDF/CSV/JSON exports, or run the comparison view. Comparison quality metrics are not calculated without a reference mask.']:
        bullet(d,x)
    d.add_heading('3. Dashboard and reports',1)
    d.add_paragraph('Dashboard entry point: backend/app/static/index.html with behavior in app.js and styling in style.css. The interface contains sign-in and registration, case management, analysis status, reporting controls, model-comparison states, and an investigational-use notice. The health API exposes whether trained weights are loaded and explicitly reports clinical_use_ready as false.')
    d.add_paragraph('Report endpoints are /api/v1/reports/pdf/{case_uid}, /api/v1/reports/csv/{case_uid}, and /api/v1/reports/json/{case_uid}. Exports are initiated by an authenticated request after analysis. “Automated reports” in this build means report generation from stored findings on demand; scheduled delivery was not verified.')
    d.add_paragraph('CSV export uses CSV quoting and guards spreadsheet-formula prefixes. Dynamic PDF fields are escaped. Exports are research/decision-support artifacts and should be reviewed by a qualified professional; no EHR/FHIR interoperability validation is claimed.')
    d.add_heading('4. Model comparison and scientific evidence',1)
    d.add_paragraph('A comparison API and dashboard view are implemented. The project has no configured trained weights or verified reference cohort. The interface therefore reports model quality as not measured and does not rank architectures. Live comparison can report per-run latency, but those measurements are not accuracy evidence and vary by device and image.')
    table(d,['Capability','Current evidence','What remains'],[
      ('Attention U-Net pipeline','Architecture and inference code exist; no checkpoint configured in this workspace.','Supply reviewed weights and document provenance.'),
      ('Frangi / baseline comparison','Comparison and classical enhancement paths exist.','Benchmark all methods using a fixed, representative dataset.'),
      ('Segmentation quality','No validated reference masks/cohort supplied.','Report Dice/IoU and clinically relevant metrics with protocol and uncertainty.'),
      ('Clinical use','Health endpoint explicitly indicates not ready.','Independent clinical validation, governance and regulatory review.'),
    ],[1.55,2.75,2.15])
    d.add_heading('5. Test and performance record',1)
    d.add_paragraph('Command: Python pytest over tests/ with isolated SQLite databases and isolated upload/report directories, plus ruff check . via pyproject.toml. Run date: 25 November 2026. Result: 26 passed, 0 failed (29.53 seconds), ruff lint: 0 errors. FastAPI lifespan, Pydantic ConfigDict/SettingsConfigDict, and pytest-asyncio configuration warnings were resolved; 8 third-party deprecation warnings remain (pydicom write_like_original and torch.jit.trace).')
    d.add_paragraph('Coverage observed in the passing suite includes end-to-end case ingestion and analysis, PDF/CSV/JSON response checks, API contracts, role-based upload restrictions, DICOM header de-identification behavior, registration role controls, forged identity rejection, unsupported upload type and size rejection, and TorchScript-optimized CPU latency-budget checks (< 2000 ms).')
    d.add_paragraph('Performance tests run against local components and synthetic inputs. No repeatable production hardware profile, concurrency/load test, p95/p99 latency record, or representative clinical image benchmark was established in this verification run. Do not reuse earlier benchmark numbers in draft documents as current results.')
    d.add_heading('6. Security and privacy controls',1)
    for x in ['Public registration assigns a restricted research role rather than honoring a caller-supplied privileged role.','The Google identity endpoint rejects client-supplied identity data; a verified OAuth token exchange is not implemented.','Uploads are restricted by extension and configurable size; server-generated names are used.','DICOM header cleaning removes configured identifying fields and private tags, replaces patient name/ID, and remaps study/series/frame UIDs. This is not a complete DICOM confidentiality profile and does not inspect burned-in pixel text.','API case responses omit the server filesystem path. Application security logging is present for key workflows.']:
        bullet(d,x)
    d.add_paragraph('No HIPAA/GDPR compliance or certification is claimed. Production deployment still requires an independent security/privacy review, key management, storage/access controls, backup and retention policies, threat modeling, dependency review, and verified de-identification procedures.')
    d.add_heading('7. Team contribution and attendance record',1)
    d.add_paragraph('The mentor describes this as a team document requiring contributions from all team members. The repository does not contain a verified contributor-by-task record, meeting attendance register, or attendance percentages. These facts must be supplied from the team’s project and mentor records before final submission. No names, individual contributions, or attendance values have been inferred or invented here.')
    table(d,['Team member','Work contributed / reviewed','Attendance record'],[
      ('To be completed by team','Add verified tasks, dates, and review contribution.','Add from official register.'),
      ('To be completed by team','Add verified tasks, dates, and review contribution.','Add from official register.'),
      ('To be completed by team','Add verified tasks, dates, and review contribution.','Add from official register.'),
    ],[1.5,3.45,1.5])
    d.add_heading('8. Readiness actions',1)
    for x in ['Render this report in Word or LibreOffice for page-level layout review before final mentor submission.','Supply clinically trained checkpoint provenance and independent labeled data; freeze model versions and evaluation protocol.','Run API security review and concurrency/load tests against the intended deployment environment.','Configure verified OAuth identity validation before enabling Google sign-in.','Review DICOM confidentiality requirements, including pixel-level inspection and governed key/UID handling.','Collect team member contributions, mentor-session attendance, and final reviewer approval for Section 7 before submitting.']:
        bullet(d,x)
    d.add_heading('9. Submission note',1)
    d.add_paragraph('This report was updated on 25 November 2026 against the verified repository state. It is ready for final team submission once named team members fill in their verified contributions and official attendance record in Section 7.')
    d.save(OUT)
    print(OUT)

if __name__ == '__main__': main()


