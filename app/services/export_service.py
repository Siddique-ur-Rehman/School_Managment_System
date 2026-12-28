from datetime import datetime
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle

from app.core.paths import AppPaths
from app.services.fee_report_service import Money
from app.services.pdf_header import draw_header
from app.utils.money import rupees


def _target(paths: AppPaths, title: str, suffix: str) -> Path:
    name = "".join(c if c.isalnum() else "_" for c in title)
    return paths.root / "documents/reports" / f"{name}_{datetime.now():%H%M%S%f}.{suffix}"


def to_excel(paths: AppPaths, school: dict, title: str, headers, rows) -> Path:
    book = Workbook()
    sheet = book.active
    for row in ([school.get("name", "")], [title], list(headers), *rows):
        sheet.append([Decimal(v) / 100 if isinstance(v, Money) else v for v in row])
        for cell, value in zip(sheet[sheet.max_row], row):
            if isinstance(value, Money):
                cell.number_format = "#,##0.00"
            elif isinstance(value, str):
                cell.data_type = "s"  # never treat typed text as a formula
    for cell in sheet[3]:
        cell.font = Font(bold=True)
    for letter in "ABCDE":
        sheet.column_dimensions[letter].width = 22
    target = _target(paths, title, "xlsx")
    book.save(target)
    return target


def to_pdf(paths: AppPaths, school: dict, title: str, headers, rows,merge_from: int | None = None) -> Path:
    target = _target(paths, title, "pdf")
    data = [list(headers)] + [[rupees(v) if isinstance(v, Money) else str(v) for v in row]
                              for row in rows]
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                               ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                               ("FONTSIZE", (0, 0), (-1, -1), 7 if len(headers) > 8 else 9),
                               ("LEFTPADDING", (0, 0), (-1, -1), 2),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 2)]))
    if merge_from:  # full-width lines, such as instructions
        table.setStyle(TableStyle([("SPAN", (0, r), (-1, r))
                                   for r in range(merge_from, len(data))]))
    width, height = size = landscape(A4) if len(headers) > 8 else A4
    SimpleDocTemplate(str(target), pagesize=size, topMargin=120,
                      leftMargin=20, rightMargin=20).build(
        [table], onFirstPage=lambda pdf, _: draw_header(pdf, paths, school, title, width, height))
    return target