"""PDF summary sheet for a two-program comparison (F-07).

A plain function with no Django imports so it is easy to test. It receives only
program statistics, never anything about respondents (BR-02).
"""
from decimal import ROUND_HALF_UP, Decimal
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

NOT_ENOUGH = "Not enough data"
GREEN = colors.HexColor("#0e6b5c")


def _one(value):
    """One decimal place, rounding halves up like the web pages do."""
    return str(Decimal(str(value)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def _cells(program):
    """The measure values for one program, as plain strings."""
    if not program["has_data"]:
        return {key: NOT_ENOUGH for key in ("satisfaction", "difficulty", "hours", "recommend", "challenges")}
    return {
        "satisfaction": f"{_one(program['avg_satisfaction'])} / 5",
        "difficulty": f"{_one(program['avg_difficulty'])} / 5",
        "hours": _one(program["avg_hours"]),
        "recommend": f"{program['recommend_pct']}%",
        "challenges": ", ".join(program["top_challenges"]) or "None reported",
    }


def build_comparison_pdf(programs, generated_at, min_responses):
    """Return PDF bytes comparing exactly two programs.

    Each program is a dict with: name, code, field, response_count, has_data and,
    when has_data is true, avg_satisfaction, avg_difficulty, avg_hours,
    recommend_pct and top_challenges (list of names).
    """
    styles = getSampleStyleSheet()
    title = ParagraphStyle("title", parent=styles["Title"], textColor=GREEN, fontSize=20, spaceAfter=4)
    small = ParagraphStyle("small", parent=styles["Normal"], fontSize=9, leading=12, textColor=colors.HexColor("#5b6b70"))
    cell = ParagraphStyle("cell", parent=styles["Normal"], fontSize=10, leading=13)
    head = ParagraphStyle("head", parent=cell, fontName="Helvetica-Bold", textColor=colors.white)
    label = ParagraphStyle("label", parent=cell, fontName="Helvetica-Bold")

    def p(text, style=cell):
        return Paragraph(escape(str(text)), style)

    values = [_cells(program) for program in programs]
    rows = [[p("Measure", head)] + [p(f"{program['name']} ({program['code']})", head) for program in programs]]
    rows.append([p("Field of study", label)] + [p(program["field"]) for program in programs])
    rows.append([p("Student responses", label)] + [p(program["response_count"]) for program in programs])
    for text, key in (
        ("Average satisfaction", "satisfaction"),
        ("Average difficulty", "difficulty"),
        ("Study hours per week", "hours"),
        ("Would recommend", "recommend"),
        ("Top challenges", "challenges"),
    ):
        rows.append([p(text, label)] + [p(v[key]) for v in values])

    table = Table(rows, colWidths=[1.8 * inch, 2.35 * inch, 2.35 * inch], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), GREEN),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d8ddd6")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f6f2")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=letter, leftMargin=0.8 * inch, rightMargin=0.8 * inch,
        topMargin=0.8 * inch, bottomMargin=0.8 * inch, title="PathFinder program comparison",
    )
    doc.build(
        [
            Paragraph("PathFinder: Program Comparison", title),
            p(f"Generated {generated_at}", small),
            Spacer(1, 14),
            table,
            Spacer(1, 14),
            p(
                "Results come from voluntary, self-reported surveys by current college students, so they may "
                f"carry sampling and response bias. A program's statistics are shown only when it has at least "
                f"{min_responses} responses. No personal information about respondents is collected or shown.",
                small,
            ),
        ]
    )
    return buffer.getvalue()
