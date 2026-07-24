"""
Export utilities — JSON helpers, PDF (ReportLab), Excel (openpyxl), and CSV generation.
All exports read report data from the SQLite-backed Report model payload.
"""

import csv
import io
import re
from urllib.parse import urlparse

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side, NamedStyle
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

_BRAND_COLOR = colors.HexColor("#6366F1")
_MUTED = colors.HexColor("#64748B")
_TEXT = colors.HexColor("#1E293B")

_HEADER_FILL = PatternFill("solid", fgColor="6366F1")
_HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
_TITLE_FONT = Font(bold=True, size=14)

_BRAND_HEX = "6366F1"
_SECTION_FILL = PatternFill("solid", fgColor="EEF2FF")
_THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)
_PASS_FILL = PatternFill("solid", fgColor="DCFCE7")
_WARN_FILL = PatternFill("solid", fgColor="FEF9C3")
_FAIL_FILL = PatternFill("solid", fgColor="FEE2E2")
_PASS_FONT = Font(color="166534")
_WARN_FONT = Font(color="854D0E")
_FAIL_FONT = Font(color="991B1B")
_WRAP = Alignment(wrap_text=True, vertical="top")
_CENTER = Alignment(horizontal="center", vertical="center")


def safe_filename(url):
    """Build a filesystem-safe slug from a URL."""
    try:
        host = urlparse(url).netloc or "report"
    except Exception:
        host = "report"
    slug = re.sub(r"[^\w\-]", "-", host).strip("-")[:40]
    return slug or "seo-report"


def _escape(text):
    """Escape text for ReportLab Paragraph markup."""
    if text is None:
        return ""
    text = str(text)
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _status_label(check):
    """Extract status string from a check dict."""
    if isinstance(check, dict):
        return check.get("status", "unknown").upper()
    return "N/A"


def _category_score(scores, key, default_max=0):
    """Return (score, max, label) for a scoring category."""
    cat = scores.get("categories", {}).get(key, {})
    return (
        cat.get("score", 0),
        cat.get("max", default_max),
        cat.get("label", key.replace("_", " ").title()),
    )


def _build_styles():
    """Create reusable ReportLab paragraph styles."""
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "ReportTitle",
            parent=base["Heading1"],
            fontSize=20,
            textColor=_BRAND_COLOR,
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "subtitle": ParagraphStyle(
            "ReportSubtitle",
            parent=base["Normal"],
            fontSize=10,
            textColor=_MUTED,
            alignment=TA_CENTER,
            spaceAfter=14,
        ),
        "section": ParagraphStyle(
            "SectionTitle",
            parent=base["Heading2"],
            fontSize=13,
            textColor=_TEXT,
            spaceBefore=12,
            spaceAfter=8,
        ),
        "body": ParagraphStyle(
            "BodyText",
            parent=base["Normal"],
            fontSize=10,
            textColor=_TEXT,
            leading=14,
            alignment=TA_LEFT,
        ),
        "bullet": ParagraphStyle(
            "BulletText",
            parent=base["Normal"],
            fontSize=10,
            textColor=_TEXT,
            leftIndent=14,
            bulletIndent=4,
            leading=14,
        ),
        "footer": ParagraphStyle(
            "FooterText",
            parent=base["Normal"],
            fontSize=8,
            textColor=_MUTED,
            alignment=TA_CENTER,
        ),
    }


def _footer(canvas, doc):
    """Draw page footer with branding."""
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(_MUTED)
    canvas.drawCentredString(
        A4[0] / 2,
        0.45 * inch,
        f"SEO Analyzer Pro  |  Page {doc.page}  |  Generated report — confidential",
    )
    canvas.restoreState()


def _summary_table(rows):
    """Build a two-column key/value table."""
    data = [[Paragraph(f"<b>{_escape(k)}</b>", _build_styles()["body"]),
             Paragraph(_escape(v), _build_styles()["body"])] for k, v in rows]
    table = Table(data, colWidths=[1.8 * inch, 4.5 * inch])
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#E2E8F0")),
            ]
        )
    )
    return table


def _score_table(headers, rows):
    """Build a styled score/check table."""
    styles = _build_styles()
    data = [[Paragraph(f"<b>{_escape(h)}</b>", styles["body"]) for h in headers]]
    for row in rows:
        data.append([Paragraph(_escape(str(cell)), styles["body"]) for cell in row])

    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), _BRAND_COLOR),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return table


def _section_checks(checks, mapping):
    """Return table rows for a named group of checks."""
    rows = []
    for label, key, detail_fn in mapping:
        check = checks.get(key, {})
        detail = detail_fn(check) if detail_fn else _status_label(check)
        rows.append([label, _status_label(check), detail])
    return rows


# ---------------------------------------------------------------------------
# PDF (ReportLab) — Reference Implementation (DO NOT MODIFY)
# ---------------------------------------------------------------------------


def generate_pdf(report):
    """Generate a professional PDF byte stream from report data."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title="SEO Analyzer Pro Report",
        author="SEO Analyzer Pro",
    )

    styles = _build_styles()
    scores = report.get("scores", {})
    checks = report.get("checks", {})
    ai = report.get("ai_insights", {})
    story = []

    # Header / branding
    story.append(Paragraph("SEO Analyzer Pro", styles["title"]))
    story.append(Paragraph("Professional SEO Audit Report", styles["subtitle"]))
    story.append(HRFlowable(width="100%", thickness=2, color=_BRAND_COLOR, spaceAfter=12))

    story.append(_summary_table([
        ("Website URL", report.get("url", "N/A")),
        ("Analysis Date", report.get("analyzed_at", "N/A")),
        ("Overall SEO Score", f"{scores.get('overall_score', 0)} / 100"),
        ("Grade", scores.get("grade", "N/A")),
        ("Page Title", checks.get("title", {}).get("text", "N/A")[:120]),
    ]))
    story.append(Spacer(1, 0.15 * inch))

    # Category scores
    story.append(Paragraph("Category Scores", styles["section"]))
    cat_rows = []
    for cat in scores.get("categories", {}).values():
        score = cat.get("score", 0)
        maximum = cat.get("max", 1) or 1
        pct = round(score / maximum * 100, 1)
        cat_rows.append([
            cat.get("label", "Category"),
            f"{score}/{maximum}",
            f"{pct}%",
        ])
    story.append(_score_table(["Category", "Score", "Percentage"], cat_rows))
    story.append(Spacer(1, 0.1 * inch))

    # Technical SEO
    story.append(Paragraph("Technical SEO", styles["section"]))
    wi = checks.get("website_info", {})
    tech_rows = _section_checks(checks, [
        ("Page Title", "title", lambda c: f"{c.get('length', 0)} chars / {c.get('pixel_width', 0)}px"),
        ("Meta Description", "meta", lambda c: f"{c.get('length', 0)} chars / {c.get('pixel_width', 0)}px"),
        ("Heading Structure", "headings", lambda c: f"H1={c.get('h1_count', 0)}, H2={c.get('h2_count', 0)}, H3={c.get('h3_count', 0)}"),
        ("URL Structure", "url", lambda c: f"HTTPS={'Yes' if c.get('https') else 'No'}"),
        ("Canonical Tag", "canonical", lambda c: "Present" if c.get("exists") else "Missing"),
        ("Robots.txt", "robots_txt", lambda c: "Found" if c.get("exists") else "Missing"),
        ("Sitemap", "sitemap", lambda c: "Found" if c.get("exists") else "Missing"),
        ("Structured Data", "structured_data", lambda c: ", ".join(c.get("types", [])[:3]) or "None"),
        ("Favicon", "favicon", lambda c: "Present" if c.get("exists") else "Missing"),
        ("HTTP Status", "website_info", lambda c: f"{c.get('http_status', 'N/A')}"),
        ("Compression", "website_info", lambda c: c.get('compression', 'None')),
        ("Server", "website_info", lambda c: c.get('server', 'Unknown')),
    ])
    story.append(_score_table(["Check", "Status", "Details"], tech_rows))

    # Performance
    story.append(Paragraph("Performance", styles["section"]))
    perf = checks.get("performance", {})
    broken = checks.get("broken_resources", {})
    perf_rows = [
        ["Response Time", _status_label(perf), f"{perf.get('response_time', 0)}s"],
        ["Speed Score", _status_label(perf), f"{perf.get('speed_score', 0)}/100"],
        ["Broken Resources", _status_label(broken), f"{broken.get('count', 0)} broken of {broken.get('checked', 0)} checked"],
        ["Mobile Viewport", _status_label(checks.get("mobile", {})), "Configured" if checks.get("mobile", {}).get("viewport") else "Missing"],
    ]
    story.append(_score_table(["Metric", "Status", "Details"], perf_rows))

    # Accessibility
    story.append(Paragraph("Accessibility", styles["section"]))
    images = checks.get("images", {})
    headings = checks.get("headings", {})
    mobile = checks.get("mobile", {})
    acc_rows = [
        ["Image ALT Tags", _status_label(images), f"Valid={images.get('valid_alt', 0)}, Missing={images.get('missing_alt', 0)}, Empty={images.get('empty_alt', 0)}"],
        ["ALT Coverage", _status_label(images), f"{images.get('alt_coverage', 0)}% - {images.get('accessibility_rating', 'N/A')}"],
        ["Heading Hierarchy", _status_label(headings), headings.get('hierarchy_message', 'OK' if headings.get('hierarchy_ok') else 'Issues found')],
        ["H1 Tag", _status_label(headings), f"Count={headings.get('h1_count', 0)}"],
        ["Viewport Meta", _status_label(mobile), "Present" if mobile.get("viewport") else "Missing"],
    ]
    story.append(_score_table(["Check", "Status", "Details"], acc_rows))

    # Security
    story.append(Paragraph("Security", styles["section"]))
    url_info = checks.get("url", {})
    ssl = checks.get("ssl", {})
    sec_rows = [
        ["HTTPS", _status_label(url_info), "Enabled" if url_info.get("https") else "Not enabled"],
        ["SSL Certificate", _status_label(ssl), ssl.get("issuer", "Valid" if ssl.get("valid") else "Invalid")[:60]],
    ]
    story.append(_score_table(["Check", "Status", "Details"], sec_rows))

    # Social SEO
    story.append(Paragraph("Social SEO", styles["section"]))
    og = checks.get("open_graph", {})
    tw = checks.get("twitter", {})
    sd = checks.get("structured_data", {})
    og_detected = ", ".join(og.get("detected", [])[:4]) or "None"
    og_missing = ", ".join(og.get("missing", [])[:4]) or "None"
    tw_detected = ", ".join(tw.get("detected", [])[:3]) or "None"
    tw_missing = ", ".join(tw.get("missing", [])[:3]) or "None"
    soc_rows = [
        ["Open Graph", _status_label(og), f"{og.get('detected_count', 0)}/{og.get('expected_count', 0)} tags"],
        ["OG Detected", "INFO", og_detected],
        ["OG Missing", "INFO", og_missing],
        ["Twitter Cards", _status_label(tw), f"{tw.get('detected_count', 0)}/{tw.get('expected_count', 0)} tags"],
        ["Twitter Detected", "INFO", tw_detected],
        ["Twitter Missing", "INFO", tw_missing],
        ["Schema Types", _status_label(sd), ", ".join(sd.get("types", [])[:5]) or "None found"],
    ]
    story.append(_score_table(["Check", "Status", "Details"], soc_rows))

    # AI insights
    if ai:
        story.append(PageBreak())
        story.append(Paragraph("AI Summary", styles["section"]))
        story.append(Paragraph(_escape(ai.get("summary", "No summary available.")), styles["body"]))
        story.append(Spacer(1, 0.1 * inch))

        for heading, items in [
            ("Strengths", ai.get("strengths", [])),
            ("Weaknesses", ai.get("weaknesses", [])),
        ]:
            if items:
                story.append(Paragraph(heading, styles["section"]))
                for item in items[:10]:
                    story.append(Paragraph(f"• {_escape(item)}", styles["bullet"]))

        recs = ai.get("recommendations", {})
        for priority in ("high", "medium", "low"):
            items = recs.get(priority, [])
            if items:
                story.append(Paragraph(f"{priority.title()} Priority Recommendations", styles["section"]))
                for item in items[:8]:
                    story.append(Paragraph(f"• {_escape(item)}", styles["bullet"]))

    # Rule-based suggestions
    suggestions = report.get("suggestions", [])
    if suggestions:
        story.append(Spacer(1, 0.1 * inch))
        story.append(Paragraph("Recommendations", styles["section"]))
        for s in suggestions[:15]:
            priority = s.get("priority", "medium").upper()
            story.append(Paragraph(f"[{priority}] {_escape(s.get('text', ''))}", styles["bullet"]))

    # Enhanced AI Recommendations with impact/difficulty
    try:
        from ai_service import generate_recommendations_enhanced
        enhanced = generate_recommendations_enhanced(report)
        if enhanced:
            story.append(Spacer(1, 0.1 * inch))
            story.append(Paragraph("Detailed Recommendations", styles["section"]))
            for rec in enhanced[:10]:
                story.append(Paragraph(
                    f"[{rec['priority']}] {_escape(rec['title'])} — Est. Gain: {rec['estimated_gain']} pts",
                    styles["bullet"]
                ))
                story.append(Paragraph(f"Reason: {_escape(rec['reason'])}", styles["bullet"]))
                story.append(Paragraph(f"Impact: {rec['impact']} | Difficulty: {rec['difficulty']}", styles["bullet"]))
                story.append(Spacer(1, 0.05 * inch))
    except Exception:
        pass

    # Keywords appendix
    keywords = checks.get("keywords", [])
    if keywords:
        story.append(PageBreak())
        story.append(Paragraph("Top Keywords", styles["section"]))
        kw_rows = [[str(i), kw.get("keyword", ""), str(kw.get("count", 0))]
                    for i, kw in enumerate(keywords[:20], 1)]
        story.append(_score_table(["#", "Keyword", "Frequency"], kw_rows))

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    buffer.seek(0)
    return buffer


# ---------------------------------------------------------------------------
# Excel (openpyxl) — Single-sheet, matches PDF section order
# ---------------------------------------------------------------------------

def _score_color(score, maximum):
    """Return (fill, font) tuple based on score percentage."""
    if maximum <= 0:
        return _WARN_FILL, _WARN_FONT
    pct = score / maximum * 100
    if pct >= 70:
        return _PASS_FILL, _PASS_FONT
    if pct >= 40:
        return _WARN_FILL, _WARN_FONT
    return _FAIL_FILL, _FAIL_FONT


def _status_color(status):
    """Return (fill, font) tuple based on status string."""
    s = str(status).upper()
    if s in ("PASS", "FOUND", "ENABLED", "PRESENT", "OK", "VALID"):
        return _PASS_FILL, _PASS_FONT
    if s in ("FAIL", "MISSING", "NOT FOUND", "ERROR", "INVALID"):
        return _FAIL_FILL, _FAIL_FONT
    return _WARN_FILL, _WARN_FONT


def generate_excel(report):
    """Generate a professional Excel workbook matching the PDF report layout."""
    wb = Workbook()
    ws = wb.active
    ws.title = "SEO Report"

    scores = report.get("scores", {})
    checks = report.get("checks", {})
    ai = report.get("ai_insights", {})
    suggestions = report.get("suggestions", [])

    title_font = Font(bold=True, size=14, color=_BRAND_HEX)
    subtitle_font = Font(size=10, color="64748B")
    section_font = Font(bold=True, size=12, color=_BRAND_HEX)
    label_font = Font(bold=True, size=10)
    normal_font = Font(size=10)

    row = 1

    # ── 1. REPORT HEADER ──
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    cell = ws.cell(row=row, column=1, value="SEO Analyzer Pro — Professional SEO Audit Report")
    cell.font = title_font
    cell.alignment = Alignment(horizontal="center")
    row += 1

    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    ws.cell(row=row, column=1,
            value=f"{report.get('url', 'N/A')}  |  {report.get('analyzed_at', 'N/A')}").font = subtitle_font
    row += 2

    # ── 2. OVERALL SEO SCORE ──
    for c in range(1, 5):
        ws.cell(row=row, column=c).fill = _SECTION_FILL
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    ws.cell(row=row, column=1, value="Overall SEO Score").font = section_font
    row += 1

    overall = scores.get("overall_score", 0)
    ws.cell(row=row, column=1, value="Score").font = label_font
    sc = ws.cell(row=row, column=2, value=f"{overall}/100")
    sc.font = Font(bold=True, size=12, color=_BRAND_HEX)
    row += 1

    # ── 3. GRADE ──
    ws.cell(row=row, column=1, value="Grade").font = label_font
    grade = scores.get("grade", "N/A")
    gc = ws.cell(row=row, column=2, value=grade)
    gc.font = Font(bold=True, size=14, color=_BRAND_HEX)
    row += 2

    # ── 4. WEBSITE INFORMATION ──
    for c in range(1, 5):
        ws.cell(row=row, column=c).fill = _SECTION_FILL
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    ws.cell(row=row, column=1, value="Website Information").font = section_font
    row += 1

    perf = checks.get("performance", {})
    url_info = checks.get("url", {})
    content = checks.get("content", {})
    mobile = checks.get("mobile", {})

    info_items = [
        ("Website URL", report.get("url", "N/A")),
        ("Page Title", checks.get("title", {}).get("text", "N/A")[:120]),
        ("Response Time", f"{perf.get('response_time', 0)}s"),
        ("Speed Score", f"{perf.get('speed_score', 0)}/100"),
        ("Word Count", str(content.get("word_count", "N/A"))),
        ("Reading Time", f"{content.get('reading_time', 'N/A')} min"),
        ("HTTPS", "Yes" if url_info.get("https") else "No"),
        ("Mobile Ready", "Yes" if mobile.get("viewport") else "No"),
    ]
    for label, value in info_items:
        ws.cell(row=row, column=1, value=label).font = label_font
        ws.cell(row=row, column=2, value=value).font = normal_font
        row += 1
    row += 1

    # ── 5. CATEGORY BREAKDOWN ──
    for c in range(1, 5):
        ws.cell(row=row, column=c).fill = _SECTION_FILL
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    ws.cell(row=row, column=1, value="Category Breakdown").font = section_font
    row += 1

    headers = ["Category", "Score", "Max", "Percentage"]
    for ci, h in enumerate(headers, 1):
        cell = ws.cell(row=row, column=ci, value=h)
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
        cell.alignment = _CENTER
        cell.border = _THIN_BORDER
    row += 1

    for cat in scores.get("categories", {}).values():
        s = cat.get("score", 0)
        m = cat.get("max", 1) or 1
        pct = round(s / m * 100, 1)
        ws.cell(row=row, column=1, value=cat.get("label", "")).font = normal_font
        ws.cell(row=row, column=2, value=s).font = normal_font
        ws.cell(row=row, column=3, value=m).font = normal_font
        pc = ws.cell(row=row, column=4, value=f"{pct}%")
        fill, fnt = _score_color(s, m)
        pc.fill = fill
        pc.font = Font(bold=True, size=10, color=fnt.color)
        for ci in range(1, 5):
            ws.cell(row=row, column=ci).border = _THIN_BORDER
            ws.cell(row=row, column=ci).alignment = Alignment(vertical="center")
        row += 1
    row += 1

    # ── 6. TECHNICAL SEO ──
    for c in range(1, 5):
        ws.cell(row=row, column=c).fill = _SECTION_FILL
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    ws.cell(row=row, column=1, value="Technical SEO").font = section_font
    row += 1

    tech_headers = ["Check", "Status", "Details", ""]
    for ci, h in enumerate(tech_headers, 1):
        if h:
            cell = ws.cell(row=row, column=ci, value=h)
            cell.fill = _HEADER_FILL
            cell.font = _HEADER_FONT
            cell.alignment = _CENTER
            cell.border = _THIN_BORDER
    row += 1

    wi = checks.get("website_info", {})
    tech_checks = [
        ("Page Title", "title", lambda c: f"{c.get('length', 0)} chars / {c.get('pixel_width', 0)}px"),
        ("Meta Description", "meta", lambda c: f"{c.get('length', 0)} chars / {c.get('pixel_width', 0)}px"),
        ("Heading Structure", "headings", lambda c: f"H1={c.get('h1_count', 0)}, H2={c.get('h2_count', 0)}, H3={c.get('h3_count', 0)}"),
        ("URL Structure", "url", lambda c: f"HTTPS={'Yes' if c.get('https') else 'No'}"),
        ("Canonical Tag", "canonical", lambda c: "Present" if c.get("exists") else "Missing"),
        ("Robots.txt", "robots_txt", lambda c: "Found" if c.get("exists") else "Missing"),
        ("Sitemap", "sitemap", lambda c: "Found" if c.get("exists") else "Missing"),
        ("Structured Data", "structured_data", lambda c: ", ".join(c.get("types", [])[:3]) or "None"),
        ("Favicon", "favicon", lambda c: "Present" if c.get("exists") else "Missing"),
        ("HTTP Status", "website_info", lambda c: f"{c.get('http_status', 'N/A')}"),
        ("Compression", "website_info", lambda c: c.get('compression', 'None')),
        ("Server", "website_info", lambda c: c.get('server', 'Unknown')),
    ]
    for label, key, detail_fn in tech_checks:
        check = checks.get(key, {})
        status = _status_label(check)
        detail = detail_fn(check)
        ws.cell(row=row, column=1, value=label).font = normal_font
        sc = ws.cell(row=row, column=2, value=status)
        fill, fnt = _status_color(status)
        sc.fill = fill
        sc.font = Font(bold=True, size=10, color=fnt.color)
        sc.alignment = _CENTER
        ws.cell(row=row, column=3, value=detail).font = normal_font
        for ci in range(1, 5):
            ws.cell(row=row, column=ci).border = _THIN_BORDER
            ws.cell(row=row, column=ci).alignment = Alignment(vertical="center",
                wrap_text=(ci == 3))
        row += 1
    row += 1

    # ── 7. CONTENT SEO ──
    for c in range(1, 5):
        ws.cell(row=row, column=c).fill = _SECTION_FILL
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    ws.cell(row=row, column=1, value="Content SEO").font = section_font
    row += 1

    content_headers = ["Check", "Status", "Details", ""]
    for ci, h in enumerate(content_headers, 1):
        if h:
            cell = ws.cell(row=row, column=ci, value=h)
            cell.fill = _HEADER_FILL
            cell.font = _HEADER_FONT
            cell.alignment = _CENTER
            cell.border = _THIN_BORDER
    row += 1

    content_checks = [
        ("Page Title", "title", lambda c: f"{c.get('text', '')[:80]}... ({c.get('length', 0)} chars, {c.get('pixel_width', 0)}px)"),
        ("Meta Description", "meta", lambda c: f"{c.get('text', '')[:80]}... ({c.get('length', 0)} chars, {c.get('pixel_width', 0)}px)"),
        ("Headings", "headings", lambda c: f"H1={c.get('h1_count', 0)}, H2={c.get('h2_count', 0)}, H3={c.get('h3_count', 0)}"),
        ("Word Count", "content", lambda c: str(c.get("word_count", 0))),
        ("Images", "images", lambda c: f"Total={c.get('total', 0)}, Valid ALT={c.get('valid_alt', 0)}, Missing={c.get('missing_alt', 0)}, Coverage={c.get('alt_coverage', 0)}%"),
        ("Links", "links", lambda c: f"Internal={c.get('internal', 0)}, External={c.get('external', 0)}, Broken={c.get('broken', 0)}, Follow={c.get('follow', 0)}, Nofollow={c.get('nofollow', 0)}"),
        ("Keywords Found", "keywords", lambda c: f"{len(c)} unique keywords"),
    ]
    for label, key, detail_fn in content_checks:
        check = checks.get(key, {})
        status = _status_label(check)
        detail = detail_fn(check)
        ws.cell(row=row, column=1, value=label).font = normal_font
        sc = ws.cell(row=row, column=2, value=status)
        fill, fnt = _status_color(status)
        sc.fill = fill
        sc.font = Font(bold=True, size=10, color=fnt.color)
        sc.alignment = _CENTER
        ws.cell(row=row, column=3, value=detail).font = normal_font
        for ci in range(1, 5):
            ws.cell(row=row, column=ci).border = _THIN_BORDER
            ws.cell(row=row, column=ci).alignment = Alignment(vertical="center",
                wrap_text=(ci == 3))
        row += 1
    row += 1

    # ── 8. PERFORMANCE ──
    for c in range(1, 5):
        ws.cell(row=row, column=c).fill = _SECTION_FILL
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    ws.cell(row=row, column=1, value="Performance").font = section_font
    row += 1

    perf_headers = ["Metric", "Status", "Details", ""]
    for ci, h in enumerate(perf_headers, 1):
        if h:
            cell = ws.cell(row=row, column=ci, value=h)
            cell.fill = _HEADER_FILL
            cell.font = _HEADER_FONT
            cell.alignment = _CENTER
            cell.border = _THIN_BORDER
    row += 1

    broken = checks.get("broken_resources", {})
    perf_rows = [
        ("Response Time", _status_label(perf), f"{perf.get('response_time', 0)}s"),
        ("Speed Score", _status_label(perf), f"{perf.get('speed_score', 0)}/100"),
        ("Broken Resources", _status_label(broken),
         f"{broken.get('count', 0)} broken of {broken.get('checked', 0)} checked"),
        ("Mobile Viewport", _status_label(mobile),
         "Configured" if mobile.get("viewport") else "Missing"),
    ]
    for label, status, detail in perf_rows:
        ws.cell(row=row, column=1, value=label).font = normal_font
        sc = ws.cell(row=row, column=2, value=status)
        fill, fnt = _status_color(status)
        sc.fill = fill
        sc.font = Font(bold=True, size=10, color=fnt.color)
        sc.alignment = _CENTER
        ws.cell(row=row, column=3, value=detail).font = normal_font
        for ci in range(1, 5):
            ws.cell(row=row, column=ci).border = _THIN_BORDER
            ws.cell(row=row, column=ci).alignment = Alignment(vertical="center")
        row += 1
    row += 1

    # ── 9. ACCESSIBILITY ──
    for c in range(1, 5):
        ws.cell(row=row, column=c).fill = _SECTION_FILL
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    ws.cell(row=row, column=1, value="Accessibility").font = section_font
    row += 1

    acc_headers = ["Check", "Status", "Details", ""]
    for ci, h in enumerate(acc_headers, 1):
        if h:
            cell = ws.cell(row=row, column=ci, value=h)
            cell.fill = _HEADER_FILL
            cell.font = _HEADER_FONT
            cell.alignment = _CENTER
            cell.border = _THIN_BORDER
    row += 1

    images = checks.get("images", {})
    headings = checks.get("headings", {})
    acc_rows = [
        ("Image ALT Tags", _status_label(images),
         f"Valid={images.get('valid_alt', 0)}, Missing={images.get('missing_alt', 0)}, Empty={images.get('empty_alt', 0)}"),
        ("ALT Coverage", _status_label(images),
         f"{images.get('alt_coverage', 0)}% - {images.get('accessibility_rating', 'N/A')}"),
        ("Heading Hierarchy", _status_label(headings),
         headings.get('hierarchy_message', 'OK' if headings.get('hierarchy_ok') else 'Issues found')),
        ("H1 Tag", _status_label(headings), f"Count={headings.get('h1_count', 0)}"),
        ("Viewport Meta", _status_label(mobile),
         "Present" if mobile.get("viewport") else "Missing"),
    ]
    for label, status, detail in acc_rows:
        ws.cell(row=row, column=1, value=label).font = normal_font
        sc = ws.cell(row=row, column=2, value=status)
        fill, fnt = _status_color(status)
        sc.fill = fill
        sc.font = Font(bold=True, size=10, color=fnt.color)
        sc.alignment = _CENTER
        ws.cell(row=row, column=3, value=detail).font = normal_font
        for ci in range(1, 5):
            ws.cell(row=row, column=ci).border = _THIN_BORDER
            ws.cell(row=row, column=ci).alignment = Alignment(vertical="center")
        row += 1
    row += 1

    # ── 10. SECURITY ──
    for c in range(1, 5):
        ws.cell(row=row, column=c).fill = _SECTION_FILL
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    ws.cell(row=row, column=1, value="Security").font = section_font
    row += 1

    sec_headers = ["Check", "Status", "Details", ""]
    for ci, h in enumerate(sec_headers, 1):
        if h:
            cell = ws.cell(row=row, column=ci, value=h)
            cell.fill = _HEADER_FILL
            cell.font = _HEADER_FONT
            cell.alignment = _CENTER
            cell.border = _THIN_BORDER
    row += 1

    ssl = checks.get("ssl", {})
    sec_rows = [
        ("HTTPS", _status_label(url_info),
         "Enabled" if url_info.get("https") else "Not enabled"),
        ("SSL Certificate", _status_label(ssl),
         ssl.get("issuer", "Valid" if ssl.get("valid") else "Invalid")[:60]),
    ]
    for label, status, detail in sec_rows:
        ws.cell(row=row, column=1, value=label).font = normal_font
        sc = ws.cell(row=row, column=2, value=status)
        fill, fnt = _status_color(status)
        sc.fill = fill
        sc.font = Font(bold=True, size=10, color=fnt.color)
        sc.alignment = _CENTER
        ws.cell(row=row, column=3, value=detail).font = normal_font
        for ci in range(1, 5):
            ws.cell(row=row, column=ci).border = _THIN_BORDER
            ws.cell(row=row, column=ci).alignment = Alignment(vertical="center")
        row += 1
    row += 1

    # ── 11. SOCIAL SEO ──
    for c in range(1, 5):
        ws.cell(row=row, column=c).fill = _SECTION_FILL
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
    ws.cell(row=row, column=1, value="Social SEO").font = section_font
    row += 1

    soc_headers = ["Check", "Status", "Details", ""]
    for ci, h in enumerate(soc_headers, 1):
        if h:
            cell = ws.cell(row=row, column=ci, value=h)
            cell.fill = _HEADER_FILL
            cell.font = _HEADER_FONT
            cell.alignment = _CENTER
            cell.border = _THIN_BORDER
    row += 1

    og = checks.get("open_graph", {})
    tw = checks.get("twitter", {})
    sd = checks.get("structured_data", {})
    og_detected = ", ".join(og.get("detected", [])[:4]) or "None"
    og_missing = ", ".join(og.get("missing", [])[:4]) or "None"
    tw_detected = ", ".join(tw.get("detected", [])[:3]) or "None"
    tw_missing = ", ".join(tw.get("missing", [])[:3]) or "None"
    soc_rows = [
        ("Open Graph", _status_label(og), f"{og.get('detected_count', 0)}/{og.get('expected_count', 0)} tags"),
        ("OG Detected", "INFO", og_detected),
        ("OG Missing", "INFO", og_missing),
        ("Twitter Cards", _status_label(tw), f"{tw.get('detected_count', 0)}/{tw.get('expected_count', 0)} tags"),
        ("Twitter Detected", "INFO", tw_detected),
        ("Twitter Missing", "INFO", tw_missing),
        ("Schema Types", _status_label(sd), ", ".join(sd.get("types", [])[:5]) or "None found"),
    ]
    for label, status, detail in soc_rows:
        ws.cell(row=row, column=1, value=label).font = normal_font
        sc = ws.cell(row=row, column=2, value=status)
        fill, fnt = _status_color(status)
        sc.fill = fill
        sc.font = Font(bold=True, size=10, color=fnt.color)
        sc.alignment = _CENTER
        ws.cell(row=row, column=3, value=detail).font = normal_font
        for ci in range(1, 5):
            ws.cell(row=row, column=ci).border = _THIN_BORDER
            ws.cell(row=row, column=ci).alignment = Alignment(vertical="center")
        row += 1
    row += 1

    # ── 12. AI SUMMARY ──
    if ai:
        for c in range(1, 5):
            ws.cell(row=row, column=c).fill = _SECTION_FILL
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
        ws.cell(row=row, column=1, value="AI Summary").font = section_font
        row += 1

        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
        summary_cell = ws.cell(row=row, column=1, value=ai.get("summary", "No summary available."))
        summary_cell.font = normal_font
        summary_cell.alignment = _WRAP
        row += 2

        for heading, items in [
            ("Strengths", ai.get("strengths", [])),
            ("Weaknesses", ai.get("weaknesses", [])),
        ]:
            if items:
                ws.cell(row=row, column=1, value=heading).font = Font(
                    bold=True, size=11,
                    color="166534" if heading == "Strengths" else "991B1B")
                row += 1
                for item in items[:10]:
                    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
                    ws.cell(row=row, column=1, value=f"  • {item}").font = normal_font
                    ws.cell(row=row, column=1).alignment = _WRAP
                    row += 1
                row += 1

        recs = ai.get("recommendations", {})
        for priority in ("high", "medium", "low"):
            items = recs.get(priority, [])
            if items:
                ws.cell(row=row, column=1,
                        value=f"{priority.title()} Priority Recommendations").font = Font(
                    bold=True, size=11,
                    color="991B1B" if priority == "high" else
                    "854D0E" if priority == "medium" else "1E40AF")
                row += 1
                for item in items[:8]:
                    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
                    ws.cell(row=row, column=1, value=f"  • {item}").font = normal_font
                    ws.cell(row=row, column=1).alignment = _WRAP
                    row += 1
                row += 1

    # ── 13. RECOMMENDATIONS ──
    if suggestions:
        for c in range(1, 5):
            ws.cell(row=row, column=c).fill = _SECTION_FILL
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
        ws.cell(row=row, column=1, value="Recommendations").font = section_font
        row += 1

        rec_headers = ["Priority", "Recommendation", "", ""]
        for ci, h in enumerate(rec_headers, 1):
            if h:
                cell = ws.cell(row=row, column=ci, value=h)
                cell.fill = _HEADER_FILL
                cell.font = _HEADER_FONT
                cell.alignment = _CENTER
                cell.border = _THIN_BORDER
        row += 1

        for s in suggestions[:15]:
            priority = s.get("priority", "medium").upper()
            ws.cell(row=row, column=1, value=priority).font = Font(bold=True, size=10)
            ws.cell(row=row, column=1).alignment = _CENTER
            ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=4)
            ws.cell(row=row, column=2, value=s.get("text", "")).font = normal_font
            ws.cell(row=row, column=2).alignment = _WRAP
            for ci in range(1, 5):
                ws.cell(row=row, column=ci).border = _THIN_BORDER
            row += 1
        row += 1

    # ── ENHANCED AI RECOMMENDATIONS ──
    try:
        from ai_service import generate_recommendations_enhanced
        enhanced = generate_recommendations_enhanced(report)
        if enhanced:
            for c in range(1, 5):
                ws.cell(row=row, column=c).fill = _SECTION_FILL
                ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
            ws.cell(row=row, column=1, value="Detailed AI Recommendations").font = section_font
            row += 1
            er_headers = ["Priority", "Action", "Impact", "Est. Gain"]
            for ci, h in enumerate(er_headers, 1):
                cell = ws.cell(row=row, column=ci, value=h)
                cell.fill = _HEADER_FILL
                cell.font = _HEADER_FONT
                cell.alignment = _CENTER
                cell.border = _THIN_BORDER
            row += 1
            for rec in enhanced[:10]:
                ws.cell(row=row, column=1, value=rec.get("priority", "")).font = Font(bold=True, size=10)
                ws.cell(row=row, column=1).alignment = _CENTER
                ws.cell(row=row, column=2, value=f"{rec.get('title', '')} — {rec.get('reason', '')[:80]}").font = normal_font
                ws.cell(row=row, column=2).alignment = _WRAP
                ws.cell(row=row, column=3, value=rec.get("impact", "")).font = normal_font
                ws.cell(row=row, column=3).alignment = _CENTER
                ws.cell(row=row, column=4, value=rec.get("estimated_gain", "")).font = Font(bold=True, size=10, color="166534")
                ws.cell(row=row, column=4).alignment = _CENTER
                for ci in range(1, 5):
                    ws.cell(row=row, column=ci).border = _THIN_BORDER
                row += 1
            row += 1
    except Exception:
        pass

    # ── 14. TOP KEYWORDS ──
    keywords = checks.get("keywords", [])
    if keywords:
        for c in range(1, 5):
            ws.cell(row=row, column=c).fill = _SECTION_FILL
            ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=4)
        ws.cell(row=row, column=1, value="Top Keywords").font = section_font
        row += 1

        kw_headers = ["#", "Keyword", "Frequency", ""]
        for ci, h in enumerate(kw_headers, 1):
            if h:
                cell = ws.cell(row=row, column=ci, value=h)
                cell.fill = _HEADER_FILL
                cell.font = _HEADER_FONT
                cell.alignment = _CENTER
                cell.border = _THIN_BORDER
        row += 1

        for i, kw in enumerate(keywords[:20], 1):
            ws.cell(row=row, column=1, value=i).font = normal_font
            ws.cell(row=row, column=1).alignment = _CENTER
            ws.cell(row=row, column=2, value=kw.get("keyword", "")).font = normal_font
            ws.cell(row=row, column=3, value=kw.get("count", 0)).font = normal_font
            for ci in range(1, 5):
                ws.cell(row=row, column=ci).border = _THIN_BORDER
            row += 1

    # ── Column widths & freeze ──
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 55
    ws.column_dimensions["D"].width = 10
    ws.freeze_panes = "A2"

    # ── Print setup ──
    ws.page_setup.orientation = "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.print_options.horizontalCentered = True
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToHeight = 0
    ws.page_setup.fitToWidth = 1

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


# ---------------------------------------------------------------------------
# CSV — Full report with section separators
# ---------------------------------------------------------------------------


def generate_csv(report):
    """Generate CSV bytes for the complete SEO report."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, quoting=csv.QUOTE_MINIMAL)

    scores = report.get("scores", {})
    checks = report.get("checks", {})
    ai = report.get("ai_insights", {})
    suggestions = report.get("suggestions", [])

    def section(name):
        writer.writerow([])
        writer.writerow([f"=== {name} ==="])

    # 1. Report Header
    section("Report Header")
    writer.writerow(["Website URL", report.get("url", "N/A")])
    writer.writerow(["Analysis Date", report.get("analyzed_at", "N/A")])

    # 2. Overall Score
    section("Overall SEO Score")
    writer.writerow(["Score", f"{scores.get('overall_score', 0)}/100"])

    # 3. Grade
    section("Grade")
    writer.writerow(["Grade", scores.get("grade", "N/A")])

    # 4. Website Information
    perf = checks.get("performance", {})
    url_info = checks.get("url", {})
    content = checks.get("content", {})
    mobile = checks.get("mobile", {})

    section("Website Information")
    writer.writerow(["Page Title", f"{checks.get('title', {}).get('text', 'N/A')[:80]}..."])
    writer.writerow(["Title Length", f"{checks.get('title', {}).get('length', 0)} chars"])
    writer.writerow(["Title Pixel Width", f"{checks.get('title', {}).get('pixel_width', 0)}px"])
    writer.writerow(["Response Time", f"{perf.get('response_time', 0)}s"])
    writer.writerow(["Speed Score", f"{perf.get('speed_score', 0)}/100"])
    writer.writerow(["Word Count", content.get("word_count", "N/A")])
    writer.writerow(["Reading Time", f"{content.get('reading_time', 'N/A')} min"])
    writer.writerow(["HTTPS", "Yes" if url_info.get("https") else "No"])
    writer.writerow(["Mobile Ready", "Yes" if mobile.get("viewport") else "No"])
    wi = checks.get("website_info", {})
    writer.writerow(["HTML Size", f"{wi.get('html_size', 0)} bytes"])
    writer.writerow(["DOM Elements", wi.get("dom_elements", "N/A")])
    writer.writerow(["Compression", wi.get("compression", "None")])
    writer.writerow(["Server", wi.get("server", "Unknown")])

    # 5. Category Breakdown
    section("Category Breakdown")
    writer.writerow(["Category", "Score", "Max", "Percentage"])
    for cat in scores.get("categories", {}).values():
        s = cat.get("score", 0)
        m = cat.get("max", 1) or 1
        writer.writerow([cat.get("label", ""), s, m, f"{round(s / m * 100, 1)}%"])

    # 6. Technical SEO
    section("Technical SEO")
    writer.writerow(["Check", "Status", "Details"])
    wi = checks.get("website_info", {})
    tech_map = [
        ("Page Title", "title", lambda c: f"{c.get('length', 0)} chars / {c.get('pixel_width', 0)}px"),
        ("Meta Description", "meta", lambda c: f"{c.get('length', 0)} chars / {c.get('pixel_width', 0)}px"),
        ("Heading Structure", "headings",
         lambda c: f"H1={c.get('h1_count', 0)}, H2={c.get('h2_count', 0)}, H3={c.get('h3_count', 0)}"),
        ("URL Structure", "url", lambda c: f"HTTPS={'Yes' if c.get('https') else 'No'}"),
        ("Canonical Tag", "canonical", lambda c: "Present" if c.get("exists") else "Missing"),
        ("Robots.txt", "robots_txt", lambda c: "Found" if c.get("exists") else "Missing"),
        ("Sitemap", "sitemap", lambda c: "Found" if c.get("exists") else "Missing"),
        ("Structured Data", "structured_data",
         lambda c: ", ".join(c.get("types", [])[:3]) or "None"),
        ("Favicon", "favicon", lambda c: "Present" if c.get("exists") else "Missing"),
        ("HTTP Status", "website_info", lambda c: f"{c.get('http_status', 'N/A')}"),
        ("Compression", "website_info", lambda c: c.get('compression', 'None')),
        ("Server", "website_info", lambda c: c.get('server', 'Unknown')),
    ]
    for label, key, detail_fn in tech_map:
        check = checks.get(key, {})
        writer.writerow([label, _status_label(check), detail_fn(check)])

    # 7. Content SEO
    section("Content SEO")
    writer.writerow(["Check", "Status", "Details"])
    writer.writerow(["Page Title", _status_label(checks.get("title", {})),
                      f"{checks.get('title', {}).get('text', '')[:80]}... ({checks.get('title', {}).get('length', 0)} chars)"])
    writer.writerow(["Meta Description", _status_label(checks.get("meta", {})),
                      f"{checks.get('meta', {}).get('text', '')[:80]}... ({checks.get('meta', {}).get('length', 0)} chars)"])
    h = checks.get("headings", {})
    writer.writerow(["Headings", _status_label(h),
                      f"H1={h.get('h1_count', 0)}, H2={h.get('h2_count', 0)}, "
                      f"H3={h.get('h3_count', 0)}"])
    writer.writerow(["Word Count", _status_label(content), str(content.get("word_count", 0))])
    imgs = checks.get("images", {})
    writer.writerow(["Images", _status_label(imgs),
                      f"Total={imgs.get('total', 0)}, Valid ALT={imgs.get('valid_alt', 0)}, "
                      f"Missing={imgs.get('missing_alt', 0)}, Coverage={imgs.get('alt_coverage', 0)}%"])
    links = checks.get("links", {})
    writer.writerow(["Links", _status_label(links),
                      f"Internal={links.get('internal', 0)}, External={links.get('external', 0)}, "
                      f"Broken={links.get('broken', 0)}, Follow={links.get('follow', 0)}, "
                      f"Nofollow={links.get('nofollow', 0)}"])
    writer.writerow(["Keywords Found", _status_label(checks.get("keywords", [])),
                      f"{len(checks.get('keywords', []))} unique keywords"])

    # 8. Performance
    section("Performance")
    writer.writerow(["Metric", "Status", "Details"])
    broken = checks.get("broken_resources", {})
    writer.writerow(["Response Time", _status_label(perf), f"{perf.get('response_time', 0)}s"])
    writer.writerow(["Speed Score", _status_label(perf), f"{perf.get('speed_score', 0)}/100"])
    writer.writerow(["Broken Resources", _status_label(broken),
                      f"{broken.get('count', 0)} broken of {broken.get('checked', 0)} checked"])
    writer.writerow(["Mobile Viewport", _status_label(mobile),
                      "Configured" if mobile.get("viewport") else "Missing"])

    # 9. Accessibility
    section("Accessibility")
    writer.writerow(["Check", "Status", "Details"])
    writer.writerow(["Image ALT Tags", _status_label(imgs),
                      f"Valid={imgs.get('valid_alt', 0)}, Missing={imgs.get('missing_alt', 0)}, "
                      f"Empty={imgs.get('empty_alt', 0)}"])
    writer.writerow(["ALT Coverage", _status_label(imgs),
                      f"{imgs.get('alt_coverage', 0)}% - {imgs.get('accessibility_rating', 'N/A')}"])
    writer.writerow(["Heading Hierarchy", _status_label(h),
                      h.get('hierarchy_message', 'OK' if h.get('hierarchy_ok') else 'Issues found')])
    writer.writerow(["H1 Tag", _status_label(h), f"Count={h.get('h1_count', 0)}"])
    writer.writerow(["Viewport Meta", _status_label(mobile),
                      "Present" if mobile.get("viewport") else "Missing"])

    # 10. Security
    section("Security")
    writer.writerow(["Check", "Status", "Details"])
    ssl = checks.get("ssl", {})
    writer.writerow(["HTTPS", _status_label(url_info),
                      "Enabled" if url_info.get("https") else "Not enabled"])
    writer.writerow(["SSL Certificate", _status_label(ssl),
                      ssl.get("issuer", "Valid" if ssl.get("valid") else "Invalid")[:60]])

    # 11. Social SEO
    section("Social SEO")
    writer.writerow(["Check", "Status", "Details"])
    og = checks.get("open_graph", {})
    tw = checks.get("twitter", {})
    sd = checks.get("structured_data", {})
    og_detected = ", ".join(og.get("detected", [])[:4]) or "None"
    og_missing = ", ".join(og.get("missing", [])[:4]) or "None"
    tw_detected = ", ".join(tw.get("detected", [])[:3]) or "None"
    tw_missing = ", ".join(tw.get("missing", [])[:3]) or "None"
    writer.writerow(["Open Graph", _status_label(og), f"{og.get('detected_count', 0)}/{og.get('expected_count', 0)} tags"])
    writer.writerow(["OG Detected", "INFO", og_detected])
    writer.writerow(["OG Missing", "INFO", og_missing])
    writer.writerow(["Twitter Cards", _status_label(tw),
                      f"{tw.get('detected_count', 0)}/{tw.get('expected_count', 0)} tags"])
    writer.writerow(["Twitter Detected", "INFO", tw_detected])
    writer.writerow(["Twitter Missing", "INFO", tw_missing])
    writer.writerow(["Schema Types", _status_label(sd),
                      ", ".join(sd.get("types", [])[:5]) or "None found"])

    # 12. AI Summary
    if ai:
        section("AI Summary")
        writer.writerow(["Summary", ai.get("summary", "No summary available.")])

        for heading, items in [("Strengths", ai.get("strengths", [])),
                               ("Weaknesses", ai.get("weaknesses", []))]:
            if items:
                writer.writerow([])
                writer.writerow([heading])
                for item in items[:10]:
                    writer.writerow([f"• {item}"])

        recs = ai.get("recommendations", {})
        for priority in ("high", "medium", "low"):
            items = recs.get(priority, [])
            if items:
                writer.writerow([])
                writer.writerow([f"{priority.title()} Priority Recommendations"])
                for item in items[:8]:
                    writer.writerow([f"• {item}"])

    # 13. Recommendations
    if suggestions:
        section("Recommendations")
        writer.writerow(["Priority", "Recommendation"])
        for s in suggestions[:15]:
            writer.writerow([s.get("priority", "medium").upper(), s.get("text", "")])

    # 14. Enhanced AI Recommendations
    try:
        from ai_service import generate_recommendations_enhanced
        enhanced = generate_recommendations_enhanced(report)
        if enhanced:
            section("Detailed AI Recommendations")
            writer.writerow(["Priority", "Action", "Impact", "Difficulty", "Est. Gain"])
            for rec in enhanced[:10]:
                writer.writerow([
                    rec.get("priority", ""),
                    f"{rec.get('title', '')} — {rec.get('reason', '')[:100]}",
                    rec.get("impact", ""),
                    rec.get("difficulty", ""),
                    rec.get("estimated_gain", ""),
                ])
    except Exception:
        pass

    # 15. Top Keywords
    section("Top Keywords")
    writer.writerow(["#", "Keyword", "Frequency"])
    for i, kw in enumerate(checks.get("keywords", [])[:20], 1):
        writer.writerow([i, kw.get("keyword", ""), kw.get("count", 0)])

    return buffer.getvalue().encode("utf-8-sig")
