"""Generates a formatted DOCX version of PROJECT_PROGRESS_REPORT.md."""
from pathlib import Path
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
MD_PATH = ROOT / "PROJECT_PROGRESS_REPORT.md"
OUT_PATH = ROOT / "PROJECT_PROGRESS_REPORT.docx"
NAVY, TEAL, PALE, INK, MUTED = "12303A", "247C72", "EDF4F3", "25333A", "5D6A70"


def shade(cell, color: str):
    pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), color)
    pr.append(shd)


def add_formatted_runs(p, text: str, base_size: float = 9.5, base_color: str = INK):
    parts = re.split(r"(\*\*.*?\*\*|`.*?`)", text.replace("<br>", "; "))
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = p.add_run(part[2:-2])
            r.bold = True
            r.font.name = "Aptos"
            r.font.size = Pt(base_size)
            r.font.color.rgb = RGBColor.from_string(base_color)
        elif part.startswith("`") and part.endswith("`"):
            r = p.add_run(part[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(max(8.0, base_size - 0.5))
            r.font.color.rgb = RGBColor.from_string(TEAL)
        else:
            r = p.add_run(part)
            r.font.name = "Aptos"
            r.font.size = Pt(base_size)
            r.font.color.rgb = RGBColor.from_string(base_color)


def flush_table(doc, rows):
    if len(rows) < 2:
        return
    headers = rows[0]
    body = [r for r in rows[1:] if not all(set(c.strip()) <= set("-: ") for c in r)]
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    for i, h in enumerate(headers):
        shade(t.rows[0].cells[i], NAVY)
        p = t.rows[0].cells[i].paragraphs[0]
        p.paragraph_format.space_after = Pt(1)
        r = p.add_run(h.strip())
        r.bold = True
        r.font.name = "Aptos"
        r.font.size = Pt(8.5)
        r.font.color.rgb = RGBColor.from_string("FFFFFF")
    for ri, row in enumerate(body):
        cells = t.add_row().cells
        for i in range(len(headers)):
            val = row[i].strip() if i < len(row) else ""
            if ri % 2 == 0:
                shade(cells[i], PALE)
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            add_formatted_runs(p, val, base_size=8.5, base_color=INK)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def main():
    d = Document()
    sec = d.sections[0]
    sec.top_margin = Inches(0.65)
    sec.bottom_margin = Inches(0.65)
    sec.left_margin = Inches(0.72)
    sec.right_margin = Inches(0.72)

    normal = d.styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = Pt(9.5)
    normal.font.color.rgb = RGBColor.from_string(INK)
    normal.paragraph_format.space_after = Pt(4)

    header = sec.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = header.add_run("INFOSYS SPRINGBOARD  |  PROJECT PROGRESS REPORT (M1 → 25 NOV 2026)")
    hr.font.size = Pt(8)
    hr.font.color.rgb = RGBColor.from_string(MUTED)

    lines = MD_PATH.read_text(encoding="utf-8").splitlines()
    table_buf = []
    for raw in lines:
        line = raw.rstrip()
        if line.startswith("|") and line.endswith("|"):
            cols = [c.strip() for c in line.strip("|").split("|")]
            table_buf.append(cols)
            continue
        elif table_buf:
            flush_table(d, table_buf)
            table_buf = []

        if not line or line == "---":
            continue
        if line.startswith("# "):
            p = d.add_paragraph(style="Title")
            p.add_run(line[2:].strip())
        elif line.startswith("## "):
            d.add_heading(line[3:].strip(), level=1)
        elif line.startswith("### "):
            d.add_heading(line[4:].strip(), level=2)
        elif line.startswith("> "):
            p = d.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.25)
            add_formatted_runs(p, line[2:].strip(), base_size=9.0, base_color=MUTED)
        elif line.startswith("- "):
            p = d.add_paragraph(style="List Bullet")
            p.paragraph_format.space_after = Pt(2)
            add_formatted_runs(p, line[2:].strip())
        elif re.match(r"^\d+\.\s+", line):
            p = d.add_paragraph(style="List Number")
            p.paragraph_format.space_after = Pt(2)
            add_formatted_runs(p, re.sub(r"^\d+\.\s+", "", line))
        else:
            p = d.add_paragraph()
            add_formatted_runs(p, line)

    if table_buf:
        flush_table(d, table_buf)

    d.save(OUT_PATH)
    print(f"Generated {OUT_PATH} ({OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
