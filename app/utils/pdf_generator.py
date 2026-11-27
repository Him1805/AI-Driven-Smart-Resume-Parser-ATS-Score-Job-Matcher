"""
Generate a polished resume PDF and DOCX from ExtractedResumeData.
Uses ReportLab for PDF and python-docx for DOCX.
"""
import io
import os
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER

from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH


# ── PDF Generator ────────────────────────────────────────────────────────────

def generate_resume_pdf(data: dict) -> bytes:
    """
    data: dict representation of ExtractedResumeData fields.
    Returns PDF as bytes.
    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )

    styles = getSampleStyleSheet()
    PRIMARY = colors.HexColor("#1a56db")
    DARK = colors.HexColor("#111827")
    GREY = colors.HexColor("#6b7280")

    name_style = ParagraphStyle(
        "Name", fontSize=22, textColor=DARK, spaceAfter=4,
        fontName="Helvetica-Bold", alignment=TA_CENTER,
    )
    contact_style = ParagraphStyle(
        "Contact", fontSize=9, textColor=GREY, spaceAfter=2,
        fontName="Helvetica", alignment=TA_CENTER,
    )
    section_style = ParagraphStyle(
        "Section", fontSize=11, textColor=PRIMARY, spaceBefore=10, spaceAfter=4,
        fontName="Helvetica-Bold",
    )
    body_style = ParagraphStyle(
        "Body", fontSize=9.5, textColor=DARK, spaceAfter=3,
        fontName="Helvetica", leading=14,
    )
    bold_body = ParagraphStyle(
        "BoldBody", fontSize=9.5, textColor=DARK, spaceAfter=2,
        fontName="Helvetica-Bold",
    )

    story = []

    # Name
    name = data.get("full_name") or "Resume"
    story.append(Paragraph(name, name_style))

    # Contact line
    contact_parts = []
    if data.get("email"):
        contact_parts.append(data["email"])
    if data.get("phone"):
        contact_parts.append(data["phone"])
    if data.get("address"):
        contact_parts.append(data["address"])
    if data.get("linkedin"):
        contact_parts.append(data["linkedin"])
    if contact_parts:
        story.append(Paragraph("  |  ".join(contact_parts), contact_style))

    story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY, spaceAfter=6))

    # Professional Summary
    if data.get("professional_summary"):
        story.append(Paragraph("PROFESSIONAL SUMMARY", section_style))
        story.append(Paragraph(data["professional_summary"], body_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#e5e7eb")))

    # Skills
    tech_skills = data.get("technical_skills") or []
    prog_langs = data.get("programming_languages") or []
    tools = data.get("tools_technologies") or []
    all_skills = list({*tech_skills, *prog_langs, *tools})
    if all_skills:
        story.append(Paragraph("TECHNICAL SKILLS", section_style))
        story.append(Paragraph(", ".join(all_skills), body_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#e5e7eb")))

    # Work Experience
    experiences = data.get("work_experience") or []
    if experiences:
        story.append(Paragraph("WORK EXPERIENCE", section_style))
        for exp in experiences:
            title_co = f"{exp.get('title', '')} — {exp.get('company', '')}"
            story.append(Paragraph(title_co, bold_body))
            period = f"{exp.get('start_date', '')} – {exp.get('end_date', 'Present')}"
            if exp.get("location"):
                period += f"  |  {exp['location']}"
            story.append(Paragraph(period, contact_style))
            if exp.get("description"):
                for bullet in _to_bullets(exp["description"]):
                    story.append(Paragraph(f"• {bullet}", body_style))
            story.append(Spacer(1, 4))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#e5e7eb")))

    # Education
    education = data.get("education") or []
    if education:
        story.append(Paragraph("EDUCATION", section_style))
        for edu in education:
            deg_inst = f"{edu.get('degree', '')} — {edu.get('institution', '')}"
            story.append(Paragraph(deg_inst, bold_body))
            yr = edu.get("year", "")
            gpa = edu.get("gpa", "")
            detail = "  |  ".join(filter(None, [yr, gpa]))
            if detail:
                story.append(Paragraph(detail, contact_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#e5e7eb")))

    # Projects
    projects = data.get("projects") or []
    if projects:
        story.append(Paragraph("PROJECTS", section_style))
        for proj in projects:
            story.append(Paragraph(proj.get("name", "Project"), bold_body))
            if proj.get("technologies"):
                tech_line = "Technologies: " + ", ".join(proj["technologies"])
                story.append(Paragraph(tech_line, contact_style))
            if proj.get("description"):
                for bullet in _to_bullets(proj["description"]):
                    story.append(Paragraph(f"• {bullet}", body_style))
            story.append(Spacer(1, 4))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#e5e7eb")))

    # Certifications
    certs = data.get("certifications") or []
    if certs:
        story.append(Paragraph("CERTIFICATIONS", section_style))
        for cert in certs:
            if isinstance(cert, dict):
                story.append(Paragraph(f"• {cert.get('name', cert)}", body_style))
            else:
                story.append(Paragraph(f"• {cert}", body_style))

    # Achievements
    achievements = data.get("achievements") or []
    if achievements:
        story.append(Paragraph("ACHIEVEMENTS", section_style))
        for ach in achievements:
            story.append(Paragraph(f"• {ach}", body_style))

    doc.build(story)
    return buf.getvalue()


# ── DOCX Generator ───────────────────────────────────────────────────────────

def generate_resume_docx(data: dict) -> bytes:
    doc = Document()

    # Page margins
    for section in doc.sections:
        section.top_margin = Inches(0.7)
        section.bottom_margin = Inches(0.7)
        section.left_margin = Inches(0.9)
        section.right_margin = Inches(0.9)

    PRIMARY = RGBColor(0x1a, 0x56, 0xdb)
    DARK = RGBColor(0x11, 0x18, 0x27)

    def add_section_heading(text):
        p = doc.add_paragraph()
        run = p.add_run(text.upper())
        run.bold = True
        run.font.color.rgb = PRIMARY
        run.font.size = Pt(11)
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(2)
        p.add_run().add_break()  # thin separator via paragraph border would need XML

    def add_body(text, bold=False):
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.font.size = Pt(9.5)
        run.bold = bold
        run.font.color.rgb = DARK

    # Name
    name_para = doc.add_paragraph()
    name_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = name_para.add_run(data.get("full_name") or "Resume")
    run.bold = True
    run.font.size = Pt(20)
    run.font.color.rgb = DARK

    # Contact
    contact_parts = [
        data.get("email", ""), data.get("phone", ""), data.get("linkedin", "")
    ]
    contact_line = "  |  ".join(p for p in contact_parts if p)
    if contact_line:
        cp = doc.add_paragraph(contact_line)
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in cp.runs:
            run.font.size = Pt(9)
            run.font.color.rgb = RGBColor(0x6b, 0x72, 0x80)

    if data.get("professional_summary"):
        add_section_heading("Professional Summary")
        add_body(data["professional_summary"])

    tech_skills = list({*(data.get("technical_skills") or []),
                        *(data.get("programming_languages") or []),
                        *(data.get("tools_technologies") or [])})
    if tech_skills:
        add_section_heading("Technical Skills")
        add_body(", ".join(tech_skills))

    experiences = data.get("work_experience") or []
    if experiences:
        add_section_heading("Work Experience")
        for exp in experiences:
            add_body(f"{exp.get('title', '')} — {exp.get('company', '')}", bold=True)
            period = f"{exp.get('start_date', '')} – {exp.get('end_date', 'Present')}"
            add_body(period)
            if exp.get("description"):
                for bullet in _to_bullets(exp["description"]):
                    add_body(f"• {bullet}")

    education = data.get("education") or []
    if education:
        add_section_heading("Education")
        for edu in education:
            add_body(f"{edu.get('degree', '')} — {edu.get('institution', '')}", bold=True)
            add_body(f"{edu.get('year', '')}  {edu.get('gpa', '')}".strip())

    projects = data.get("projects") or []
    if projects:
        add_section_heading("Projects")
        for proj in projects:
            add_body(proj.get("name", "Project"), bold=True)
            if proj.get("description"):
                for bullet in _to_bullets(proj["description"]):
                    add_body(f"• {bullet}")

    certs = data.get("certifications") or []
    if certs:
        add_section_heading("Certifications")
        for cert in certs:
            name = cert.get("name", cert) if isinstance(cert, dict) else cert
            add_body(f"• {name}")

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


# ── Helpers ──────────────────────────────────────────────────────────────────

def _to_bullets(text) -> list:
    if isinstance(text, list):
        return text
    # Split on common bullet/newline patterns
    import re
    lines = re.split(r"[•\-\n]+", str(text))
    return [l.strip() for l in lines if l.strip()]
