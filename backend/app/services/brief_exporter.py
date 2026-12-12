import io
import re
from datetime import UTC, datetime
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, ns
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

BRAND_PURPLE = colors.HexColor("#5B21B6")
BRAND_PURPLE_LIGHT = colors.HexColor("#F5F3FF")
SLATE_DARK = colors.HexColor("#0F172A")
SLATE_MUTED = colors.HexColor("#475569")
BORDER_GRAY = colors.HexColor("#CBD5E1")

STATUS_LABELS = {
    "unresolved": "Unresolved",
    "resolved": "Resolved",
    "needs_client_clarification": "Needs Client Clarification",
}


def _safe_str(value: Any, fallback: str = "To Be Confirmed") -> str:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return fallback


def _slugify_filename(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (title or "project-brief").lower()).strip("-")
    return slug[:60] or "project-brief"


def _extract_domain_items(
    confirmed: list[dict[str, Any]],
    missing: list[dict[str, Any]],
    keywords: tuple[str, ...],
    categories: tuple[str, ...] = (),
) -> list[str]:
    matches: list[str] = []
    for item in confirmed:
        cat = str(item.get("category") or "").lower()
        req = str(item.get("requirement") or "").strip()
        ev = str(item.get("evidence") or "").strip()
        combined = f"{req} {ev}".lower()
        if (
            ((cat in categories) or any(kw in combined for kw in keywords))
            and req
            and req not in matches
        ):
            matches.append(f"{req} (Evidence: \"{ev}\")" if ev else req)
    if not matches:
        for m in missing:
            field = str(m.get("field") or "").lower()
            if any(kw in field for kw in keywords):
                matches.append(
                    f"To Be Confirmed — {m.get('field')}: {m.get('reason')}"
                )
    return matches or ["To Be Confirmed"]


def _build_brief_context(
    record: dict[str, Any], client_name: str | None = None
) -> dict[str, Any]:
    analysis = record.get("analysis") or {}
    edited_brief = record.get("editedBrief") or analysis.get("project_brief") or {}
    confirmed = analysis.get("confirmed_requirements") or []
    unclear = analysis.get("unclear_requirements") or []
    missing = analysis.get("missing_requirements") or []
    contradictions = analysis.get("contradictions") or []
    deliverables = record.get("deliverables") or analysis.get("deliverables") or []
    questions = analysis.get("clarification_questions") or []
    question_states = record.get("questionStates") or {}
    conflict_states = record.get("conflictStates") or {}

    project_title = _safe_str(analysis.get("project_title"), "Untitled Project Brief")
    generated_date = datetime.now(UTC).strftime("%B %d, %Y")
    clean_client = _safe_str(client_name, "")

    overview = _safe_str(
        edited_brief.get("project_overview") or analysis.get("project_overview")
    )
    exec_summary = (
        f"This Project Brief summarizes {len(confirmed)} confirmed requirement(s), "
        f"{len(unclear)} unclear item(s), {len(missing)} missing contextual detail(s), "
        f"and {len(contradictions)} detected requirement conflict(s) for {project_title}. "
        "Items marked 'To Be Confirmed' require client clarification before final scope commitment."
    )

    functional_reqs = edited_brief.get("confirmed_functional_requirements") or [
        c.get("requirement")
        for c in confirmed
        if c.get("category") in ("functional", "goal", "target_user")
    ]
    non_functional_reqs = edited_brief.get("confirmed_non_functional_requirements") or [
        c.get("requirement")
        for c in confirmed
        if c.get("category") in ("non_functional", "technical", "constraint")
    ]

    technical_constraints = _extract_domain_items(
        confirmed,
        missing,
        ("stack", "database", "postgresql", "mysql", "sqlite", "render", "hosting", "security", "https", "csrf", "constraint", "platform"),
        categories=("technical", "constraint"),
    )
    timeline_items = _extract_domain_items(
        confirmed,
        missing,
        ("timeline", "deadline", "week", "month", "day", "launch", "schedule", "milestone"),
    )
    budget_items = _extract_domain_items(
        confirmed,
        missing,
        ("budget", "cost", "price", "pricing", "fee", "₹", "$"),
    )

    merged_conflicts = []
    for idx, c in enumerate(contradictions):
        key = f"conflict-{idx}"
        state = conflict_states.get(key) or {}
        status_raw = state.get("status") or c.get("status") or "unresolved"
        refs = c.get("conflicting_requirements") or []
        stmt_a = refs[0].get("requirement") if len(refs) > 0 else "Statement A"
        stmt_b = refs[1].get("requirement") if len(refs) > 1 else "Statement B"
        merged_conflicts.append(
            {
                "title": _safe_str(c.get("title"), f"{stmt_a} vs. {stmt_b}"),
                "category": _safe_str(c.get("category"), "other").title(),
                "statement_a": stmt_a,
                "statement_b": stmt_b,
                "evidence": "; ".join(c.get("evidence") or []) or "To Be Confirmed",
                "explanation": _safe_str(c.get("explanation")),
                "severity": _safe_str(c.get("severity"), "high").title(),
                "status": STATUS_LABELS.get(status_raw, "Unresolved"),
                "clarification_question": _safe_str(c.get("clarification_question")),
            }
        )

    assumptions = edited_brief.get("assumptions_requiring_confirmation") or [
        f"{q.get('question')} (Related: {q.get('related_requirement')})"
        for q in questions
    ]

    return {
        "project_title": project_title,
        "client_name": clean_client,
        "generated_date": generated_date,
        "analysis_type": _safe_str(record.get("analysisType"), "standard").title(),
        "exec_summary": exec_summary,
        "overview": overview,
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "functional_reqs": functional_reqs or ["To Be Confirmed"],
        "non_functional_reqs": non_functional_reqs or ["To Be Confirmed"],
        "deliverables": deliverables,
        "technical_constraints": technical_constraints,
        "timeline_items": timeline_items,
        "budget_items": budget_items,
        "conflicts": merged_conflicts,
        "questions": questions,
        "question_states": question_states,
        "assumptions": assumptions or ["To Be Confirmed"],
    }


class _BriefPDFDocTemplate(BaseDocTemplate):
    """ReportLab document template with clickable TOC entries and running headers/footers."""

    def __init__(self, filename_or_buf, project_title: str, **kwargs):
        self.project_title = project_title
        super().__init__(filename_or_buf, **kwargs)
        frame = Frame(
            self.leftMargin,
            self.bottomMargin,
            self.width,
            self.height,
            id="normal",
        )
        self.addPageTemplates(
            [
                PageTemplate(id="cover", frames=[frame], onPage=self._draw_cover_bg),
                PageTemplate(id="body", frames=[frame], onPage=self._draw_header_footer),
            ]
        )

    def _draw_cover_bg(self, canvas_obj, _doc):
        canvas_obj.saveState()
        width, height = LETTER
        canvas_obj.setFillColor(BRAND_PURPLE)
        canvas_obj.rect(0, height - 1.35 * inch, width, 1.35 * inch, fill=1, stroke=0)
        canvas_obj.setFillColor(colors.white)
        canvas_obj.setFont("Helvetica-Bold", 11)
        canvas_obj.drawString(0.75 * inch, height - 0.8 * inch, "BRIEFREADY  |  CLIENT PROJECT BRIEF")
        canvas_obj.setFillColor(SLATE_MUTED)
        canvas_obj.setFont("Helvetica", 9)
        canvas_obj.drawString(
            0.75 * inch,
            0.55 * inch,
            "Generated by BriefReady — Evidence-Backed Requirement Analysis Platform",
        )
        canvas_obj.restoreState()

    def _draw_header_footer(self, canvas_obj, doc):
        canvas_obj.saveState()
        width, height = LETTER
        canvas_obj.setStrokeColor(BORDER_GRAY)
        canvas_obj.setLineWidth(0.5)
        canvas_obj.line(0.75 * inch, height - 0.62 * inch, width - 0.75 * inch, height - 0.62 * inch)
        canvas_obj.setFont("Helvetica-Bold", 8.5)
        canvas_obj.setFillColor(BRAND_PURPLE)
        canvas_obj.drawString(0.75 * inch, height - 0.5 * inch, "BriefReady Project Brief")
        canvas_obj.setFont("Helvetica", 8.5)
        canvas_obj.setFillColor(SLATE_MUTED)
        canvas_obj.drawRightString(width - 0.75 * inch, height - 0.5 * inch, self.project_title[:55])

        canvas_obj.line(0.75 * inch, 0.65 * inch, width - 0.75 * inch, 0.65 * inch)
        canvas_obj.drawString(0.75 * inch, 0.45 * inch, "Unresolved items marked 'To Be Confirmed' require client sign-off.")
        canvas_obj.drawRightString(width - 0.75 * inch, 0.45 * inch, f"Page {doc.page}")
        canvas_obj.restoreState()

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name == "SectionHeading":
            text = flowable.getPlainText()
            key = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
            self.canv.bookmarkPage(key)
            self.notify("TOCEntry", (0, text, self.page, key))


def generate_brief_pdf(record: dict[str, Any], client_name: str | None = None) -> tuple[bytes, str]:
    """Generate a polished multi-section PDF project brief with cover page and clickable TOC."""
    ctx = _build_brief_context(record, client_name=client_name)
    buf = io.BytesIO()
    doc = _BriefPDFDocTemplate(
        buf,
        project_title=ctx["project_title"],
        pagesize=LETTER,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.85 * inch,
        bottomMargin=0.85 * inch,
        title=f"{ctx['project_title']} - Project Brief",
        author="BriefReady",
    )

    styles = getSampleStyleSheet()
    cover_title = ParagraphStyle(
        "CoverTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=30,
        textColor=SLATE_DARK,
        spaceAfter=14,
    )
    cover_meta = ParagraphStyle(
        "CoverMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=11,
        leading=17,
        textColor=SLATE_MUTED,
        spaceAfter=6,
    )
    section_heading = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=18,
        textColor=BRAND_PURPLE,
        spaceBefore=14,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BriefBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=14,
        textColor=SLATE_DARK,
        spaceAfter=5,
    )
    cell_style = ParagraphStyle(
        "BriefCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=SLATE_DARK,
    )
    cell_hdr = ParagraphStyle(
        "BriefCellHdr",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=12,
        textColor=colors.white,
    )

    def _p(text: Any, style=body_style) -> Paragraph:
        return Paragraph(xml_escape(str(text)), style)

    def _table(headers: list[str], rows: list[list[str]], col_widths: list[float]) -> Table:
        data = [[_p(h, cell_hdr) for h in headers]]
        for r in rows:
            data.append([_p(c, cell_style) for c in r])
        tbl = Table(data, colWidths=col_widths, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), BRAND_PURPLE),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BRAND_PURPLE_LIGHT]),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER_GRAY),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        return tbl

    story: list[Any] = []
    # 1. Cover Page
    story.append(Spacer(1, 1.5 * inch))
    story.append(_p(ctx["project_title"], cover_title))
    if ctx["client_name"]:
        story.append(_p(f"Prepared for: {ctx['client_name']}", cover_meta))
    story.append(_p(f"Generated on: {ctx['generated_date']}", cover_meta))
    story.append(_p(f"Analysis Mode: {ctx['analysis_type']} Mode", cover_meta))
    story.append(_p("Prepared by: BriefReady AI Requirement Analysis Platform", cover_meta))
    story.append(Spacer(1, 0.35 * inch))
    story.append(
        _p(
            "Note: This document distinguishes explicitly confirmed client requirements from "
            "unclear, conflicting, or missing details marked 'To Be Confirmed'.",
            body_style,
        )
    )

    from reportlab.platypus import NextPageTemplate

    story.append(NextPageTemplate("body"))
    story.append(PageBreak())

    # Table of Contents
    story.append(Paragraph("Table of Contents", section_heading))
    toc = TableOfContents()
    toc.levelStyles = [
        ParagraphStyle(
            name="TOCHeading0",
            fontName="Helvetica",
            fontSize=9.5,
            leftIndent=10,
            firstLineIndent=-10,
            spaceBefore=3,
            leading=13,
            textColor=SLATE_DARK,
        )
    ]
    story.append(toc)
    story.append(PageBreak())

    # 2. Executive Summary & 3. Project Overview
    story.append(Paragraph("1. Executive Summary", section_heading))
    story.append(_p(ctx["exec_summary"]))

    story.append(Paragraph("2. Project Overview", section_heading))
    story.append(_p(ctx["overview"]))

    # 4. Confirmed Requirements
    story.append(Paragraph("3. Confirmed Requirements", section_heading))
    if ctx["confirmed"]:
        story.append(
            _table(
                ["Requirement", "Category", "Client Evidence"],
                [
                    [
                        _safe_str(c.get("requirement")),
                        _safe_str(c.get("category"), "functional").replace("_", " ").title(),
                        _safe_str(c.get("evidence")),
                    ]
                    for c in ctx["confirmed"]
                ],
                [2.5 * inch, 1.1 * inch, 3.4 * inch],
            )
        )
    else:
        story.append(_p("To Be Confirmed — no confirmed requirements were extracted."))

    # 5. Unclear Requirements
    story.append(Paragraph("4. Unclear Requirements", section_heading))
    if ctx["unclear"]:
        story.append(
            _table(
                ["Requirement", "Ambiguity", "Clarification Needed"],
                [
                    [
                        _safe_str(u.get("requirement")),
                        _safe_str(u.get("ambiguity")),
                        _safe_str(u.get("clarification_needed")),
                    ]
                    for u in ctx["unclear"]
                ],
                [1.8 * inch, 2.6 * inch, 2.6 * inch],
            )
        )
    else:
        story.append(_p("None flagged."))

    # 6. Missing Information
    story.append(Paragraph("5. Missing Information", section_heading))
    if ctx["missing"]:
        story.append(
            _table(
                ["Missing Area", "Importance", "Why It Is Needed"],
                [
                    [
                        f"{_safe_str(m.get('field'))} (To Be Confirmed)",
                        _safe_str(m.get("importance"), "medium").title(),
                        _safe_str(m.get("reason")),
                    ]
                    for m in ctx["missing"]
                ],
                [2.0 * inch, 1.0 * inch, 4.0 * inch],
            )
        )
    else:
        story.append(_p("No critical missing fields detected."))

    # 7 & 8. Functional & Non-Functional Requirements
    story.append(Paragraph("6. Functional Requirements", section_heading))
    for item in ctx["functional_reqs"]:
        story.append(_p(f"• {item}"))

    story.append(Paragraph("7. Non-Functional Requirements", section_heading))
    for item in ctx["non_functional_reqs"]:
        story.append(_p(f"• {item}"))

    # 9. Expected Deliverables
    story.append(Paragraph("8. Expected Deliverables", section_heading))
    if ctx["deliverables"]:
        story.append(
            _table(
                ["Deliverable", "Source Requirement", "Status"],
                [
                    [
                        _safe_str(d.get("item")),
                        _safe_str(d.get("source_requirement")),
                        _safe_str(d.get("status"), "pending").title(),
                    ]
                    for d in ctx["deliverables"]
                ],
                [2.8 * inch, 3.2 * inch, 1.0 * inch],
            )
        )
    else:
        story.append(_p("To Be Confirmed"))

    # 10, 11, 12. Technical Constraints, Timeline, Budget
    story.append(Paragraph("9. Technical Constraints", section_heading))
    for item in ctx["technical_constraints"]:
        story.append(_p(f"• {item}"))

    story.append(Paragraph("10. Timeline and Milestones", section_heading))
    for item in ctx["timeline_items"]:
        story.append(_p(f"• {item}"))

    story.append(Paragraph("11. Budget Information", section_heading))
    for item in ctx["budget_items"]:
        story.append(_p(f"• {item}"))

    # 13. Detected Requirement Conflicts
    story.append(Paragraph("12. Detected Requirement Conflicts", section_heading))
    if ctx["conflicts"]:
        story.append(
            _table(
                ["Conflict & Category", "Conflicting Statements", "Severity & Status", "Explanation"],
                [
                    [
                        f"{c['title']} ({c['category']})",
                        f"A: {c['statement_a']}\nB: {c['statement_b']}\nEvidence: {c['evidence']}",
                        f"{c['severity']} / {c['status']}",
                        c["explanation"],
                    ]
                    for c in ctx["conflicts"]
                ],
                [1.6 * inch, 2.4 * inch, 1.1 * inch, 1.9 * inch],
            )
        )
    else:
        story.append(_p("No requirement conflicts detected."))

    # 14. Outstanding Clarification Questions
    story.append(Paragraph("13. Outstanding Clarification Questions", section_heading))
    if ctx["questions"]:
        q_rows = []
        for idx, q in enumerate(ctx["questions"]):
            q_state = ctx["question_states"].get(f"q-{idx}") or {}
            status_str = "Answered" if q_state.get("answered") else "Open"
            if q_state.get("answer"):
                status_str += f": {q_state['answer']}"
            q_rows.append(
                [
                    _safe_str(q.get("priority"), "medium").title(),
                    _safe_str(q.get("question")),
                    _safe_str(q.get("related_requirement")),
                    status_str,
                ]
            )
        story.append(
            _table(
                ["Priority", "Question", "Related Requirement", "Status"],
                q_rows,
                [0.8 * inch, 2.7 * inch, 1.8 * inch, 1.7 * inch],
            )
        )
    else:
        story.append(_p("No outstanding clarification questions."))

    # 15. Assumptions & Items Requiring Client Confirmation
    story.append(
        Paragraph("14. Assumptions and Items Requiring Client Confirmation", section_heading)
    )
    for item in ctx["assumptions"]:
        story.append(_p(f"• {item}"))

    doc.multiBuild(story)
    filename = f"{_slugify_filename(ctx['project_title'])}-project-brief.pdf"
    return buf.getvalue(), filename


def _add_page_number_to_run(run):
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(ns.qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(ns.qn("xml:space"), "preserve")
    instr_text.text = "PAGE"
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(ns.qn("w:fldCharType"), "separate")
    fld_char3 = OxmlElement("w:fldChar")
    fld_char3.set(ns.qn("w:fldCharType"), "end")
    run._r.append(fld_char1)
    run._r.append(instr_text)
    run._r.append(fld_char2)
    run._r.append(fld_char3)


def generate_brief_docx(record: dict[str, Any], client_name: str | None = None) -> tuple[bytes, str]:
    """Generate a polished multi-section DOCX project brief with cover page, tables, and headers/footers."""
    ctx = _build_brief_context(record, client_name=client_name)
    doc = Document()

    for section in doc.sections:
        section.top_margin = Inches(0.85)
        section.bottom_margin = Inches(0.85)
        section.left_margin = Inches(0.85)
        section.right_margin = Inches(0.85)
        section.different_first_page_header_footer = True

        header = section.header.paragraphs[0]
        header.text = f"BriefReady Project Brief  |  {ctx['project_title']}"
        header.runs[0].font.size = Pt(8.5)
        header.runs[0].font.color.rgb = RGBColor(0x5B, 0x21, 0xB6)

        footer = section.footer.paragraphs[0]
        footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r1 = footer.add_run("Unresolved items marked 'To Be Confirmed'   |   Page ")
        r1.font.size = Pt(8.5)
        r1.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
        r_page = footer.add_run()
        r_page.font.size = Pt(8.5)
        _add_page_number_to_run(r_page)

    # Cover Page
    brand_p = doc.add_paragraph()
    brand_run = brand_p.add_run("BRIEFREADY  |  CLIENT PROJECT BRIEF")
    brand_run.bold = True
    brand_run.font.size = Pt(11)
    brand_run.font.color.rgb = RGBColor(0x5B, 0x21, 0xB6)

    title_p = doc.add_paragraph()
    title_p.paragraph_format.space_before = Pt(48)
    title_run = title_p.add_run(ctx["project_title"])
    title_run.bold = True
    title_run.font.size = Pt(24)
    title_run.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    if ctx["client_name"]:
        p = doc.add_paragraph(f"Prepared for: {ctx['client_name']}")
        p.runs[0].font.size = Pt(11)
    p_date = doc.add_paragraph(f"Generated on: {ctx['generated_date']}")
    p_date.runs[0].font.size = Pt(11)
    p_mode = doc.add_paragraph(f"Analysis Mode: {ctx['analysis_type']} Mode")
    p_mode.runs[0].font.size = Pt(11)
    doc.add_page_break()

    def _add_heading(text: str):
        h = doc.add_heading(text, level=1)
        for run in h.runs:
            run.font.color.rgb = RGBColor(0x5B, 0x21, 0xB6)
            run.font.size = Pt(14)

    def _add_table(headers: list[str], rows: list[list[str]]):
        tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
        tbl.style = "Table Grid"
        for col_idx, h in enumerate(headers):
            cell = tbl.rows[0].cells[col_idx]
            cell.text = h
            for r in cell.paragraphs[0].runs:
                r.bold = True
                r.font.size = Pt(9)
        for row_idx, row_vals in enumerate(rows, start=1):
            for col_idx, val in enumerate(row_vals):
                cell = tbl.rows[row_idx].cells[col_idx]
                cell.text = str(val)
                for r in cell.paragraphs[0].runs:
                    r.font.size = Pt(9)

    _add_heading("1. Executive Summary")
    doc.add_paragraph(ctx["exec_summary"])

    _add_heading("2. Project Overview")
    doc.add_paragraph(ctx["overview"])

    _add_heading("3. Confirmed Requirements")
    if ctx["confirmed"]:
        _add_table(
            ["Requirement", "Category", "Client Evidence"],
            [
                [
                    _safe_str(c.get("requirement")),
                    _safe_str(c.get("category"), "functional").replace("_", " ").title(),
                    _safe_str(c.get("evidence")),
                ]
                for c in ctx["confirmed"]
            ],
        )
    else:
        doc.add_paragraph("To Be Confirmed")

    _add_heading("4. Unclear Requirements")
    if ctx["unclear"]:
        _add_table(
            ["Requirement", "Ambiguity", "Clarification Needed"],
            [
                [
                    _safe_str(u.get("requirement")),
                    _safe_str(u.get("ambiguity")),
                    _safe_str(u.get("clarification_needed")),
                ]
                for u in ctx["unclear"]
            ],
        )
    else:
        doc.add_paragraph("None flagged.")

    _add_heading("5. Missing Information")
    if ctx["missing"]:
        _add_table(
            ["Missing Area", "Importance", "Why It Is Needed"],
            [
                [
                    f"{_safe_str(m.get('field'))} (To Be Confirmed)",
                    _safe_str(m.get("importance"), "medium").title(),
                    _safe_str(m.get("reason")),
                ]
                for m in ctx["missing"]
            ],
        )
    else:
        doc.add_paragraph("No critical missing fields detected.")

    _add_heading("6. Functional Requirements")
    for item in ctx["functional_reqs"]:
        doc.add_paragraph(str(item), style="List Bullet")

    _add_heading("7. Non-Functional Requirements")
    for item in ctx["non_functional_reqs"]:
        doc.add_paragraph(str(item), style="List Bullet")

    _add_heading("8. Expected Deliverables")
    if ctx["deliverables"]:
        _add_table(
            ["Deliverable", "Source Requirement", "Status"],
            [
                [
                    _safe_str(d.get("item")),
                    _safe_str(d.get("source_requirement")),
                    _safe_str(d.get("status"), "pending").title(),
                ]
                for d in ctx["deliverables"]
            ],
        )
    else:
        doc.add_paragraph("To Be Confirmed")

    _add_heading("9. Technical Constraints")
    for item in ctx["technical_constraints"]:
        doc.add_paragraph(str(item), style="List Bullet")

    _add_heading("10. Timeline and Milestones")
    for item in ctx["timeline_items"]:
        doc.add_paragraph(str(item), style="List Bullet")

    _add_heading("11. Budget Information")
    for item in ctx["budget_items"]:
        doc.add_paragraph(str(item), style="List Bullet")

    _add_heading("12. Detected Requirement Conflicts")
    if ctx["conflicts"]:
        _add_table(
            ["Conflict & Category", "Conflicting Statements", "Severity & Status", "Explanation"],
            [
                [
                    f"{c['title']} ({c['category']})",
                    f"A: {c['statement_a']}\nB: {c['statement_b']}\nEvidence: {c['evidence']}",
                    f"{c['severity']} / {c['status']}",
                    c["explanation"],
                ]
                for c in ctx["conflicts"]
            ],
        )
    else:
        doc.add_paragraph("No requirement conflicts detected.")

    _add_heading("13. Outstanding Clarification Questions")
    if ctx["questions"]:
        q_rows = []
        for idx, q in enumerate(ctx["questions"]):
            q_state = ctx["question_states"].get(f"q-{idx}") or {}
            status_str = "Answered" if q_state.get("answered") else "Open"
            if q_state.get("answer"):
                status_str += f": {q_state['answer']}"
            q_rows.append(
                [
                    _safe_str(q.get("priority"), "medium").title(),
                    _safe_str(q.get("question")),
                    _safe_str(q.get("related_requirement")),
                    status_str,
                ]
            )
        _add_table(["Priority", "Question", "Related Requirement", "Status"], q_rows)
    else:
        doc.add_paragraph("No outstanding clarification questions.")

    _add_heading("14. Assumptions and Items Requiring Client Confirmation")
    for item in ctx["assumptions"]:
        doc.add_paragraph(str(item), style="List Bullet")

    buf = io.BytesIO()
    doc.save(buf)
    filename = f"{_slugify_filename(ctx['project_title'])}-project-brief.docx"
    return buf.getvalue(), filename
