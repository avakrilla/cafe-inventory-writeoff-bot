
from io import BytesIO
from collections import defaultdict
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

if "DejaVu" not in pdfmetrics.getRegisteredFontNames():
    pdfmetrics.registerFont(TTFont("DejaVu", FONT_PATH))

if "DejaVu-Bold" not in pdfmetrics.getRegisteredFontNames():
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", FONT_BOLD_PATH))


FORM_ORDER = [
    ("expiry", "Срок годности"),
    ("mistake", "Ошибка приготовления"),
    ("staff_food", "Питание персонала"),
]


def format_quantity(value):
    if value == int(value):
        return str(int(value))
    return f"{value:g}"


def make_table(data, widths, font_size=8):
    table = Table(
        data,
        colWidths=widths,
        repeatRows=1,
        splitByRow=1,
    )

    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "DejaVu"),
        ("FONTNAME", (0, 0), (-1, 0), "DejaVu-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDEBDD")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING", (0, 0), (-1, -1), 4),
    ]))

    return table


def build_report_pdf(period_title, records, cafes):
    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=12 * mm,
        leftMargin=12 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontName="DejaVu-Bold",
        fontSize=18,
        alignment=TA_CENTER,
        spaceAfter=8 * mm,
    )

    cafe_style = ParagraphStyle(
        "CafeHeading",
        parent=styles["Heading1"],
        fontName="DejaVu-Bold",
        fontSize=15,
        spaceBefore=7 * mm,
        spaceAfter=5 * mm,
    )

    heading_style = ParagraphStyle(
        "ReportHeading",
        parent=styles["Heading2"],
        fontName="DejaVu-Bold",
        fontSize=12,
        spaceBefore=5 * mm,
        spaceAfter=3 * mm,
    )

    normal_style = ParagraphStyle(
        "ReportNormal",
        parent=styles["Normal"],
        fontName="DejaVu",
        fontSize=8,
        leading=11,
    )

    story = [
        Paragraph("ОТЧЁТ ПО СПИСАНИЯМ", title_style),
        Paragraph(escape(period_title), normal_style),
        Spacer(1, 5 * mm),
    ]

    if not cafes:
        story.append(Paragraph(
            "В базе пока нет зарегистрированных кофеен.",
            normal_style
        ))
        doc.build(story)
        return buffer.getvalue()

    employee_stats = defaultdict(lambda: defaultdict(int))

    for record in records:
        employee = record["username"] or record["full_name"]
        employee_stats[employee][record["form_code"]] += 1

    for cafe in cafes:
        cafe_id = cafe["id"]
        cafe_name = cafe["name"]

        cafe_records = [
            record for record in records
            if record["cafe_id"] == cafe_id
        ]

        story.append(Paragraph(
            f"КОФЕЙНЯ: {escape(cafe_name)}",
            cafe_style
        ))

        if not cafe_records:
            story.append(Paragraph(
                "За выбранный период операций не было.",
                normal_style
            ))
            continue

        summary = defaultdict(float)

        for record in cafe_records:
            key = (record["product_name"], record["unit"])
            summary[key] += record["quantity"]

        story.append(Paragraph(
            "1. Сводка по товарам",
            heading_style
        ))

        summary_data = [["Товар", "Количество", "Ед."]]

        for (product_name, unit), quantity in sorted(
            summary.items(),
            key=lambda item: item[0][0].lower()
        ):
            summary_data.append([
                product_name,
                format_quantity(quantity),
                unit,
            ])

        story.append(make_table(
            summary_data,
            [100 * mm, 35 * mm, 25 * mm]
        ))

        story.append(Paragraph(
            "2. Все операции",
            heading_style
        ))

        full_data = [[
            "Дата и время",
            "Сотрудник",
            "Категория списания",
            "Товар",
            "Количество",
        ]]

        for record in cafe_records:
            employee = record["username"] or record["full_name"]

            full_data.append([
                record["created_at"],
                employee,
                record["form_name"],
                record["product_name"],
                f'{format_quantity(record["quantity"])} {record["unit"]}',
            ])

        story.append(make_table(
            full_data,
            [32 * mm, 35 * mm, 45 * mm, 75 * mm, 30 * mm],
            font_size=7
        ))

    if employee_stats:
        story.append(Paragraph(
            "ОБЩАЯ СТАТИСТИКА ПО СОТРУДНИКАМ",
            cafe_style
        ))

        employee_data = [[
            "Сотрудник",
            "Срок годности",
            "Ошибка приготовления",
            "Питание персонала",
            "Всего",
        ]]

        for employee in sorted(employee_stats, key=str.lower):
            stats = employee_stats[employee]
            counts = [
                stats[code]
                for code, _ in FORM_ORDER
            ]

            employee_data.append([
                employee,
                *counts,
                sum(counts),
            ])

        employee_table = Table(
            employee_data,
            colWidths=[55 * mm, 35 * mm, 50 * mm, 40 * mm, 25 * mm],
            repeatRows=1,
        )

        employee_table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "DejaVu"),
            ("FONTNAME", (0, 0), (-1, 0), "DejaVu-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDEBDD")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("ALIGN", (1, 1), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))

        story.append(employee_table)

    doc.build(story)
    return buffer.getvalue()
